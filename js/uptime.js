// The last 30 days of the fleet under its live numbers, from /uptime.json
// (server/uptime.py). Without the file, or with one that is no longer written, no row.
const DAYS = 30;
const STALE_S = 3 * 3600;
const DAY = 86400000;

const share = (up) => `${(Math.floor(up * 10000) / 100).toFixed(2)} %`;   // cut, not rounded: 100 only when it was

export async function initUptime() {
  const row = document.getElementById('fleetDays');
  if (!row) return;
  let data;
  try {
    const r = await fetch('/uptime.json', { cache: 'no-cache' });
    if (!r.ok) return;
    data = await r.json();
  } catch { return; }
  if (!Array.isArray(data.days) || Date.now() / 1000 - Number(data.ts || 0) > STALE_S) return;

  const known = new Map(data.days.map((d) => [d.d, d]));
  const last = Date.parse(new Date(data.ts * 1000).toISOString().slice(0, 10));
  const label = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' });
  const bars = [];
  let sum = 0, n = 0;
  for (let i = DAYS - 1; i >= 0; i--) {
    const t = last - i * DAY;
    const day = known.get(new Date(t).toISOString().slice(0, 10));
    const bar = document.createElement('i');
    if (day) {
      sum += day.up * day.n;
      n += day.n;
      bar.dataset.day = day.up >= 0.999 ? 'full' : day.up >= 0.95 ? 'most' : 'low';
    }
    bar.title = `${label.format(t)} · ${day ? share(day.up) : 'no data'}`;
    bars.push(bar);
  }
  if (!n) return;
  const strip = row.querySelector('.days__bars');
  strip.replaceChildren(...bars);
  strip.setAttribute('aria-label', `Hosts up over the last ${DAYS} days: ${share(sum / n)}, ${known.size} days recorded`);
  row.querySelector('b').textContent = share(sum / n);
  row.hidden = false;
}
