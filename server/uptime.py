#!/usr/bin/env python3
"""Uptime history for lucya.sh.

Reads the status.json that the Checkmk puller writes, once a minute, and keeps
for each of the last 30 days (UTC) how much of the fleet was up. The page shows
uptime.json as a row of days; without the file it shows no row.

A stale or missing status.json is not counted either way: then the probe was
down, which says nothing about the machines. `n` tells how many minutes a day
rests on.

Standard library only. Settings come from the environment (set in the image):
  STATUS_IN      path of status.json
  UPTIME_STATE   where the running counts are kept
  UPTIME_OUT     path of uptime.json
"""

import json
import os
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone

POLL = 60       # seconds between samples
STALE = 180     # a status.json older than this is not counted
DAYS = 30


def write_atomic(path, content, mode=0o644):
    # write-then-rename so the web server never serves a half-written file
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=d, prefix='.up-')
    try:
        with os.fdopen(fd, 'w') as f:
            f.write(content)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        try: os.unlink(tmp)
        except OSError: pass
        raise


def load(path):
    """The counts so far. A broken file stops the puller rather than being replaced by an empty one."""
    try:
        with open(path) as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def sample(status, now):
    """(up, total) hosts, or None when status.json says nothing current."""
    s = status.get('summary') or status
    total = int(s.get('hosts_total') or 0)
    if total <= 0 or abs(now - float(status.get('ts') or 0)) > STALE:
        return None
    return min(total, max(0, int(s.get('hosts_up') or 0))), total


def add(days, now, up, total):
    """Counts one sample into its day and drops the days that have run out."""
    today = datetime.fromtimestamp(now, timezone.utc).date()
    day = days.setdefault(today.isoformat(), {'up': 0, 'total': 0, 'n': 0})
    day['up'] += up
    day['total'] += total
    day['n'] += 1
    first = (today - timedelta(days=DAYS - 1)).isoformat()
    for d in [d for d in days if d < first]:
        del days[d]


def shape(days, now):
    return {'ts': int(now), 'days': [
        {'d': d, 'up': round(v['up'] / v['total'], 5), 'n': v['n']}
        for d, v in sorted(days.items()) if v['total']
    ]}


def main():
    try:
        src, state, out = (os.environ[k] for k in ('STATUS_IN', 'UPTIME_STATE', 'UPTIME_OUT'))
    except KeyError as e:
        sys.exit(f'{e.args[0]} must be set')
    days = load(state)
    print(f'reading {src}, writing {out}', flush=True)
    while True:
        try:
            now = time.time()
            with open(src) as f:
                got = sample(json.load(f), now)
            if got:
                add(days, now, *got)
                write_atomic(state, json.dumps(days))
                write_atomic(out, json.dumps(shape(days, now), separators=(',', ':')))
        except Exception as e:  # a file being replaced, a full disk: keep the loop alive
            print(f'sample failed: {e}', file=sys.stderr, flush=True)
        time.sleep(POLL)


if __name__ == '__main__':
    main()
