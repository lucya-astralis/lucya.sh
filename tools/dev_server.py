"""Static test server, usage: python tools/dev_server.py 8069 [bind address]

Same as python -m http.server, with a longer accept queue: the default of 5
refuses connections on a cold load, when the page asks for dozens of files at once.

/status.json is written by the CheckMK puller in production. Here it comes from
tools/status.test.json, stamped with the current time so the page reads it as live.
/nowplaying.json is written by the Spotify puller; here it plays the tracks of
tools/nowplaying.test.json in turn, TRACK_S each, so the island shows a track change.
/weather.json, from server/weather.py, comes from tools/weather.test.json. Set
NOWPLAYING_OFF=1 to see the island without music, with the time and weather.
"""
import json
import os
import sys
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

STATUS = Path(__file__).with_name("status.test.json")
NOWPLAYING = Path(__file__).with_name("nowplaying.test.json")
WEATHER = Path(__file__).with_name("weather.test.json")
TRACK_S = 75


def stamped(path):
    def feed():
        data = json.loads(path.read_text("utf8"))
        data["ts"] = int(time.time())
        return data
    return feed


def nowplaying_feed():
    feed = json.loads(NOWPLAYING.read_text("utf8"))
    if os.environ.get("NOWPLAYING_OFF"):
        feed["playing"] = False
    now = time.time()
    tracks = feed.pop("tracks")
    track = dict(tracks[int(now // TRACK_S) % len(tracks)])
    track["duration_ms"] = TRACK_S * 1000
    track["progress_ms"] = int(now % TRACK_S * 1000)
    feed["track"] = track
    feed["ts"] = int(now)
    return feed


FEEDS = {"/status.json": stamped(STATUS), "/weather.json": stamped(WEATHER), "/nowplaying.json": nowplaying_feed}


class Server(ThreadingHTTPServer):
    request_queue_size = 128


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        feed = FEEDS.get(urlsplit(self.path).path)
        if not feed:
            return super().do_GET()
        body = json.dumps(feed()).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


port = int(sys.argv[1]) if len(sys.argv) > 1 else 8069
bind = sys.argv[2] if len(sys.argv) > 2 else "0.0.0.0"
Server((bind, port), Handler).serve_forever()
