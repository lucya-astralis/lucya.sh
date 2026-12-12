/* The stack from tools/rack in place of the rack photo in #inventory: the two LACK
   tables, everything under and on them and the two towers beside them come together
   from the bottom up, power on, and then sway slowly; a sideways drag turns them. The photo stays underneath: it is
   what shows until the model is in, and one press brings it back.

   It shows what the elevation beside it says (concept.js wires the two): every machine's
   lamps as its power state has them (power()), the one picked turned to and lit while the
   rest dim (focus()), the one pointed at in the list lit (hover()), the ones the legend
   filters out dimmed (mute()), and a tag over whichever is in question. The Surface on
   top shows all of it on its display, the rack's status screen (SCREEN). A click on a
   machine fires rack3d:pick on the figure, the pointer resting on one rack3d:point, both
   with its node's name. A machine from outside the rack that has a model of its own takes
   the stack's place on the stage while it is picked (aside(), ASIDE): kira, the laptop.

   The model is stack.gltf beside this file, written by tools/rack/export_web.py from
   tools/rack/stack.blend: one node per machine, by name, fronts facing +z, metres.
   Everything tunable is in STEPS, POWER, LAMPS, VIEW and SCREEN. */
import {
  AgXToneMapping, Box3, CanvasTexture, Color, DirectionalLight, Float32BufferAttribute, GLTFLoader, Mesh,
  MeshBasicMaterial, PMREMGenerator, PerspectiveCamera, PlaneGeometry, RoomEnvironment, SRGBColorSpace, Scene,
  Vector3, WebGLRenderer,
} from '../../intro/vendor/three.bundle.min.js?v=3500c89a37';

// the version belongs to the model: export_web.py prints it after every export
const MODEL_URL = new URL('stack.gltf?v=c7d559df18', import.meta.url).href;
const DEG = Math.PI / 180;
const ENV = 0.62;   // how strongly the room's reflection shows
// ?rackt=2.5 holds the build at that second, to look at one moment of it while tuning
const HOLD = Number.parseFloat(new URLSearchParams(location.search).get('rackt'));

// How each one comes in: lowered onto what it stands on, slid in on its rails from the
// front (the Pi too, pushed in onto the R720), or set down on a table top. Offsets in metres from where it ends up.
const ENTER = {
  lower: [0, 0.34, 0],
  rails: [0, 0, 0.46],
  set: [0, 0.14, 0],
};
// Bottom up, as the stack goes together: node, how, start (s), length (s).
const STEPS = [
  ['lack-lower', 'lower', 0.0, 1.1],
  ['x3650m3', 'rails', 0.9, 0.95],
  ['case3u', 'rails', 1.3, 0.95],
  ['r720', 'rails', 1.7, 0.95],
  ['rpi4', 'rails', 2.15, 0.7],
  ['lack-upper', 'lower', 2.7, 1.1],
  ['es48lite', 'rails', 3.6, 0.8],
  ['x3650m5', 'rails', 3.95, 0.95],
  ['rx1330m1', 'rails', 4.3, 0.95],
  ['c20x', 'rails', 4.65, 0.95],
  ['sys5018d', 'rails', 5.0, 0.95],
  ['z230', 'lower', 5.45, 1.0],
  ['z440', 'lower', 5.95, 1.0],
  ['ds918', 'set', 6.75, 0.8],
  ['macmini', 'set', 7.3, 0.7],
  ['surfacepro5', 'set', 7.75, 0.8],
];
const FADE = 0.3;                 // of a step's length, spent coming out of nothing
// then the lamps, one machine after the other from the bottom, each warming up over `ramp`
const POWER = { at: 8.8, apart: 0.12, ramp: 0.35 };
// lamps that come and go with traffic; the others just stay lit
const BUSY = new Set(['led_drive', 'led_drive_status', 'led_link', 'led_activity']);
// What a machine shows in each power state (power()). On, everything as built; plugged in
// but off, it keeps its supplies and its management panel lit and its power light
// breathes, as the elevation's sleeping lights do; down when it should be up, only the
// supplies; in reserve, nothing. A machine nobody gave a state counts as on.
const LAMPS = {
  standby: new Set(['led_psu', 'led_status_rear', 'lcd', 'lcd_text']),
  breathe: new Set(['led_power', 'led_sleep', 'led_button']),
  breath: 5.4,      // seconds
};

const VIEW = {
  fov: 30,
  yaw: 24,          // from the front, positive to the right
  pitch: 9,         // above the middle of the stack
  margin: 1.06,     // room around the stack at its widest turn
  sway: 16,         // how far it turns either way while idle, degrees
  swaySeconds: 28,  // one full sway
  drag: 0.35,       // degrees a pixel of sideways drag turns it
  idleFps: 30,      // once everything stands still but the sway and the lamps
  // a picked machine: the camera frames its front from this near, turned less
  focusMargin: 1.3,
  focusNear: 0.95,  // metres: the small ones are not blown up past this
  focusSway: 0.5,
  settle: 3.2,      // how quickly the camera and the dimming follow, per second
  dim: 0.22,        // what the others keep of their colour and shine while one is in question
};

// The Surface on the upper table is the rack's status screen: every machine the list
// has, with its light, its state and, while the probe reports it, its load; the rack's
// time over them, the one in question marked. Drawn on a canvas that its display shows.
const SCREEN = {
  node: 'surfacepro5',
  size: [960, 640],                 // the display's 3:2
  glow: 1.5,                        // how brightly it shines
  zone: 'Europe/Berlin',            // where the rack stands: its clock
  ink: '#ecebe7',
  dim: 'rgba(236,235,231,.56)',
  faint: 'rgba(236,235,231,.14)',
  lamp: '#f2e3bf',
  down: '#e0524d',
  sans: '"Space Grotesk", system-ui, sans-serif',
  mono: '"JetBrains Mono", ui-monospace, monospace',
};
const WORD = { on: 'ONLINE', standby: 'ON DEMAND', off: 'RESERVE', down: 'DOWN' };

