import { L, LOCALE } from '../js/i18n.js?v=abb6008a40';
import { rackData } from '../js/systems-data.js?v=57248ec8c4';
import { initSystems } from '../js/systems.js?v=3839a65356';
import { initWeather, skyIcon } from '../js/weather.js?v=08295f08fa';
import { initSpotify } from '../js/spotify.js?v=ded067ceab';
import { initShelves } from '../js/shelves.js?v=94dfe1698b';
import { shelves } from '../js/media-data.js?v=e52cd8d998';
import { createScrambler } from '../js/text-scramble.js';
import { haptic, initHaptics } from '../js/haptics.js?v=c88ff05f68';
import { buttons, concordia, friends } from './buttons.js?v=20261110-sc';
import { seasons } from './seasons.js';

const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;
const root = document.documentElement;
const boot = document.getElementById('boot');
// their place in a set, for entries that arrive one after another
const number = (els) => els.forEach((el, i) => el.style.setProperty('--i', i));

// the same layout as the model's lid: file, x, y (mm from top left), width, rotation
const STICKERS = [
  ['rei', 30.6, 131, 56, 0], ['arasaka', 33.6, 184, 62.4, 0], ['japan', 244.8, 184, 49.5, 0],
  ['esa', 32, 58, 36, -6], ['frieren', 232, 72, 40, 4], ['eu', 84, 112, 32, 5], ['kuromi', 128, 100, 30, -5],
  ['pride', 176, 108, 38, -8], ['potato', 234, 133, 24, 7], ['jaxa', 112, 148, 50, 5], ['clawd', 173, 168, 44, -4],
  ['proxmox', 184, 34, 62, -3], ['delacy', 72, 62, 30, -6],
  ['inter-astra', 117, 33, 52, -2], ['uwu', 158, 141, 25, 6],
  ['mac', 189, 65, 26, 4], ['disco', 202, 134, 22, 6], ['sprout', 130, 186, 26, 0], ['isar', 96, 184, 29, -6],
];
const deck = document.getElementById('deck');
const logo = document.createElement('div');
logo.className = 'deck__logo';
deck.append(logo);
for (const [name, x, y, width, rotation] of STICKERS) {
  const img = new Image();
  img.src = `tools/laptop/stickers/${name}.png`;
  img.alt = '';
  img.loading = 'lazy';
  img.style.cssText = `left:${x / 2.73}%;top:${y / 2.092}%;width:${width / 2.73}%;--r:${rotation}deg`;
  deck.append(img);
}
number(deck.querySelectorAll('img'));

const seen = new IntersectionObserver((entries) => {
  for (const entry of entries) {
    if (entry.isIntersecting) {
      entry.target.classList.add('is-in');
      seen.unobserve(entry.target);
    }
  }
}, { rootMargin: '0px 0px 8% 0px' });   // begins just below the fold: on a fast scroll it is under way as it arrives
document.querySelectorAll('.rise').forEach((el) => seen.observe(el));

// a thing's own entrance is there to be watched: it waits for the thing itself, at the fold
const arrived = new IntersectionObserver((entries) => {
  for (const entry of entries) {
    if (entry.isIntersecting) {
      entry.target.classList.add('is-here');
      arrived.unobserve(entry.target);
    }
  }
});
document.querySelectorAll('.hosts,.rackphoto,.who__pfp,.deck,.stamps,.walls__set,.strip').forEach((el) => arrived.observe(el));

// a strip slides in with the scroll (concept.css), but only the once: when it is all
// the way in it stays there, so scrolling back up does not pull it out again
document.querySelectorAll('.strip').forEach((strip) => {
  let queued = false;
  const check = () => {
    queued = false;
    const slide = strip.getAnimations().find((a) => a.animationName === 'slide-in');
    if (slide && slide.effect.getComputedTiming().progress !== 1) return;
    strip.classList.add('is-in');
    removeEventListener('scroll', onScroll);
  };
  const onScroll = () => { if (!queued) { queued = true; requestAnimationFrame(check); } };
  addEventListener('scroll', onScroll, { passive: true });
  onScroll();
});
// the terminal prints for whoever reads it, so it waits until its screen is well up, not its top edge
const reading = new IntersectionObserver(([entry]) => {
  if (!entry.isIntersecting) return;
  entry.target.classList.add('is-here');
  reading.disconnect();
}, { rootMargin: '0px 0px -30% 0px' });
reading.observe(document.querySelector('.rackside'));

