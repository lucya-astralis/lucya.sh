"""Static test server, usage: python tools/dev_server.py 8069 [bind address]

Same as python -m http.server, with a longer accept queue: the default of 5
refuses connections on a cold load, when the page asks for dozens of files at once.

/status.json is written by the CheckMK puller in production. Here it comes from
tools/status.test.json, stamped with the current time so the page reads it as live.
/nowplaying.json is written by the Spotify puller; here it plays the tracks of
tools/nowplaying.test.json in turn, TRACK_S each, so the island shows a track change.
/weather.json, from server/weather.py, comes from tools/weather.test.json. Set
NOWPLAYING_OFF=1 to see the island without music, with the time and weather.
TEST_DATE=2027-01-02 moves the clock to that day at the current time of day: the
pages get a Date that runs that far ahead, and the feeds are stamped to match. On a day
outside the trip in data.json the weather is Munich's (tools/weather.munich.test.json).
"""
import json
import os
import sys
import time
from datetime import date, datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

STATUS = Path(__file__).with_name("status.test.json")
NOWPLAYING = Path(__file__).with_name("nowplaying.test.json")
WEATHER = Path(__file__).with_name("weather.test.json")
HOME = Path(__file__).with_name("weather.munich.test.json")
PAGE_DATA = Path(__file__).parent.parent / "data.json"
TRACK_S = 75


def clock_offset():
    """Seconds from now to the same time of day on TEST_DATE, or 0."""
    day = os.environ.get("TEST_DATE", "").strip()
    if not day:
        return 0
    now = datetime.now()
    target = datetime.combine(date.fromisoformat(day), now.time())
    return (target - now).total_seconds()


OFFSET = clock_offset()
# runs before anything else on the page, so every Date and Date.now() sees the moved clock
CLOCK_SHIM = (
    "<script>(()=>{const off=%d,R=Date;"
    "class D extends R{constructor(...a){super(...(a.length?a:[R.now()+off]));}static now(){return R.now()+off;}}"
    "window.Date=D;})();</script>" % round(OFFSET * 1000)
).encode()


def clock():
    return time.time() + OFFSET


def stamped(path):
    def feed():
        data = json.loads(path.read_text("utf8"))
        data["ts"] = int(clock())
        return data
    return feed


def weather_feed():
    trip = next((k for k in json.loads(PAGE_DATA.read_text("utf8"))["kpis"] if k.get("target")), None)
    today = datetime.fromtimestamp(clock()).date().isoformat()
    away = trip and trip["target"] <= today < trip["end"]
    return stamped(WEATHER if away else HOME)()


def nowplaying_feed():
    feed = json.loads(NOWPLAYING.read_text("utf8"))
    if os.environ.get("NOWPLAYING_OFF"):
        feed["playing"] = False
    now = clock()
    tracks = feed.pop("tracks")
    track = dict(tracks[int(now // TRACK_S) % len(tracks)])
    track["duration_ms"] = TRACK_S * 1000
    track["progress_ms"] = int(now % TRACK_S * 1000)
    feed["track"] = track
    feed["ts"] = int(now)
    return feed


FEEDS = {"/status.json": stamped(STATUS), "/weather.json": weather_feed, "/nowplaying.json": nowplaying_feed}


class Server(ThreadingHTTPServer):
    request_queue_size = 128


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        feed = FEEDS.get(path)
        if OFFSET and (path.endswith("/") or path.endswith(".html")):
            return self.send_html(path)
        if not feed:
            return super().do_GET()
        body = json.dumps(feed()).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


    def send_html(self, path):
        file = Path(self.translate_path(path))
        if file.is_dir():
            file = file / "index.html"
        if not file.is_file():
            return super().do_GET()
        body = file.read_bytes().replace(b"<head>", b"<head>" + CLOCK_SHIM, 1)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


if OFFSET:
    print(f"clock moved to {os.environ['TEST_DATE']} ({OFFSET / 86400:+.2f} days)", flush=True)
port = int(sys.argv[1]) if len(sys.argv) > 1 else 8069
bind = sys.argv[2] if len(sys.argv) > 2 else "0.0.0.0"
Server((bind, port), Handler).serve_forever()