// The models that can stand in the stack's place, by the name the sheet gives them. The
// CF-QV9 is the intro's (intro/laptop), loaded the first time it is asked for: its lid
// open this far, looked at from this far above, with this much room round it, swaying
// this much of the stack's sway. Its display shows a terminal over the desktop, the
// sheet's info in it, in the theme its sheet names.
const ASIDE = {
  'cf-qv9': { hinge: 112, pitch: 21, margin: 1.08, sway: 0.7 },
};
const LAPTOP_URL = '../../intro/laptop/GltfLaptop.js?v=0ba2b4176a';
const SWAP = 280;   // ms the stage takes to dim before it changes what it shows

const ease = {
  lower: (p) => 1 - (1 - p) ** 3,
  rails: (p) => 1 - (1 - p) ** 4,   // pushed in fast, slowing to the stop
  set: (p) => 1 - (1 - p) ** 3,
};
const clamp01 = (v) => Math.min(1, Math.max(0, v));
// disk and link activity: bursts of flicker with quiet stretches between them, never a
// pattern; the busier the machine, the longer the bursts
const busy = (t, load) => Math.sin(t * 1.7) + Math.sin(t * 2.9 + 1) > 0.95 - load && Math.floor(t * 13) % 3 !== 0;

/** How lit a lamp is, 0 to 1, in its machine's power state at time t. */
function lampLevel(lamp, state, load, t, still) {
  if (!state || state === 'on') return lamp.busy && !still && busy(t + lamp.phase, load) ? 0.12 : 1;
  if (LAMPS.standby.has(lamp.m.name)) return state === 'off' ? 0 : 1;
  if (state === 'standby' && LAMPS.breathe.has(lamp.m.name)) {
    return still ? 0.55 : 0.14 + 0.86 * (0.5 - 0.5 * Math.cos(((t + lamp.phase) / LAMPS.breath) * Math.PI * 2));
  }
  return 0;
}

/** Where a ray from o along d enters the box, or Infinity if it misses. */
function hitBox(o, d, box) {
  let near = -Infinity;
  let far = Infinity;
  for (const k of ['x', 'y', 'z']) {
    if (Math.abs(d[k]) < 1e-9) {
      if (o[k] < box.min[k] || o[k] > box.max[k]) return Infinity;
      continue;
    }
    let a = (box.min[k] - o[k]) / d[k];
    let b = (box.max[k] - o[k]) / d[k];
    if (a > b) [a, b] = [b, a];
    near = Math.max(near, a);
    far = Math.min(far, b);
    if (near > far) return Infinity;
  }
  return far < 0 ? Infinity : Math.max(near, 0);
}

/** A soft dark patch on the floor under the footprint `box`, the towers' included. */
function contactShadow(box) {
  const size = 128;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext('2d');
  const fade = ctx.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  fade.addColorStop(0, 'rgba(0,0,0,.62)');
  fade.addColorStop(0.55, 'rgba(0,0,0,.34)');
  fade.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = fade;
  ctx.fillRect(0, 0, size, size);
  const map = new CanvasTexture(canvas);
  map.colorSpace = SRGBColorSpace;
  const span = Math.max(box.max.x - box.min.x, box.max.z - box.min.z) * 1.65;
  const plane = new Mesh(
    new PlaneGeometry(span, span),
    new MeshBasicMaterial({ map, transparent: true, depthWrite: false, toneMapped: false }),
  );
  plane.rotation.x = -Math.PI / 2;
  plane.position.set((box.min.x + box.max.x) / 2, 0.0005, (box.min.z + box.max.z) / 2);
  plane.renderOrder = -1;
  return plane;
}

/** The status screen on machine m's display (SCREEN): the display is given coordinates
 *  across its face, which the model leaves out, and a canvas to light it. update(lit,
 *  version) paints it again when the minute, the machine in question or the version of
 *  the power states moved on; stale() says the minute has. Null if m has no display. */
