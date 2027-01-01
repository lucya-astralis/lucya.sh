#!/usr/bin/env python3
"""Weather puller for lucya.sh.

Polls Open-Meteo (no account, no key) and writes weather.json next to
status.json. The page pairs it with the local time there in a KPI card,
which falls back to "awaiting" when the file is missing or its `ts` is
older than a few hours.

Where I am is set in Lucent (the lucyash tool): `here` in the web root's
content.json, {place, tz, at: [lon, lat]}. It is read again every few seconds, so
a change there shows soon. Without it the settings below say where.

Standard library only. Runs in the same image as the Spotify puller, as its
own compose service. Settings come from the environment (server/.env):

  WEATHER_PLACE     place name, looked up once at start (e.g. Tokyo)
  WEATHER_COUNTRY   optional ISO country code to pick the right match (JP)
  WEATHER_LAT/LON   coordinates instead of a name; wins over WEATHER_PLACE
  WEATHER_LABEL     name shown on the page (default: the looked-up name)
  WEATHER_OUT       path of weather.json

The coordinates the weather is asked for never end up in the JSON. The page
gets the label, and for its map the middle of the town that label names, looked
up by that name: it says no more than the label does. Pick a town all the same.
"""

import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

LOOK = 15       # seconds between looks at content.json
POLL = 600      # seconds between polls; Open-Meteo updates every 15 min
TIMEOUT = 10    # HTTP timeout
UA = 'lucya.sh-weather/1 (+https://lucya.sh)'

# WMO weather interpretation codes, as documented by Open-Meteo
WMO = {
    0: 'clear', 1: 'mostly clear', 2: 'partly cloudy', 3: 'overcast',
    45: 'fog', 48: 'rime fog',
    51: 'light drizzle', 53: 'drizzle', 55: 'heavy drizzle',
    56: 'freezing drizzle', 57: 'freezing drizzle',
    61: 'light rain', 63: 'rain', 65: 'heavy rain',
    66: 'freezing rain', 67: 'freezing rain',
    71: 'light snow', 73: 'snow', 75: 'heavy snow', 77: 'snow grains',
    80: 'showers', 81: 'showers', 82: 'heavy showers',
    85: 'snow showers', 86: 'snow showers',
    95: 'thunderstorm', 96: 'thunderstorm, hail', 99: 'thunderstorm, hail',
}


def write_atomic(path, content, mode=0o644):
    # write-then-rename so the web server never serves a half-written file
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=d, prefix='.wx-')
    try:
        with os.fdopen(fd, 'w') as f:
            f.write(content)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        try: os.unlink(tmp)
        except OSError: pass
        raise


