// Orikaia Prime rising behind the hero, physically lit by @lucya/planet (vendored in vendor/planet.js, built
// from projects/planet with `npm run vendor`): real air, real sea, the weather the package gives the world.
// The sun stands behind the limb, so the words sit on the night side under one lit arc. Where drawing is not
// an option, a render of the same view stands in.
import { createPlanetLayer, faceMatrix, primeSpec } from './vendor/planet.js?v=acf2430bbf';

// the site's copies of the world's maps; everything else about the world (its frame, size, air, weather) is the
// package's (src/worlds.js there)
const MAPS = {
  day: 'images/concordia/orikaia-prime-day.webp',
  data: 'images/concordia/orikaia-prime-data.webp',
  mask: 'images/concordia/seiki-to-mask.webp',
  night: 'images/concordia/orikaia-prime-night.webp',
};
const SUN = [-0.34, -0.66, -0.5];   // far enough forward that the near half is lit, not just the rim
const SEIKI_TO = [30, 139.7];   // the capital's seas face the viewer
const ROLL = -12;
const DAY_S = 420;              // one turn, seconds: it should barely seem to move
const FRAME_MS = 50;            // the clouds need no more than 20 frames a second
const SLOW_MS = 90;             // a frame gap past this and the planet holds still
const SCROLL_REST_MS = 180;      // no drawing until the page has held still this long

// Where the star stands for a moment of the day where I am, each given as a part of the
// day. It never comes round to the front, the words need the night side: day opens the
// arc and swings it along the limb, night narrows it until the lights carry the world.
const sunAt = ({ now, rise, set }) => {
  const up = now >= rise && now < set;
  const p = ((now - (up ? rise : set) + 1) % 1) / (up ? set - rise : 1 - (set - rise));
  const height = Math.sin(Math.PI * p) * (up ? 1 : -0.5);   // 1 at noon, -0.5 at midnight: night dims it, never blacks out the near half
  const along = up ? 2 * p - 1 : 1 - 2 * p;               // dawn at the left of the limb, dusk at the right
  return [along * 0.72, -0.5 - height * 0.22, -0.52 + height * 0.26];
};

// seen from far enough out to show the curve, its top where --horizon says in concept.css
const place = (w, h) => {
  const r = Math.max(w * 1.15, h * 0.8);
  return { cx: w * 0.5, cy: h * 0.46 + r, r };
};

// the camera: an exposure for the lit arc and the night side together, the cities as a long exposure gathers
// them (see layer.lights in the package)
const CAMERA = { exposure: 1.6, bloom: 0.05, lights: 0.3 };

export function startPlanet(hero, canvas, reduced) {
  const weak = window.LUCYA_LITE || navigator.hardwareConcurrency <= 2 || navigator.deviceMemory < 2;
  let planet = null;
  if (!weak) {
    try { planet = createPlanetLayer(canvas, CAMERA); } catch (error) { console.warn('[planet]', error); planet = null; }
  }
  if (!planet) {
    hero.classList.add('is-still');
    return null;
  }

  const dpr = Math.min(window.devicePixelRatio || 1, matchMedia('(pointer: coarse)').matches ? 1.25 : 1.5);
  let W = 0, H = 0, ready = false, shown = false, seen = true, moving = !reduced;
  let clock = 0;   // its own time: it only passes while the planet is on show, so it never has to catch up
  let sun = SUN, goal = SUN, placed = false;   // the drawn render's light until the weather says where I am

  planet.define('prime', primeSpec(MAPS));

  const draw = (seconds) => {
    if (!ready || !W) return;
    const { cx, cy, r } = place(W, H);
    const spin = (seconds / DAY_S) * Math.PI * 2;
    planet.draw([{
      id: 'prime', cx: cx * dpr, cy: cy * dpr, r: r * dpr, sun, toBody: faceMatrix(...SEIKI_TO, ROLL, spin), dpr,
    }], seconds);
  };

  const resize = () => {
    W = hero.clientWidth;
    H = hero.clientHeight;
    planet.resize(W, H, dpr);
    draw(clock);
  };
  new ResizeObserver(resize).observe(hero);

  // a machine that cannot keep up keeps the planet it has: the page must not pay for it
  // the clouds can wait: a frame of this shader must never land on a scroll
  let last = 0, late = 0, count = 0, scrolled = -Infinity;
  addEventListener('scroll', () => { scrolled = performance.now(); }, { passive: true });
  function tick(now) {
    if (!moving) return;
    requestAnimationFrame(tick);
    if (!seen || now - scrolled < SCROLL_REST_MS) { last = 0; return; }
    if (now - last < FRAME_MS) return;
    if (last && ++count > 6 && now - last > SLOW_MS && ++late > 8) moving = false;
    if (last) clock += (now - last) / 1000;
    last = now;
    sun = sun.map((v, i) => v + (goal[i] - v) * 0.04);
    draw(clock);
  }

  // whichever comes last, the maps or the boot lifting, raises it
  const rise = () => {
    if (!ready || !shown || canvas.classList.contains('is-risen')) return;
    canvas.classList.add('is-risen');
    if (moving) requestAnimationFrame(tick);
  };
  const loaded = () => {
    if (ready || !planet.allReady('prime')) return;
    ready = true;
    resize();   // this first draw also compiles the shader, out of sight
    rise();
  };
  planet.onLoad = loaded;
  loaded();

  new IntersectionObserver(([entry]) => { seen = entry.isIntersecting; }).observe(hero);

  return {
    show() { shown = true; rise(); },
    // on show it eases there; unseen or holding still it simply is there, once
    sky(moment) {
      goal = sunAt(moment);
      if (placed || (moving && canvas.classList.contains('is-risen'))) return;
      placed = true;
      sun = goal;
      draw(clock);
    },
  };
}