function statusScreen(m, byName, units, anisotropy) {
  let mesh = null;
  m.node.traverse((o) => {
    if (o.isMesh && o.material.name === 'screen') mesh = o;
  });
  if (!mesh) return null;
  // the display is a thin box lying in the mesh's own x and y, its face toward +z
  const geo = mesh.geometry;
  geo.computeBoundingBox();
  const { min, max } = geo.boundingBox;
  const pos = geo.attributes.position;
  const uv = new Float32Array(pos.count * 2);
  for (let i = 0; i < pos.count; i++) {
    uv[i * 2] = (pos.getX(i) - min.x) / (max.x - min.x);
    uv[i * 2 + 1] = (pos.getY(i) - min.y) / (max.y - min.y);
  }
  geo.setAttribute('uv', new Float32BufferAttribute(uv, 2));

  const canvas = document.createElement('canvas');
  const [W, H] = SCREEN.size;
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext('2d');
  const map = new CanvasTexture(canvas);
  map.colorSpace = SRGBColorSpace;
  map.anisotropy = anisotropy;
  const mat = mesh.material;
  mat.emissive.set(0xffffff);
  mat.emissiveMap = map;
  // the room's lamps would glare off it at any strength, so only the glass round it shines
  mat.userData.env = 0;
  mat.envMapIntensity = 0;
  mat.needsUpdate = true;
  const lamp = m.lamps.find((l) => l.m === mat);
  if (lamp) lamp.base = SCREEN.glow;

  const clock = new Intl.DateTimeFormat('en-GB', {
    timeZone: SCREEN.zone, hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
  });
  const day = new Intl.DateTimeFormat('en-GB', {
    timeZone: SCREEN.zone, weekday: 'short', day: 'numeric', month: 'short', timeZoneName: 'shortOffset',
  });
  const minute = () => Math.floor(Date.now() / 60000);
  const font = (weight, size, family) => `${weight} ${size}px ${family}`;
  const rows = [...units.entries()];
  const PAD = 44;
  const TOP = 172;
  const ROW = 76;
  const PER = Math.ceil(rows.length / 2);
  const COL = (W - PAD * 2 - 28) / 2;

  function light(x, y, state) {
    ctx.save();
    const w = 7;
    const h = 30;
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, 3.5);
    ctx.fillStyle = SCREEN.faint;
    ctx.fill();
    if (state === 'on' || state === 'down') {
      ctx.shadowColor = state === 'on' ? 'rgba(242,227,191,.55)' : 'rgba(224,82,77,.5)';
      ctx.shadowBlur = 14;
      ctx.fillStyle = state === 'on' ? SCREEN.lamp : SCREEN.down;
      ctx.fill();
    } else if (state === 'standby') {
      // as the list draws a sleeping machine: lit from the bottom, a little under half
      ctx.clip();
      ctx.fillStyle = SCREEN.lamp;
      ctx.fillRect(x, y + h * 0.55, w, h * 0.45);
    }
    ctx.restore();
  }

  function paint(lit) {
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = '#05070a';
    ctx.fillRect(0, 0, W, H);
    const sheen = ctx.createLinearGradient(0, 0, 0, H * 0.5);
    sheen.addColorStop(0, 'rgba(242,227,191,.07)');
    sheen.addColorStop(1, 'rgba(242,227,191,0)');
    ctx.fillStyle = sheen;
    ctx.fillRect(0, 0, W, H);

    // the head: the rack, and its time
    const now = new Date();
    ctx.textBaseline = 'alphabetic';
    ctx.textAlign = 'left';
    ctx.fillStyle = SCREEN.ink;
    ctx.font = font(600, 40, SCREEN.sans);
    ctx.fillText('RACK-01', PAD, 84);
    ctx.fillStyle = SCREEN.dim;
    ctx.font = font(400, 19, SCREEN.mono);
    ctx.fillText(`LACKRACK · ${rows.length} MACHINES`, PAD, 120);
    ctx.textAlign = 'right';
    ctx.fillStyle = SCREEN.ink;
    ctx.font = font(300, 72, SCREEN.sans);
    ctx.fillText(clock.format(now), W - PAD, 90);
    ctx.fillStyle = SCREEN.dim;
    ctx.font = font(400, 19, SCREEN.mono);
    ctx.fillText(day.format(now).replace(/,/g, '').replace('GMT', 'UTC').toUpperCase(), W - PAD, 122);
    ctx.fillStyle = SCREEN.faint;
    ctx.fillRect(PAD, 146, W - PAD * 2, 2);

    // the machines, top of the rack to the bottom, down the left column and then the right
    const count = { on: 0, standby: 0, off: 0, down: 0 };
    let live = false;
    rows.forEach(([name, unit], i) => {
      const mm = byName.get(name);
      const state = mm?.state || null;
      if (state in count) count[state]++;
      const x = PAD + (i >= PER ? COL + 28 : 0);
      const y = TOP + (i % PER) * ROW;
      if (name === lit) {
        ctx.fillStyle = 'rgba(236,235,231,.08)';
        ctx.beginPath();
        ctx.roundRect(x - 14, y - 8, COL + 28, ROW - 6, 10);
        ctx.fill();
      }
      light(x, y + 6, state);
      ctx.textAlign = 'left';
      ctx.fillStyle = state === 'off' ? SCREEN.dim : SCREEN.ink;
      ctx.font = font(500, 29, SCREEN.mono);
      ctx.fillText(unit.label, x + 24, y + 30);
      ctx.fillStyle = state === 'down' ? SCREEN.down : SCREEN.dim;
      ctx.font = font(400, 16, SCREEN.mono);
      ctx.fillText([WORD[state] || '—', unit.sub].filter(Boolean).join(' · ').toUpperCase(), x + 24, y + 56);
      if (state === 'on' && mm.cpu != null) {
        live = true;
        const pct = Math.round(mm.cpu * 100);
        ctx.textAlign = 'right';
        ctx.fillStyle = SCREEN.ink;
        ctx.font = font(400, 22, SCREEN.mono);
        ctx.fillText(`${pct}%`, x + COL, y + 28);
        const bw = 104;
        ctx.fillStyle = SCREEN.faint;
        ctx.fillRect(x + COL - bw, y + 44, bw, 5);
        ctx.fillStyle = SCREEN.lamp;
        ctx.fillRect(x + COL - bw, y + 44, Math.max(3, bw * mm.cpu), 5);
      }
    });

    // the foot: how many in each state, and whether the probe is speaking
    const foot = H - 40;
    ctx.fillStyle = SCREEN.faint;
    ctx.fillRect(PAD, foot - 34, W - PAD * 2, 2);
    ctx.textAlign = 'left';
    ctx.fillStyle = SCREEN.dim;
    ctx.font = font(400, 17, SCREEN.mono);
    ctx.fillText(Object.entries(count).filter(([, n]) => n).map(([s, n]) => `${n} ${WORD[s]}`).join(' · '), PAD, foot);
    ctx.textAlign = 'right';
    ctx.fillStyle = live ? SCREEN.lamp : SCREEN.dim;
    ctx.fillText(live ? '● LIVE' : 'INVENTORY', W - PAD, foot);
    map.needsUpdate = true;
  }

  let painted = '';
  return {
    update(lit, version) {
      const key = `${minute()}|${lit}|${version}`;
      if (key === painted) return;
      painted = key;
      paint(lit);
    },
    stale: () => !painted.startsWith(`${minute()}|`),
  };
}