def get_json(url, params):
    req = urllib.request.Request(url + '?' + urllib.parse.urlencode(params),
                                 headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.load(r)


def search(place):
    """The first place of this name in WEATHER_COUNTRY, or None."""
    country = os.environ.get('WEATHER_COUNTRY', '').strip().upper()
    params = {'name': place, 'count': 10, 'language': 'en', 'format': 'json'}
    if country:
        params['countryCode'] = country
    # retried, so a network blip at boot doesn't crash-loop the container
    while True:
        try:
            hits = get_json('https://geocoding-api.open-meteo.com/v1/search', params).get('results') or []
            return hits[0] if hits else None
        except Exception as e:
            print(f'geocoding failed: {e}; retrying in 60s', file=sys.stderr, flush=True)
            time.sleep(60)


def locate():
    """Returns (lat, lon, label, at) from the environment; `at` is the longitude and
    latitude of the place the label names, for the map, or None if there is none."""
    label = os.environ.get('WEATHER_LABEL', '').strip()
    lat, lon = os.environ.get('WEATHER_LAT', '').strip(), os.environ.get('WEATHER_LON', '').strip()
    named = search(label) if label else None
    if lat and lon:
        lat, lon = float(lat), float(lon)
    else:
        place = os.environ.get('WEATHER_PLACE', '').strip()
        if not place:
            sys.exit('set WEATHER_PLACE, or WEATHER_LAT and WEATHER_LON')
        hit = search(place)
        if not hit:
            sys.exit(f'no place found for {place!r}')
        print(f"location: {hit.get('name')}, {hit.get('admin1', '')}, {hit.get('country_code', '')}", flush=True)
        lat, lon = hit['latitude'], hit['longitude']
        if not label:
            label, named = hit.get('name') or place, hit
    at = [round(named['longitude'], 2), round(named['latitude'], 2)] if named else None
    return lat, lon, label or 'here', at


def chosen(path, before=None):
    """(lat, lon, label, at) as set in Lucent, or None. A file that cannot be read
    right now, because it is being written, changes nothing: `before` stays."""
    try:
        with open(path, encoding='utf-8') as f:
            here = json.load(f).get('here')
    except FileNotFoundError:
        return None
    except (OSError, ValueError, AttributeError):
        return before
    try:
        lon, lat = (float(x) for x in here['at'])
        label = here['place'].strip()
        if label and -90 <= lat <= 90 and -180 <= lon <= 180:
            return lat, lon, label, [round(lon, 2), round(lat, 2)]
    except (TypeError, KeyError, ValueError, AttributeError):
        pass
    return None


def fetch(lat, lon):
    return get_json('https://api.open-meteo.com/v1/forecast', {
        'latitude': lat, 'longitude': lon, 'timezone': 'auto',
        'current': 'temperature_2m,apparent_temperature,relative_humidity_2m,'
                   'weather_code,is_day,wind_speed_10m',
        'daily': 'temperature_2m_max,temperature_2m_min,sunrise,sunset',
        'forecast_days': 1,
    })


def shape(payload, label, at=None, by_hand=False):
    """Reduce the API payload to what the page shows; `at` is the label's town,
    `set` says that it was chosen in Lucent."""
    cur = payload.get('current') or {}
    day = payload.get('daily') or {}
    first = lambda k: (day.get(k) or [None])[0]
    hhmm = lambda s: s[11:16] if isinstance(s, str) and len(s) >= 16 else None
    code = cur.get('weather_code')
    return {
        'source': 'open-meteo',
        'ts': int(time.time()),
        'place': label,
        'at': at,
        'set': by_hand,
        'tz': payload.get('timezone'),
        'is_day': bool(cur.get('is_day')),
        'code': code,
        'text': WMO.get(code, 'unknown'),
        'temp_c': cur.get('temperature_2m'),
        'feels_c': cur.get('apparent_temperature'),
        'humidity_pct': cur.get('relative_humidity_2m'),
        'wind_kmh': cur.get('wind_speed_10m'),
        'today': {
            'min_c': first('temperature_2m_min'),
            'max_c': first('temperature_2m_max'),
            'sunrise': hhmm(first('sunrise')),
            'sunset': hhmm(first('sunset')),
        },
    }


def main():
    out = os.environ.get('WEATHER_OUT') or (sys.argv[1] if len(sys.argv) > 1 else None)
    if not out:
        sys.exit('no output path: set WEATHER_OUT or pass it as the argument')
    content = os.path.join(os.path.dirname(os.path.abspath(out)), 'content.json')
    print('polling open-meteo, writing ' + out, flush=True)
    spot, home, shown = chosen(content), None, None
    while True:
        if not spot and not home:
            home = locate()
        now = spot or home
        if now != shown:
            print(f"weather for {now[2]} ({'set in Lucent' if spot else 'from the environment'})", flush=True)
            shown = now
        wait, hold = POLL, False
        try:
            data = shape(fetch(now[0], now[1]), now[2], now[3], bool(spot))
            write_atomic(out, json.dumps(data, ensure_ascii=False, separators=(',', ':')))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                hold = True     # asked too often: a new place waits too
                wait = max(POLL, int(e.headers.get('Retry-After') or 1800))
            print(f'open-meteo http {e.code}', file=sys.stderr, flush=True)
        except Exception as e:  # network blips: keep the loop alive
            print(f'poll failed: {e}', file=sys.stderr, flush=True)
        # on errors nothing is written; the stale ts makes the page hide the line
        until = time.monotonic() + wait
        while time.monotonic() < until:
            time.sleep(min(LOOK, max(0, until - time.monotonic())))
            before, spot = spot, chosen(content, spot)
            if spot != before and not hold:
                break


if __name__ == '__main__':
    main()