// ---- the rack in 3D ----------------------------------------------------------
// The stack from forma in place of the rack photo, loaded as the section comes
// near: about 5 MB of model, so nobody pays for it who does not scroll there. Off with
// RACK_3D or ?rack=photo, forced past the flag and Lite with ?rack=3d. Lite keeps the
// photo, and so does any failure (no WebGL 2, the model missing).
// The index beside it (js/systems.js) and the stack show the same machines, by
// rackData's `model`: a machine picked in the index is turned to and its sheet shown,
// one clicked in the stack is picked in the index, a machine outside the rack shows its
// own model in the stack's place if it has one (the laptops, the tablet, the iMac) and
// otherwise turns the stack back to the whole, the legend's filter dims both, and every
// machine's lamps show its state, live from /status.json where the probe reports it.
const RACK_3D = true;
const rackParam = new URLSearchParams(location.search).get('rack');
const rackPhoto = document.querySelector('.rackphoto');
const rackView = document.getElementById('rackView');
const racked = rackData.filter((u) => u.model);
let rack3d = null;
let rackMuted = [];

// a host the probe reports up is on, however the inventory lists it; one it reports
// down is down if it should be up, and otherwise just as the inventory says
function powerRack() {
  if (!rack3d) return;
  const fresh = fleet && Date.now() / 1000 - Number(fleet.ts || 0) <= 120;
  for (const unit of racked) {
    const h = fresh && (fleet.hosts || []).find((x) => x?.name === unit.id);
    const up = h && String(h.state).toLowerCase() === 'up';
    const state = !h ? unit.state : up ? 'on' : unit.state === 'on' ? 'down' : unit.state;
    const cpu = up && h.cpu_pct != null ? Number(h.cpu_pct) / 100 : null;
    rack3d.power(unit.model, state, Number.isFinite(cpu) ? cpu : null);
  }
}

rackView.addEventListener('rack:select', ({ detail }) => {
  if (detail.aside) rack3d?.aside(detail.aside);
  else rack3d?.focus(detail.unit?.model || null);
});
rackView.addEventListener('rack:hover', ({ detail }) => rack3d?.hover(detail.unit?.model || null));
rackView.addEventListener('rack:filter', ({ detail }) => {
  rackMuted = racked.filter((u) => !detail.states.has(u.state)).map((u) => u.model);
  rack3d?.mute(rackMuted);
});
const unitOf = (model) => racked.find((u) => u.model === model);
// a tap that picks a machine in the stack: told from inside the stage's pointerup, still
// the visitor's gesture, so it can be felt (js/haptics.js gives the buttons theirs)
rackPhoto.addEventListener('rack3d:pick', ({ detail }) => {
  const unit = unitOf(detail.name);
  if (!unit) return;
  haptic();
  rackView.dispatchEvent(new CustomEvent('rack:pick', { detail: { id: unit.id } }));
});
rackPhoto.addEventListener('rack3d:point', ({ detail }) => {
  rackView.dispatchEvent(new CustomEvent('rack:point', { detail: { id: unitOf(detail.name)?.id || null } }));
});

if (rackPhoto && rackParam !== 'photo' && (rackParam === '3d' || (RACK_3D && !window.LUCYA_LITE))) {
  const units = new Map(racked.map((u) => [u.model, {
    label: u.id,
    sub: u.table === 'top' ? L('on top', '最上段') : u.u > 1 ? `U${u.at}–${u.at + u.u - 1}` : `U${u.at}`,
  }]));
  let started = false;
  const start = () => {
    if (started) return;
    started = true;
    near.disconnect();
    ahead.disconnect();
    import('./rack/rack3d.js?v=b67a822e2a')
      .then(({ startRack }) => startRack(rackPhoto, { reduced: REDUCED, units }))
      .then((rack) => {
        rack3d = rack;
        rack.mute(rackMuted);
        powerRack();
      })
      .catch((err) => console.warn('[rack3d] keeping the photo:', err));
  };
  const when = ([entry]) => entry.isIntersecting && start();
  // It loads well ahead of the visitor, three screens before the stage comes up: some
  // 6.5 MB, which a phone needs its time for. Not under the intro or the boot, though,
  // which keep the line and the GPU to themselves; a stage already close (a link to
  // #inventory) starts at once.
  const near = new IntersectionObserver(when, { rootMargin: '900px 0px' });
  const ahead = new IntersectionObserver(when, { rootMargin: '300% 0px' });
  near.observe(rackPhoto);
  if (document.body.classList.contains('is-ready')) ahead.observe(rackPhoto);
  else window.addEventListener('lucya:ready', () => started || ahead.observe(rackPhoto), { once: true });
}