/** kira's display: the desktop in its theme's colour (#113864), a terminal over it with
 *  the info half of the sheet, and the taskbar. `lines` as the page has them. */
function laptopScreen(lines, anisotropy) {
  const W = 1440;
  const H = 960;
  const canvas = document.createElement('canvas');
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext('2d');
  const wall = ctx.createRadialGradient(W * 0.22, H * 0.08, 0, W * 0.3, H * 0.2, W * 1.1);
  wall.addColorStop(0, '#2b5fa8');
  wall.addColorStop(0.42, '#113864');
  wall.addColorStop(1, '#040915');
  ctx.fillStyle = wall;
  ctx.fillRect(0, 0, W, H);

  // the taskbar, its icons in the middle
  const BAR = 62;
  ctx.fillStyle = 'rgba(12,16,26,.9)';
  ctx.fillRect(0, H - BAR, W, BAR);
  const icons = 6;
  const iw = 34;
  const gap = 20;
  const x0 = W / 2 - (icons * iw + (icons - 1) * gap) / 2;
  for (let i = 0; i < icons; i++) {
    ctx.fillStyle = i === 0 ? '#5d9fe6' : i === 2 ? 'rgba(236,235,231,.62)' : 'rgba(236,235,231,.26)';
    ctx.beginPath();
    ctx.roundRect(x0 + i * (iw + gap), H - BAR + (BAR - iw) / 2, iw, iw, 8);
    ctx.fill();
  }

  // the terminal
  const tx = 96;
  const ty = 64;
  const tw = W - tx * 2;
  const th = H - BAR - ty - 44;
  ctx.fillStyle = 'rgba(9,9,11,.95)';
  ctx.beginPath();
  ctx.roundRect(tx, ty, tw, th, 16);
  ctx.fill();
  ctx.fillStyle = '#1a1a1e';
  ctx.beginPath();
  ctx.roundRect(tx, ty, tw, 52, [16, 16, 0, 0]);
  ctx.fill();
  ctx.fillStyle = 'rgba(9,9,11,.95)';
  ctx.beginPath();
  ctx.roundRect(tx + 14, ty + 10, 290, 42, [10, 10, 0, 0]);
  ctx.fill();
  ctx.fillStyle = 'rgba(236,235,231,.7)';
  ctx.font = '400 19px "Space Grotesk", system-ui, sans-serif';
  ctx.textBaseline = 'alphabetic';
  ctx.fillText('Windows PowerShell', tx + 36, ty + 38);

  // the logo's four panes, in the sheet's blue
  const s = 136;
  const g = 12;
  const lx = tx + 64;
  const ly = ty + 118;
  const blue = ctx.createLinearGradient(lx, ly, lx + s * 2 + g, ly + s * 2 + g);
  blue.addColorStop(0, '#a9cbe9');
  blue.addColorStop(1, '#4f86c6');
  ctx.fillStyle = blue;
  for (const [i, j] of [[0, 0], [1, 0], [0, 1], [1, 1]]) ctx.fillRect(lx + i * (s + g), ly + j * (s + g), s, s);

  // the info, keys in the blue and values light, as far down as the window goes
  const text = lines.map((l) => l.replace(/\s+$/, ''));
  while (text.length && !text[0].trim()) text.shift();
  const indent = Math.min(...text.filter((l) => l.trim()).map((l) => l.length - l.trimStart().length));
  const ix = lx + s * 2 + g + 64;
  const LINE = 30;
  ctx.save();
  ctx.beginPath();
  ctx.rect(ix, ty + 60, tx + tw - 32 - ix, th - 70);
  ctx.clip();
  ctx.font = '400 21px "JetBrains Mono", ui-monospace, monospace';
  text.slice(0, Math.floor((th - 110) / LINE)).forEach((raw, i) => {
    const line = raw.slice(indent);
    const y = ty + 100 + i * LINE;
    const cut = line.search(/(->|→|⟶)/);
    if (i === 0 || cut < 0) {
      ctx.fillStyle = i === 0 || /^\S/.test(line) ? '#83aed5' : '#dcdbd6';
      ctx.fillText(line, ix, y);
      return;
    }
    ctx.fillStyle = '#83aed5';
    ctx.fillText(line.slice(0, cut), ix, y);
    ctx.fillStyle = '#dcdbd6';
    ctx.fillText(line.slice(cut), ix + ctx.measureText(line.slice(0, cut)).width, y);
  });
  ctx.restore();

  const map = new CanvasTexture(canvas);
  map.colorSpace = SRGBColorSpace;
  map.anisotropy = anisotropy;
  return map;
}

/** One machine: its node, where it ends up, its own copies of its materials (so it can
 *  fade in, dim and its lamps blink apart from the others), their colours as built, its
 *  lamps, and the box it stands in where it ends up, with the front of that box. */
