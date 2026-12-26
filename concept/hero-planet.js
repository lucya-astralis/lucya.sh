// Orikaia Prime rising behind the hero, physically lit by @lucya/planet (vendored in vendor/planet.js, built
// from projects/planet with `npm run vendor`): real air, real sea, the weather the package gives the world.
// The sun stands to the side, so the words sit on the night side with the day beside them. Where drawing is not
// an option, a render of the same view stands in.
import { createPlanetLayer, faceMatrix, primeSpec } from './vendor/planet.js?v=226eb1324a';

// the site's copies of the world's maps; everything else about the world (its frame, size, air, weather) is the
// package's (src/worlds.js there)
const MAPS = {
  day: 'images/concordia/orikaia-prime-day.webp',
  data: 'images/concordia/orikaia-prime-data.webp',
  mask: 'images/concordia/seiki-to-mask.webp',
  night: 'images/concordia/orikaia-prime-night.webp',
};
// The star stands off to the right, a little behind: day on the right, the terminator through
// the middle and the cities lit on the left, under the words. One moment, whatever the hour,
// so the dawn always has both to come up on.
const SUN = [0.9, -0.3, -0.3];
const SEIKI_TO = [30, 139.7];   // the capital's seas face the viewer
const ROLL = -12;
const DAY_S = 420;              // one turn, seconds: it should barely seem to move
const FRAME_MS = 50;            // the clouds need no more than 20 frames a second
const SLOW_MS = 90;             // a frame gap past this and the planet holds still
const SCROLL_REST_MS = 180;      // no drawing until the page has held still this long

// seen from far enough out to show the curve, its top where --horizon says in concept.css
const place = (w, h) => {
  const r = Math.max(w * 1.15, h * 0.8);
  return { cx: w * 0.5, cy: h * 0.46 + r, r };
};

// the camera: an exposure for the lit arc and the night side together, the cities as a long exposure gathers
// them (see layer.lights in the package)
const CAMERA = { exposure: 1.6, bloom: 0.05, lights: 0.3 };

// Dawn, after the screen has gone dark: the star starts straight behind the world, so all
// there is is a thread of lit air along the limb. It comes round to SUN while the exposure
// opens, as eyes get used to the dark, and the cities come up with it.
const DAWN = {
  seconds: 4.2,
  from: [0.04, -0.1, -1],
  exposure: [0.45, CAMERA.exposure],
  frameMs: 33,                 // the light moves, 20 frames a second would step
};
const smooth = (a, b, t) => { const x = Math.min(1, Math.max(0, (t - a) / (b - a))); return x * x * (3 - 2 * x); };
const lerp = (a, b, t) => a + (b - a) * t;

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
  let sun = SUN;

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
  let dawn = false, dawnStart = 0;   // dawnStart: when its first frame was drawn
  addEventListener('scroll', () => { scrolled = performance.now(); }, { passive: true });

  // the light of the dawn at t (0-1); it ends exactly where the day stands
  const dawnAt = (t) => {
    const s = smooth(0, 1, t);
    sun = DAWN.from.map((v, i) => lerp(v, SUN[i], s));
    planet.exposure = lerp(DAWN.exposure[0], DAWN.exposure[1], smooth(0.12, 1, t));
  };
  const endDawn = () => {
    dawn = false;
    dawnAt(1);
    draw(clock);
  };

  function tick(now) {
    if (!moving) { if (dawn) endDawn(); return; }
    requestAnimationFrame(tick);
    if (!seen || now - scrolled < SCROLL_REST_MS) { last = 0; return; }
    if (now - last < (dawn ? DAWN.frameMs : FRAME_MS)) return;
    if (last && ++count > 6 && now - last > SLOW_MS && ++late > 8) moving = false;
    if (last) clock += (now - last) / 1000;
    last = now;
    if (dawn) {
      dawnStart ||= now;
      const t = (now - dawnStart) / 1000 / DAWN.seconds;
      if (t >= 1) endDawn();
      else dawnAt(t);
    }
    draw(clock);
  }

  // whichever comes last, the maps or the boot lifting, raises it
  const rise = () => {
    if (!ready || !shown || canvas.classList.contains('is-risen')) return;
    // its first frame is already the dark one, so the canvas never shows the lit world
    if (dawn) { dawnAt(0); draw(clock); }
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
    // withDawn: it comes up out of the dark the boot left (html.is-dawn in concept.css)
    show(withDawn = false) {
      if (shown) return;
      shown = true;
      dawn = withDawn && moving;
      rise();
    }
  };
}