// ---- live data, the same files and rules as the main page -----------------
// /status.json is polled once and shared; null means no probe, and everything
// reading it falls back to an honest offline state.
const statusFeed = (() => {
  const subs = [];
  let last = null;
  const every = 30000;
  // a hidden tab doesn't poll; it asks again as soon as it is looked at
  const refresh = async () => {
    if (document.hidden) return;
    try {
      const r = await fetch(`/status.json?t=${Date.now()}`, { cache: 'no-store' });
      if (!r.ok) throw new Error(`http ${r.status}`);
      last = await r.json();
    } catch {
      last = null;
    }
    subs.forEach((fn) => fn(last));
  };
  refresh();
  setInterval(refresh, every);
  document.addEventListener('visibilitychange', refresh);
  return { every, subscribe(fn) { subs.push(fn); fn(last); } };
})();

const spotifyOpen = document.getElementById('spotifyOpen');
// the card opens the library on any click or key; this link is the one exception
for (const type of ['click', 'keydown']) spotifyOpen.addEventListener(type, (e) => e.stopPropagation());

// ---- the island: the nav, and what is playing in it ------------------------
// After iOS's Dynamic Island. While a track plays the nav holds its cover and a
// waveform; a tap on either opens it into the track, and a new track opens it by
// itself for a moment. It follows the same track as the card (spotify.js).
const island = document.querySelector('.island');
const byId = (id) => document.getElementById(id);
const islandSheet = byId('islandLive');
const islandToggles = [...island.querySelectorAll('[data-island]')];
const islandProgress = byId('islandProgress');
const islandOpenLink = byId('islandOpen');
let clock = null;      // { start, total }: performance.now() at 0:00, and the length in s
let peeking = false;   // opened by a new track, not by the visitor: it closes itself
let peekTimer = 0;
let tickTimer = 0;
let openedAt = 0;      // scrollY when it opened; scrolling well away closes it
let peekWaiting = false;

const isOpen = () => island.classList.contains('is-open');
const fmtClock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
const readAlong = (el) => {
  el.classList.remove('is-long');
  const over = el.offsetWidth - el.parentElement.clientWidth;
  if (over <= 1) return;
  el.style.setProperty('--shift', `${-over}px`);
  el.style.setProperty('--secs', `${(over / 26 + 2.5).toFixed(1)}s`);
  el.classList.add('is-long');
};
const tick = () => {
  if (!clock) return;
  const e = Math.min(clock.total, Math.max(0, (performance.now() - clock.start) / 1000));
  byId('islandElapsed').textContent = fmtClock(e);
  byId('islandLeft').textContent = `-${fmtClock(clock.total - e)}`;
};
const runProgress = () => {
  if (!clock) return;
  islandProgress.style.setProperty('--dur', `${clock.total}s`);
  islandProgress.style.setProperty('--delay', `${-(performance.now() - clock.start) / 1000}s`);
  islandProgress.classList.remove('is-run');
  void islandProgress.offsetWidth;
  islandProgress.classList.add('is-run');
};

function setIsland(open, peek = false) {
  open = open && island.classList.contains('is-live');
  const was = isOpen();
  clearTimeout(peekTimer);
  // the visitor opened it: a new track leaves it to them
  if (open && peek && was && !peeking) return;
  peeking = open && peek;
  if (peeking) peekTimer = setTimeout(() => setIsland(false), 4500);
  if (open === was) return;
  island.classList.toggle('is-open', open);
  islandSheet.inert = !open;
  islandToggles.forEach((b) => b.setAttribute('aria-expanded', String(open)));
  clearInterval(tickTimer);
  if (!open) return;
  openedAt = scrollY;
  tick();
  runProgress();
  tickTimer = setInterval(() => document.hidden || tick(), 1000);
  requestAnimationFrame(() => ['islandTitle', 'islandArtist'].forEach((id) => readAlong(byId(id))));
}

// a new track shows itself, once the page is up and someone is looking
const peekIsland = () => {
  if (document.hidden) return;
  if (!document.body.classList.contains('is-ready')) { peekWaiting = true; return; }
  setIsland(true, true);
};
// after the island itself has come in (concept.css: 2.8s + 1.2s)
window.addEventListener('lucya:ready', () => {
  if (peekWaiting) setTimeout(peekIsland, REDUCED ? 600 : 4300);
  peekWaiting = false;
});