function machine(node, how, start, length, order, env) {
  const mats = new Map();
  node.traverse((o) => {
    if (!o.isMesh) return;
    if (!mats.has(o.material)) {
      // the room's reflection is set on each material, so each can be dimmed with it
      const mat = o.material.clone();
      mat.envMap = env;
      mat.envMapIntensity = ENV;
      mats.set(o.material, mat);
    }
    o.material = mats.get(o.material);
  });
  const lamps = [];
  for (const m of mats.values()) {
    if (m.emissive && m.emissiveIntensity > 0 && m.emissive.getHex() !== 0) {
      lamps.push({ m, base: m.emissiveIntensity, busy: BUSY.has(m.name), phase: Math.random() * 40 });
      m.emissiveIntensity = 0;
    }
  }
  const box = new Box3().setFromObject(node);
  const front = box.clone();
  front.min.z = front.max.z - 0.005;
  return {
    node, how, start, length, lamps, box, front,
    name: node.name,
    mats: [...mats.values()],
    colors: [...mats.values()].map((m) => m.color.clone()),
    home: node.position.clone(),
    from: new Vector3(...ENTER[how]),
    powerAt: POWER.at + order * POWER.apart,
    see: null,     // 'hidden' | 'fading' | 'solid': what its materials are set up for
    state: null,   // its power state, from power()
    cpu: null,     // its load as the probe reports it, 0 to 1, or null when it does not
    load: 0.3,     // what its drive and link lights flicker by
    glow: 1,       // how much of its colour it shows: VIEW.dim while another is in question
  };
}

function shade(m, glow) {
  m.glow = glow;
  m.mats.forEach((mat, i) => {
    mat.color.copy(m.colors[i]).multiplyScalar(glow);
    mat.envMapIntensity = (mat.userData.env ?? ENV) * glow;
  });
}

function look(m, see, opacity = 1) {
  if (m.see !== see) {
    // it keeps writing depth while it fades, so its own back parts never show through
    for (const mat of m.mats) {
      mat.transparent = see === 'fading';
      mat.needsUpdate = true;
    }
    m.node.visible = see !== 'hidden';
    m.see = see;
  }
  if (see === 'fading') for (const mat of m.mats) mat.opacity = opacity;
  if (see === 'solid') for (const mat of m.mats) mat.opacity = 1;
}

/** Where the camera has to stand so the box fits at every turn from yaw `from` to `to`,
 *  for this aspect, with `margin` round it, looking down at `pitch`. */
function fitDistance(box, target, aspect, margin = VIEW.margin, from = 0, to = 360, pitch = VIEW.pitch) {
  const tanV = Math.tan((VIEW.fov / 2) * DEG);
  const tanH = tanV * aspect;
  const corners = [];
  for (let i = 0; i < 8; i++) {
    corners.push(new Vector3(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).sub(target));
  }
  let d = 0;
  const back = new Vector3();
  const right = new Vector3();
  const up = new Vector3();
  for (let yaw = from; yaw <= to; yaw += 5) {
    orbit(back, yaw, pitch);
    right.set(Math.cos(yaw * DEG), 0, -Math.sin(yaw * DEG));
    up.crossVectors(back, right).normalize();
    for (const c of corners) {
      const z = c.dot(back);
      d = Math.max(d, z + Math.abs(c.dot(up)) / tanV, z + Math.abs(c.dot(right)) / tanH);
    }
  }
  return d * margin;
}

/** The unit vector from the target out to the camera. */
function orbit(out, yaw, pitch) {
  return out.set(Math.sin(yaw * DEG) * Math.cos(pitch * DEG), Math.sin(pitch * DEG), Math.cos(yaw * DEG) * Math.cos(pitch * DEG));
}

/** Builds the stage over the photo and starts loading; resolves with { replay, show,
 *  focus, hover, mute, power } once the model is in, rejects (photo stays) when WebGL or
 *  the model fails. `units` names the machines that can be picked, by node: { label, sub }
 *  for their tag. */
export async function startRack(figure, { reduced = false, units = new Map() } = {}) {
  reduced = reduced && !Number.isFinite(HOLD);   // a held moment is a still either way
  const photo = figure.querySelector('img');
  const frame = document.createElement('div');
  frame.className = 'rack3d';
  photo.before(frame);
  frame.append(photo);

  const stage = document.createElement('div');
  stage.className = 'rack3d__stage';
  stage.setAttribute('role', 'img');
  stage.setAttribute('aria-label', 'The rack as a 3D model: two white LACK tables stacked, the servers and the switch screwed in under them, the NAS with the Mac mini and a Surface on top that shows how each machine stands, a Raspberry Pi on the Dell and two HP towers beside it. The list beside it picks the same machines.');
  const canvas = document.createElement('canvas');
  const hint = document.createElement('span');
  hint.className = 'rack3d__hint';
  hint.textContent = matchMedia('(pointer: coarse)').matches ? 'Swipe to turn · tap a machine' : 'Drag to turn · click a machine';
  // the tag over the machine in question: its name and where it sits
  const pin = document.createElement('span');
  pin.className = 'rack3d__pin';
  pin.setAttribute('aria-hidden', 'true');
  const pinName = document.createElement('b');
  const pinSub = document.createElement('span');
  pin.append(pinName, pinSub);
  stage.append(canvas, hint, pin);

  const controls = document.createElement('div');
  controls.className = 'rack3d__ctl';
  const button = (act, text) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.dataset.act = act;
    b.textContent = text;
    return b;
  };
  const replayBtn = button('replay', '↻ Replay');
  const allBtn = button('all', '⤢ Whole rack');
  allBtn.hidden = true;
  const viewBtn = button('view', 'Photo');
  // without motion there is no build to see again
  if (reduced) controls.append(allBtn, viewBtn);
  else controls.append(replayBtn, allBtn, viewBtn);
  frame.append(stage);

  let renderer;
  try {
    // a held moment keeps its picture, so it can be saved from the canvas
    renderer = new WebGLRenderer({
      canvas, antialias: true, alpha: true, powerPreference: 'high-performance', preserveDrawingBuffer: Number.isFinite(HOLD),
    });
  } catch (err) {
    stage.remove();
    frame.replaceWith(photo);
    throw err;
  }
  renderer.setClearColor(0x000000, 0);
  renderer.toneMapping = AgXToneMapping;
  renderer.toneMappingExposure = 1.05;
  const coarse = matchMedia('(pointer: coarse)').matches;
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, coarse ? 1.5 : 2));

  const scene = new Scene();
  const pmrem = new PMREMGenerator(renderer);
  const env = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  pmrem.dispose();
  const key = new DirectionalLight(0xfff4ea, 1.7);
  key.position.set(1.6, 2.6, 2.4);
  // the room's violet, from the side behind and low: it edges the sides, and the lids,
  // which mirror anything at their grazing angle, only catch a sheen of it
  const rim = new DirectionalLight(new Color('#8f72ff'), 1.2);
  rim.position.set(-2.4, 0.5, -1.1);
  const fill = new DirectionalLight(new Color('#b9c6ff'), 0.45);
  fill.position.set(-2.2, 0.6, 1.2);
  scene.add(key, rim, fill);

  const camera = new PerspectiveCamera(VIEW.fov, 1, 0.05, 20);

  let gltf;
  try {
    gltf = await new GLTFLoader().loadAsync(MODEL_URL);
  } catch (err) {
    renderer.dispose();
    stage.remove();
    frame.replaceWith(photo);
    throw err;
  }
  const model = gltf.scene;
  scene.add(model);
  model.updateMatrixWorld(true);
  const machines = STEPS.map(([name, how, start, length], order) => {
    const node = model.getObjectByName(name);
    if (!node) throw new Error(`rack3d: no node ${name} in the model`);
    return machine(node, how, start, length, order, env);
  });
  const byName = new Map(machines.map((m) => [m.name, m]));
  // the status screen, once the page's two faces are in to draw it with
  await Promise.race([
    Promise.all(['600 40px "Space Grotesk"', '300 72px "Space Grotesk"', '500 29px "JetBrains Mono"']
      .map((f) => document.fonts.load(f))),
    new Promise((done) => { setTimeout(done, 1500); }),
  ]).catch(() => {});
  const screen = byName.has(SCREEN.node)
    ? statusScreen(byName.get(SCREEN.node), byName, units, renderer.capabilities.getMaxAnisotropy())
    : null;
  let version = 0;   // of the power states, for the screen
  const box = new Box3().setFromObject(model);
  const target = box.getCenter(new Vector3());
  const floor = contactShadow(box);
  scene.add(floor);
  const lastStep = Math.max(...machines.map((m) => m.start + m.length));
  const settled = Math.max(lastStep, ...machines.map((m) => m.powerAt + POWER.ramp));

  // ---- what is in question: picked (focus), pointed at in the list (hover) or here
  // under the pointer (point), and what the legend leaves out (muted)
  let focus = null;
  let hover = null;
  let point = null;
  let muted = new Set();

  // ---- a machine from outside the rack in the stack's place (ASIDE): loaded once, on
  // the first ask; `wanted` is what was asked for, `shown` what the stage has up
  const asides = new Map();
  let wanted = null;
  let shown = null;
  let swapping = false;
  let ask = 0;   // the latest pick: a load that lands after another pick is not shown
  const loadAside = (spec) => {
    if (!asides.has(spec.model)) {
      asides.set(spec.model, (async () => {
        const view = ASIDE[spec.model];
        if (!view) throw new Error(`no model ${spec.model}`);
        const { createGltfLaptop } = await import(LAPTOP_URL);
        const laptop = await createGltfLaptop(laptopScreen(spec.lines || [], renderer.capabilities.getMaxAnisotropy()), env);
        // the file is in metres, as the stack; the intro scales it to its centimetres
        laptop.root.scale.setScalar(1);
        laptop.setHinge(view.hinge);
        laptop.setPower(1);
        laptop.root.traverse((o) => {
          const mat = o.material;
          if (mat?.isMeshStandardMaterial && !mat.envMap) {
            mat.envMap = env;
            mat.envMapIntensity = ENV;
          }
        });
        laptop.root.visible = false;
        scene.add(laptop.root);
        laptop.root.updateMatrixWorld(true);
        const at = new Box3().setFromObject(laptop.root);
        const shadow = contactShadow(at);
        shadow.visible = false;
        scene.add(shadow);
        // its shaders before it is first shown; compile() only looks at what is visible
        laptop.root.visible = true;
        const compiled = renderer.compileAsync(laptop.root, camera, scene);
        laptop.root.visible = false;
        await compiled;
        return { view, laptop, box: at, target: at.getCenter(new Vector3()), shadow, distance: 1 };
      })().catch((err) => {
        console.warn('[rack3d] keeping the stack:', err);
        asides.delete(spec.model);
        return null;
      }));
    }
    return asides.get(spec.model);
  };
  const asideDistance = (a) => fitDistance(a.box, a.target, camera.aspect, a.view.margin,
    VIEW.yaw - VIEW.sway, VIEW.yaw + VIEW.sway, a.view.pitch);

  // the camera eases from where it is to where it is meant to be
  let wholeDistance = 4;
  const cam = { target: target.clone(), distance: 4, sway: 1 };
  const goal = { target: target.clone(), distance: 4, sway: 1 };
  const aim = () => {
    if (shown) {
      goal.target.copy(shown.target);
      goal.distance = shown.distance;
      goal.sway = shown.view.sway;
      allBtn.hidden = false;
      stage.classList.add('is-focus');
      return;
    }
    const m = focus && byName.get(focus);
    if (m) {
      const front = m.front.getCenter(new Vector3());
      goal.target.copy(front);
      goal.distance = Math.max(VIEW.focusNear, fitDistance(m.front, front, camera.aspect, VIEW.focusMargin,
        VIEW.yaw - VIEW.sway, VIEW.yaw + VIEW.sway));
      goal.sway = VIEW.focusSway;
    } else {
      goal.target.copy(target);
      goal.distance = wholeDistance;
      goal.sway = 1;
    }
    allBtn.hidden = !m;
    stage.classList.toggle('is-focus', !!m);
  };

  // What the stage shows changes behind a short dim: the canvas fades out, the stack or
  // the machine aside swaps in with the camera already where it belongs, and it fades
  // back. Asks that come in meanwhile are taken up when it changes.
  const present = (next) => {
    for (const a of [shown, next]) {
      if (!a) continue;
      a.laptop.root.visible = a === next;
      a.shadow.visible = a === next;
    }
    shown = next;
    model.visible = !next;
    floor.visible = !next;
    userYaw = 0;
    if (next) next.distance = asideDistance(next);
    aim();
    cam.target.copy(goal.target);
    cam.distance = goal.distance;
    cam.sway = goal.sway;
  };
  const swap = () => {
    if (swapping || wanted === shown) return;
    swapping = true;
    stage.classList.add('is-swapping');
    setTimeout(() => {
      swapping = false;
      present(wanted);
      kick();
      requestAnimationFrame(() => stage.classList.remove('is-swapping'));
      swap();
    }, reduced ? 0 : SWAP);
  };

  // ---- one frame at the time t (seconds since the stack started going together);
  // k is how far the camera and the dimming go toward where they are meant to be
  let userYaw = 0;
  const back = new Vector3();
  const ahead = new Vector3();
  function pose(t, k) {
    const lit = hover || focus;
    for (const m of machines) {
      const p = reduced ? 1 : clamp01((t - m.start) / m.length);
      if (t < m.start && !reduced) {
        look(m, 'hidden');
        continue;
      }
      const fade = clamp01(p / FADE);
      look(m, fade < 1 ? 'fading' : 'solid', fade);
      m.node.position.copy(m.home).addScaledVector(m.from, 1 - ease[m.how](p));
      const power = reduced ? 1 : clamp01((t - m.powerAt) / POWER.ramp);
      for (const lamp of m.lamps) {
        lamp.m.emissiveIntensity = lamp.base * power * lampLevel(lamp, m.state, m.load, t, reduced);
      }
      const glow = (lit && m.name !== lit) || muted.has(m.name) ? VIEW.dim : 1;
      if (m.glow !== glow) shade(m, Math.abs(glow - m.glow) < 0.004 ? glow : m.glow + (glow - m.glow) * k);
    }
    cam.target.lerp(goal.target, k);
    cam.distance += (goal.distance - cam.distance) * k;
    cam.sway += (goal.sway - cam.sway) * k;
    const sway = reduced ? 0 : Math.sin((t / VIEW.swaySeconds) * Math.PI * 2) * VIEW.sway * cam.sway;
    if (shown) shown.laptop.setLeds(t);
    orbit(back, VIEW.yaw + sway + userYaw, shown ? shown.view.pitch : VIEW.pitch);
    camera.position.copy(cam.target).addScaledVector(back, cam.distance);
    camera.lookAt(cam.target);
    camera.updateMatrixWorld();
  }

  // the tag stands over the middle of the front's top edge, kept inside the stage
  let pinFor = null;
  let pinWidth = 0;
  function placePin() {
    const name = point || hover || focus;
    const m = !shown && name && units.has(name) && byName.get(name);
    if (!m || m.see === 'hidden') {
      pin.classList.remove('is-on');
      return;
    }
    if (pinFor !== name) {
      pinFor = name;
      const unit = units.get(name);
      pinName.textContent = unit.label;
      pinSub.textContent = unit.sub || '';
      pinWidth = pin.offsetWidth;
    }
    m.front.getCenter(ahead);
    ahead.y = m.front.max.y;
    ahead.add(m.node.position).sub(m.home).project(camera);
    const w = stage.clientWidth;
    const h = stage.clientHeight;
    const x = Math.min(w - pinWidth / 2 - 10, Math.max(pinWidth / 2 + 10, ((ahead.x + 1) / 2) * w));
    const y = Math.min(h - 10, Math.max(48, ((1 - ahead.y) / 2) * h));
    pin.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
    pin.classList.add('is-on');
  }

  function resize() {
    const w = stage.clientWidth;
    const h = stage.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    wholeDistance = fitDistance(box, target, camera.aspect);
    if (shown) shown.distance = asideDistance(shown);
    aim();
  }

  // the clock runs only while the stack is on screen and showing, so nothing is missed
  let t = 0;
  let last = 0;
  let frameId = 0;
  let visible = false;
  let showing = false;
  let lastDraw = 0;
  const draw = (k = 1) => {
    pose(t, reduced ? 1 : k);
    screen?.update(point || hover || focus, version);
    renderer.render(scene, camera);
    placePin();
  };
  const tick = (now) => {
    frameId = requestAnimationFrame(tick);
    const dt = Math.min(0.1, (now - last) / 1000);
    last = now;
    t = Number.isFinite(HOLD) ? HOLD : t + dt;
    // past the build only the sway and the lamps move: they need no more than idleFps
    if (t > settled + 1 && now - lastDraw < 1000 / VIEW.idleFps - 2) return;
    const step = Math.min(0.1, (now - lastDraw) / 1000);
    lastDraw = now;
    draw(1 - Math.exp(-step * VIEW.settle));
  };
  const running = () => visible && showing && !document.hidden && !reduced;
  const update = () => {
    if (running() && !frameId) {
      last = performance.now();
      lastDraw = last;
      frameId = requestAnimationFrame(tick);
    } else if (!running() && frameId) {
      cancelAnimationFrame(frameId);
      frameId = 0;
    }
    if (reduced && visible && showing) draw();
  };
  // a change while nothing runs is drawn at once; a running clock picks it up itself
  const kick = () => {
    if (!frameId && showing && visible) draw();
  };

  new ResizeObserver(() => {
    resize();
    if (!frameId && showing) draw();
  }).observe(stage);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    update();
  }, { threshold: 0.35 }).observe(stage);
  document.addEventListener('visibilitychange', update);
  // the screen's clock: a still stack is drawn again when the minute turns
  if (screen) setInterval(() => { if (screen.stale()) kick(); }, 15000);

  // ---- picking: the machine whose box the ray under the pointer enters first
  const ray = new Vector3();
  const pickAt = (x, y) => {
    if (shown) return null;
    const r = stage.getBoundingClientRect();
    ray.set(((x - r.left) / r.width) * 2 - 1, -((y - r.top) / r.height) * 2 + 1, 0.5).unproject(camera)
      .sub(camera.position).normalize();
    let best = null;
    let near = Infinity;
    for (const m of machines) {
      if (!units.has(m.name) || m.see === 'hidden') continue;
      const d = hitBox(camera.position, ray, m.box);
      if (d < near) {
        near = d;
        best = m.name;
      }
    }
    return best;
  };
  const tell = (type, name) => figure.dispatchEvent(new CustomEvent(type, { detail: { name } }));
  const pointAt = (name) => {
    if (name === point) return;
    point = name;
    stage.classList.toggle('is-over', !!name);
    tell('rack3d:point', name);
    kick();
  };

  // a sideways drag turns the stack, up and down stays the page's scroll; a press that
  // hardly moves picks what is under it, or, on nothing, goes back to the whole
  let drag = null;
  stage.addEventListener('pointerdown', (e) => {
    drag = { x: e.clientX, y: e.clientY, yaw: userYaw, moved: false };
    stage.setPointerCapture(e.pointerId);
    stage.classList.add('is-dragging');
  });
  stage.addEventListener('pointermove', (e) => {
    if (!drag) {
      if (e.pointerType === 'mouse') pointAt(pickAt(e.clientX, e.clientY));
      return;
    }
    if (Math.hypot(e.clientX - drag.x, e.clientY - drag.y) > 6) drag.moved = true;
    userYaw = drag.yaw + (e.clientX - drag.x) * VIEW.drag;
    if (!frameId) draw();
  });
  const drop = () => {
    drag = null;
    stage.classList.remove('is-dragging');
  };
  stage.addEventListener('pointerup', (e) => {
    const tap = drag && !drag.moved;
    drop();
    // a tap on the machine aside leaves it be; the button goes back to the stack
    if (!tap || shown) return;
    const name = pickAt(e.clientX, e.clientY);
    if (name) tell('rack3d:pick', name);
    api.focus(name);
  });
  stage.addEventListener('pointercancel', drop);
  stage.addEventListener('pointerleave', () => pointAt(null));

  const show = (on) => {
    showing = on;
    frame.classList.toggle('is-3d', on);
    viewBtn.textContent = on ? 'Photo' : '3D';
    viewBtn.setAttribute('aria-pressed', String(!on));
    update();
  };
  const replay = () => {
    t = 0;
    userYaw = 0;
    api.focus(null);
    if (!frameId) draw();
  };
  viewBtn.addEventListener('click', () => show(!showing));
  replayBtn.addEventListener('click', replay);
  allBtn.addEventListener('click', () => api.focus(null));

  const api = {
    replay,
    show,
    /** Turns to the machine and dims the rest; null goes back to the whole stack. Either
     *  brings the stack back if a machine from outside it stands in its place. */
    focus(name) {
      ask++;
      wanted = null;
      focus = byName.has(name) ? name : null;
      aim();
      swap();
      kick();
    },
    /** Shows a machine from outside the rack in the stack's place: { model, name, lines },
     *  the model one of ASIDE's and the lines what its display shows. It loads the first
     *  time; until it is in, the stack stays, turned back to the whole. */
    aside(spec) {
      const mine = ++ask;
      focus = null;
      aim();
      kick();
      loadAside(spec).then((a) => {
        if (mine !== ask) return;   // something else was picked meanwhile
        wanted = a;
        swap();
      });
    },
    /** Lights the machine as long as the list points at it; null lets it go. */
    hover(name) {
      hover = byName.has(name) ? name : null;
      kick();
    },
    /** Dims these machines, the ones the legend filters out. */
    mute(names) {
      muted = new Set(names);
      kick();
    },
    /** 'on', 'standby', 'off' or 'down', and how busy the probe says it is (0 to 1), or
     *  null where it says nothing. */
    power(name, state, load = null) {
      const m = byName.get(name);
      if (!m) return;
      const cpu = Number.isFinite(load) ? Math.min(1, Math.max(0, load)) : null;
      if (m.state === state && m.cpu === cpu) return;
      m.state = state;
      m.cpu = cpu;
      m.load = cpu ?? 0.3;
      version++;
      kick();
    },
  };

  // every shader the build will need, compiled before the first frame: the fade's
  // transparent ones and the solid ones, so nothing stalls halfway through
  resize();
  cam.distance = goal.distance;
  for (const m of machines) look(m, 'fading', 0);
  await renderer.compileAsync(scene, camera);
  for (const m of machines) look(m, 'solid');
  await renderer.compileAsync(scene, camera);
  pose(0, 1);

  frame.append(controls);
  show(true);
  return api;
}