// the waveform and the progress take the cover's most vivid colour, lifted for the dark
const rgbToHsl = (r, g, b) => {
  r /= 255; g /= 255; b /= 255;
  const max = Math.max(r, g, b), min = Math.min(r, g, b), l = (max + min) / 2, d = max - min;
  if (!d) return [0, 0, l];
  const s = d / (1 - Math.abs(2 * l - 1));
  const h = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [(h * 60 + 360) % 360, s, l];
};
const tintIsland = (src) => {
  island.style.removeProperty('--art');
  const img = new Image();
  img.crossOrigin = 'anonymous';
  img.onload = () => {
    try {
      const c = document.createElement('canvas');
      c.width = c.height = 12;
      const g = c.getContext('2d', { willReadFrequently: true });
      g.drawImage(img, 0, 0, 12, 12);
      const px = g.getImageData(0, 0, 12, 12).data;
      let best = null, score = 0;
      for (let i = 0; i < px.length; i += 4) {
        const max = Math.max(px[i], px[i + 1], px[i + 2]), min = Math.min(px[i], px[i + 1], px[i + 2]);
        const sc = max ? ((max - min) / max) * (max / 255) : 0;
        if (sc > score) { score = sc; best = [px[i], px[i + 1], px[i + 2]]; }
      }
      // a grey cover keeps the white waveform, as on iOS
      if (!best || score < 0.18) return;
      const [h, s, l] = rgbToHsl(...best);
      island.style.setProperty('--art', `hsl(${h.toFixed(0)} ${(Math.min(s, 0.85) * 100).toFixed(0)}% ${(Math.min(0.78, Math.max(0.62, l)) * 100).toFixed(0)}%)`);
    } catch { /* a cover without CORS stays white */ }
  };
  img.src = src;
};

// the chip hangs at a fixed depth under the bar, so the opening island grows over it
const islandBar = island.querySelector('.island__bar');
new ResizeObserver(() => {
  island.style.setProperty('--below', `${islandBar.offsetHeight + 10 + 8}px`);
  island.style.setProperty('--bar-h', `${islandBar.offsetHeight}px`);
}).observe(islandBar);

// While nothing plays the chip shows the time and the weather where lucya is
// (weather.js); music takes it over again, as the first activity does on iOS.
let here = null;  // { place, tz, temp, code, day, text }
let hereTimer = 0;
const chip = island.querySelector('.island__chip');
const swapChip = () => {
  chip.classList.remove('is-swap');
  void chip.offsetWidth;
  chip.classList.add('is-swap');
};
const hereTime = (tz) => {
  try {
    return new Intl.DateTimeFormat('en-GB', { timeZone: tz, hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(new Date());
  } catch { return null; }
};
function showHere() {
  clearInterval(hereTimer);
  const on = !!here && !island.classList.contains('is-live');
  island.classList.toggle('is-here', on);
  if (island.classList.contains('is-live')) return;
  islandToggles.forEach((b) => { b.disabled = !on; b.removeAttribute('aria-expanded'); });
  if (!on) return;
  const draw = () => {
    const time = hereTime(here.tz);
    byId('islandGlyph').innerHTML = skyIcon(here.code, here.day);
    byId('islandChipTitle').textContent = `${time ?? '--:--'} · ${here.temp}°`;
    byId('islandChipArtist').textContent = here.place || '';
    requestAnimationFrame(() => ['islandChipTitle', 'islandChipArtist'].forEach((id) => readAlong(byId(id))));
    const say = L(`lucya's time and weather: ${time ?? ''}, ${here.temp}°C, ${here.text || ''}${here.place ? `, in ${here.place}` : ''}`,
      `lucya の現地の時刻と天気：${time ?? ''}、${here.temp}°C、${here.text || ''}${here.place ? `、${here.place}` : ''}`);
    islandToggles.forEach((b) => { b.setAttribute('aria-label', say); b.title = say; });
  };
  draw();
  hereTimer = setInterval(draw, 10000);
}
window.addEventListener('lucya:weather', ({ detail }) => {
  const first = !here && detail && !island.classList.contains('is-live');
  here = detail;
  if (first) swapChip();
  showHere();
});

window.addEventListener('lucya:track', ({ detail: track }) => {
  const was = island.classList.contains('is-live');
  island.classList.toggle('is-live', !!track);
  if (was !== !!track) swapChip();
  if (!track) {
    clock = null;
    setIsland(false);
    island.style.removeProperty('--art');
    showHere();
    return;
  }
  showHere();
  islandToggles.forEach((b) => { b.disabled = false; b.setAttribute('aria-expanded', String(isOpen())); });
  const cover = track.cover || 'images/profile/sociallinks/spotify_color.svg';
  const name = `${track.title}${track.artist ? ` · ${track.artist}` : ''}`;
  byId('islandCover').src = byId('islandBig').src = cover;
  byId('islandTitle').textContent = track.title;
  byId('islandArtist').textContent = track.artist || '';
  byId('islandChipTitle').textContent = track.title;
  byId('islandChipArtist').textContent = track.artist || '';
  requestAnimationFrame(() => ['islandChipTitle', 'islandChipArtist'].forEach((id) => readAlong(byId(id))));
  islandToggles.forEach((b) => { b.setAttribute('aria-label', L(`Now playing: ${name}`, `再生中：${name}`)); b.title = name; });
  islandOpenLink.hidden = !track.url;
  if (track.url) islandOpenLink.href = track.url;
  tintIsland(cover);
  if (isOpen()) requestAnimationFrame(() => ['islandTitle', 'islandArtist'].forEach((id) => readAlong(byId(id))));
  peekIsland();
});
window.addEventListener('lucya:clock', ({ detail }) => {
  clock = detail;
  if (isOpen()) { tick(); runProgress(); }
});

// a tap opens the track; without one it goes to the weather's own card
islandToggles.forEach((b) => b.addEventListener('click', () => {
  if (island.classList.contains('is-live')) setIsland(!isOpen());
  else byId('wxMetric')?.scrollIntoView({ behavior: REDUCED ? 'auto' : 'smooth', block: 'center' });
}));
// the chip measures its title again once it has grown into its room
island.querySelector('.island__chip').addEventListener('transitionend', (e) => {
  if (e.propertyName === 'max-width') ['islandChipTitle', 'islandChipArtist'].forEach((id) => readAlong(byId(id)));
});
// a hand on it holds a peek open; it goes a little after the hand does
island.addEventListener('pointerenter', () => clearTimeout(peekTimer));
island.addEventListener('pointerleave', () => { if (peeking) peekTimer = setTimeout(() => setIsland(false), 1800); });
island.addEventListener('focusin', () => clearTimeout(peekTimer));
document.addEventListener('pointerdown', (e) => { if (isOpen() && !island.contains(e.target)) setIsland(false); });
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && isOpen()) setIsland(false); });
addEventListener('scroll', () => { if (isOpen() && Math.abs(scrollY - openedAt) > 140) setIsland(false); }, { passive: true });
byId('islandLive').querySelector('.island__media').addEventListener('click', () => setIsland(false));

const scrambleTo = createScrambler(!!window.LUCYA_LITE);
initHaptics();
initSystems(statusFeed);
initWeather();
initSpotify(scrambleTo);
initShelves(shelves, document.getElementById('shelfTabs'), document.getElementById('shelfPanels'));

// the manifest's first albums and artists beside the card; a click opens the whole sheet
const peekFrom = (from, to, count, n) => {
  const items = [...document.querySelectorAll(`#${from} > li`)];
  document.getElementById(to).append(...items.slice(0, n).map((li) => li.cloneNode(true)));
  // the peek is a way into the sheet; its copies are not links of their own
  for (const a of document.querySelectorAll(`#${to} a`)) a.removeAttribute('href');
  document.getElementById(count).textContent = items.length;
};
peekFrom('manifestAlbums', 'peekAlbums', 'peekAlbumCount', 6);
peekFrom('manifestArtists', 'peekArtists', 'peekArtistCount', 8);
for (const peek of document.querySelectorAll('[data-peek]')) peek.addEventListener('click', () => document.getElementById('spotifyCard').click());

const wallButton = (file, name, href) => {
  const el = document.createElement(href ? 'a' : 'span');
  el.className = 'b81';
  el.dataset.name = name;   // shown as a label under it; a title would add a second, later one
  if (href) {
    el.href = href;
    el.target = '_blank';
    el.rel = 'noopener';
  }
  const img = new Image(88, 31);
  img.src = `images/88x31 buttons/${file}`;
  img.alt = name;
  img.loading = 'lazy';
  el.append(img);
  return el;
};
document.getElementById('buttonWall').append(...buttons.map(([file, name]) => wallButton(file, name)));
document.getElementById('concordiaWall').append(...concordia.map(([file, name, href]) => wallButton(file, name, href)));
document.getElementById('friendWall').append(...friends.map(([file, name, href]) => wallButton(file, name, href)));
number(document.querySelectorAll('.walls__set .b81'));
const snippet = document.getElementById('friendSnippet');
snippet.addEventListener('click', () => {
  navigator.clipboard?.writeText(snippet.textContent.trim()).then(() => {
    snippet.classList.add('is-copied');
    setTimeout(() => snippet.classList.remove('is-copied'), 1200);
  }, () => {});
});

const $ = (id) => document.getElementById(id);
const percent = (n, d) => (d > 0 ? Math.min(100, n / d * 100) : 0);
const DAY = 86400000;
// the trip keeps Japan's clock: dates and the gallery's stops carry no zone
const jst = (t) => Date.parse(t.length > 10 ? `${t}+09:00` : `${t}T00:00:00+09:00`);
let fleet = null;

function paintFleet() {
  if (!fleet) return;
  const s = fleet.summary || fleet;
  const up = +s.hosts_up || 0, hosts = +s.hosts_total || 0;
  const ok = +s.services_ok || 0, warn = +s.services_warn || 0, crit = +s.services_crit || 0;
  const services = +s.services_total || ok + warn + crit;
  const age = Math.max(0, Math.floor(Date.now() / 1000) - Number(fleet.ts || 0));
  const stale = !(Number(fleet.ts) > 0) || age > 120;
  const healthy = hosts > 0 && services > 0 && up === hosts && ok === services && !warn && !crit;

  $('fleetHosts').textContent = `${up} / ${hosts}`;
  $('fleetSvc').textContent = `${ok} / ${services}`;
  $('fleetHostsBar').style.transform = `scaleX(${percent(up, hosts) / 100})`;
  $('fleetSvcBar').style.transform = `scaleX(${percent(ok, services) / 100})`;
  $('fleetTag').textContent = stale ? L('Checkmk · stale', 'Checkmk · 古いデータ') : L('Checkmk · live', 'Checkmk · ライブ');
  $('fleetSummary').textContent = stale ? L('Telemetry outdated.', '監視データが古くなっています。')
    : healthy ? L('All systems operational.', 'すべてのシステムが正常に稼働中。') : L('Systems require attention.', '対応が必要なシステムがあります。');
  for (const h of fleet.hosts || []) {
    document.querySelector(`.host[data-host="${h?.name}"]`)?.setAttribute('data-live', String(h.state).toLowerCase());
  }
}
statusFeed.subscribe((data) => { fleet = data; paintFleet(); powerRack(); });
setInterval(() => document.hidden || paintFleet(), 5000);

fetch('data.json').then((r) => r.json()).then(({ kpis }) => {
  const kpi = (key) => kpis.find((k) => k.key === key);
  const japan = kpi('japan');
  // the trip is shown from the countdown until the last day; after that (or with
  // no japan entry in data.json) the card is just the weather, and home
  if (!japan) return;
  const start = jst(japan.target), end = jst(japan.end);
  const now = Date.now();
  if (!(now < end)) return;
  const total = Math.round((end - start) / DAY);
  $('wxTrip').hidden = false;
  if (now < start) {
    const days = Math.ceil((start - now) / DAY);
    $('kpiJapan').textContent = L(`${days} d`, `${days}日`);
    $('kpiJapanSub').textContent = L(japan.sub, '出発まで');
  } else if (now < end) {
    const today = Math.floor((now - start) / DAY) + 1;
    $('kpiJapan').innerHTML = `${today}<small lang="ja">日目</small>`;
    const left = Math.ceil((end - now) / DAY);
    $('kpiJapanSub').textContent = L(`OF ${total} · ${left} LEFT`, `全${total}日 · 残り${left}日`);
    $('tripBar').style.transform = `scaleX(${(now - start) / (end - start)})`;
    const local = new Date(now + 9 * 3600000);
    const [, name, reading, meaning] = seasons.findLast(([from]) => from <= (local.getUTCMonth() + 1) * 100 + local.getUTCDate());
    $('wxSeason').textContent = name;
    // in Japanese the line under the name reads it out, the English gloss goes to the title
    $('wxSeasonEn').textContent = L(meaning, reading);
    $('wxSeasonLine').title = L(`${reading} · one of the 72 micro-seasons of the old calendar`, `${meaning} · 旧暦の七十二候のひとつ`);
    $('wxRoad').hidden = false;
  }
}).catch(() => {});

// ---- photos, live from the gallery ----------------------------------------
// Thumbs first (480px, CORP: cross-origin). The 1600px previews are offered in a srcset
// once one of them is seen to load here: while the gallery sends CORP: same-origin on
// /preview the probe fails and the thumbs stay; with cross-origin there, a sharp
// screen gets sharp prints without a change on this side. Originals run past 30 MB.
// A failed call leaves the local set standing.
const GALLERY = 'https://images.lucya.sh';
const ALBUMS = [
  ['stripJapan', `${GALLERY}/api/showcase?album=japan_2026&limit=14`, []],
  ['stripTech', `${GALLERY}/api/photos?album=tech&sort=date_desc&subtree=1&limit=14`,
    ['server', 'datacenter', 'iphone-crt', 'wald', 'lain', 'server-macbook', 'iphones', 'blahaj']],
];

// Each print keeps its own shape, from portrait 3:4 up to 3:2: the thumbs top out
// at 480px, so a landscape cut down to 4:5 was blown up twice over.
const place = (album) => {
  const leaf = album.split('/').pop().replace(/[_-]+/g, ' ');
  return /^(tech|japan \d+)$/i.test(leaf) ? '' : leaf.replace(/\b\w/g, (c) => c.toUpperCase());
};
const shotDate = (t) => (t ? new Date(t).toLocaleDateString(LOCALE, { day: 'numeric', month: 'short', year: 'numeric' }) : '');

function photoCard(src, href, alt, it) {
  const link = document.createElement(href ? 'a' : 'span');
  link.className = 'shot';
  if (href) {
    link.href = href;
    link.target = '_blank';
    link.rel = 'noopener';
  }
  if (it?.width && it?.height) link.style.setProperty('--ar', Math.min(1.5, Math.max(0.75, it.width / it.height)).toFixed(3));
  const img = new Image();
  if (it) sharpen(img, it);
  img.addEventListener('load', () => img.classList.add('is-dev'), { once: true });   // a print can only develop once it is there
  img.src = src;
  img.alt = alt;
  img.loading = 'lazy';
  img.decoding = 'async';
  link.append(img);
  const where = it ? place(it.album || '') : '';
  const when = it ? shotDate(it.taken_at) : '';
  if (where || when) {
    const cap = document.createElement('span');
    cap.className = 'shot__cap';
    cap.innerHTML = `${where ? '<b></b>' : ''}<em></em>`;
    if (where) cap.querySelector('b').textContent = where;
    cap.querySelector('em').textContent = when;
    link.append(cap);
  }
  return link;
}

// the long edge of each derivative, as the gallery cuts them (THUMB_SIZE, PREVIEW_SIZE)
const CUT = { thumb: 480, preview: 1600 };
let probing = null;
function sharpen(img, it) {
  if (!it.urls?.preview || !it.width || !it.height) return;
  const w = (cut) => Math.round(cut * Math.min(1, it.width / Math.max(it.width, it.height)));
  probing ??= new Promise((ok) => {
    const probe = new Image();
    probe.onload = () => ok(true);
    probe.onerror = () => ok(false);
    probe.src = GALLERY + it.urls.preview;
  });
  probing.then((fine) => {
    if (!fine) return;
    img.sizes = 'auto, (max-width: 600px) 86vw, 700px';
    img.srcset = `${GALLERY + it.urls.thumb} ${w(CUT.thumb)}w, ${GALLERY + it.urls.preview} ${w(CUT.preview)}w`;
  });
}

// arrows for a mouse; a thumb or a trackpad swipes the strip as before
function stripNav(strip) {
  const nav = document.querySelector(`.album__nav[data-for="${strip.id}"]`);
  if (!nav) return;
  const make = (dir, label) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'album__step';
    b.setAttribute('aria-label', label);
    b.textContent = dir < 0 ? '‹' : '›';
    b.addEventListener('click', () => strip.scrollBy({ left: dir * strip.clientWidth * 0.7, behavior: REDUCED ? 'auto' : 'smooth' }));
    return b;
  };
  const prev = make(-1, L('previous photos', '前の写真'));
  const next = make(1, L('next photos', '次の写真'));
  nav.replaceChildren(prev, next);
  const ends = () => {
    prev.disabled = strip.scrollLeft < 4;
    next.disabled = strip.scrollLeft + strip.clientWidth > strip.scrollWidth - 4;
  };
  strip.addEventListener('scroll', ends, { passive: true });
  addEventListener('resize', ends, { passive: true });
  strip.querySelectorAll('img').forEach((img) => img.addEventListener('load', ends, { once: true }));
  ends();
}

for (const [id, url, fallback] of ALBUMS) {
  const strip = document.getElementById(id);
  const local = () => {
    strip.append(...fallback.map((n) => photoCard(`images/photos/${n}.jpeg`, null, '')));
    number(strip.querySelectorAll('img'));
    stripNav(strip);
  };
  fetch(url, { mode: 'cors' })
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`http ${r.status}`))))
    .then(({ items, total }) => {
      if (!Array.isArray(items) || !items.length) throw new Error('album empty');
      // the relative paths, on this origin's scheme: the _abs ones come back as http://
      strip.append(...items.map((it) => photoCard(GALLERY + it.urls.thumb, GALLERY + it.urls.page, place(it.album || '') || L('photo', '写真'), it)));
      number(strip.querySelectorAll('img'));
      const count = strip.closest('.album').querySelector('[data-total]');
      if (count && total) count.textContent = ` · ${total}`;
      stripNav(strip);
    })
    .catch(() => {
      if (fallback.length) local();
      else strip.closest('.album').hidden = true;
    });
}

// ---- the trip's stamps ------------------------------------------------------
// One seal per stop, the way stations hand them out. Collected ones link to
// their album, the ones still ahead stay an outline. A side trip outranks the
// stop it leaves from, so only one seal is ever the current one.
fetch(`${GALLERY}/api/album/japan_2026`, { mode: 'cors' })
  .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`http ${r.status}`))))
  .then(({ trip }) => {
    const sides = trip.side_trips || [];
    const stops = [...trip.stops, ...sides].sort((a, b) => jst(a.start) - jst(b.start));
    const now = Date.now();
    const inside = (s) => jst(s.start) <= now && now < jst(s.end);
    const current = sides.find(inside) || trip.stops.find(inside);
    $('wxStamps').append(...stops.map((s) => {
      const li = document.createElement('li');
      const seal = document.createElement(s.href ? 'a' : 'span');
      if (s.href) {
        seal.href = GALLERY + s.href;
        seal.target = '_blank';
        seal.rel = 'noopener';
      }
      seal.className = `seal${s.jp.length > 2 ? ' seal--long' : ''}${s === current ? ' is-here' : now < jst(s.start) ? ' is-ahead' : ''}`;
      seal.lang = 'ja';
      seal.textContent = s.jp;
      const from = s.start_h || s.arrive_h;
      seal.title = `${s.city} · ${from}${s.end_h ? ` – ${s.end_h}` : ''}`;
      li.append(seal);
      return li;
    }));
    number($('wxStamps').querySelectorAll('.seal'));
    $('wxStamps').hidden = false;
  })
  .catch(() => {});

// ---- nav: follows the page -------------------------------------------------
// On a phone the bar is wider than the screen; it brings the current section
// into view by itself instead of leaving that to a sideways swipe.
const islandLinks = island.querySelector('.island__links');
const navLinks = new Map([...islandLinks.querySelectorAll('a[href^="#"]')]
  .map((a) => [document.querySelector(a.getAttribute('href')), a]).filter(([el]) => el));

function markCurrent(link) {
  island.querySelector('.is-current')?.classList.remove('is-current');
  link.classList.add('is-current');
  islandLinks.scrollTo({ left: link.offsetLeft - (islandLinks.clientWidth - link.offsetWidth) / 2, behavior: REDUCED ? 'auto' : 'smooth' });
}
const spy = new IntersectionObserver((entries) => {
  for (const entry of entries) {
    if (entry.isIntersecting) markCurrent(navLinks.get(entry.target));
  }
}, { rootMargin: '-45% 0px -50% 0px' });
navLinks.forEach((_, section) => spy.observe(section));

// ---- start-up: picks up from the intro's last frame ------------------------
// Loads behind the intro, near 800 KB of maps, so it is ready when the boot lifts;
// it stays out of sight and draws nothing until show().
const planet = import('./hero-planet.js?v=47129d43f4')
  .then(({ startPlanet }) => startPlanet($('hero'), $('heroPlanet'), REDUCED))
  .catch((err) => {
    console.warn('[planet] standing in the render:', err);
    $('hero').classList.add('is-still');
  });

// the footer's street corner, once it comes within two screens
const street = $('footer');
if (street) {
  const near = new IntersectionObserver(([entry]) => {
    if (!entry.isIntersecting) return;
    near.disconnect();
    import('./street/street.js?v=f37c9b9e21')
      .then(({ startStreet }) => startStreet(street, { reduced: REDUCED, lite: !!window.LUCYA_LITE }))
      .catch((err) => console.warn('[street] keeping the sky:', err));
  }, { rootMargin: '200% 0px' });
  near.observe(street);
}

// How long the screen stays black before the planet's sun comes round its limb
// (html.is-dawn in concept.css, show() in hero-planet.js): the intro's 1 s fade, then a beat.
const DARK_MS = 1500;

function ready(dawn = false) {
  if (dawn) root.classList.add('is-dawn');
  document.body.classList.add('is-ready');
  window.dispatchEvent(new CustomEvent('lucya:ready'));
  planet.then((p) => p?.show(dawn));
}

function startUp() {
  if (REDUCED) {
    boot.classList.add('is-done');
    root.classList.remove('is-scrolllock');
    ready();
    return;
  }
  root.classList.add('is-scrolllock');
  const timers = [];
  const at = (ms, fn) => timers.push(setTimeout(fn, ms));

  // dawn: the boot ran out by itself, so the page comes up out of the dark;
  // cut short, the visitor wants the page and gets it as it is
  const finish = (dawn) => {
    timers.forEach(clearTimeout);
    window.removeEventListener('keydown', end);
    window.removeEventListener('wheel', end);
    boot.removeEventListener('pointerdown', end);
    boot.classList.add('is-done');
    // after the intro its scroll stop lifts this, once the wheel has rested
    if (!window.LUCYA_INTRO) root.classList.remove('is-scrolllock');
    ready(dawn);
  };
  const end = () => finish(false);

  // nobody should have to sit through it twice, and a scroll means they want the page.
  // After a scrolled-through intro its scroll stop swallows the wheel until the boot ends.
  at(300, () => {
    window.addEventListener('keydown', end);
    window.addEventListener('wheel', end, { passive: true });
    boot.addEventListener('pointerdown', end);
  });
  // the intro's own fade takes the first second of this
  at(DARK_MS, () => finish(true));
}

// the intro's gate holds the page; without an intro the page starts by itself
if (window.LUCYA_INTRO) window.addEventListener('lucya:intro-done', startUp, { once: true });
else startUp();
