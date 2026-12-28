/* The stack from forma (models/ there) in place of the rack photo in #inventory: the two LACK
   tables, everything under and on them and the two towers beside them, opened in the dark
   in their place, the switch running its self test, then eased back from and lit (INTROS,
   POST; ?rackintro=build has them come together from the bottom up instead), and then
   swaying slowly; a sideways drag turns them. The photo stays underneath: it is
   what shows until the model is in, and one press brings it back.

   It shows what the elevation beside it says (concept.js wires the two): every machine's
   lamps as its power state has them (power()), the one picked turned to and lit while the
   rest dim (focus()), the one pointed at in the list lit (hover()), and a tag over whichever is in question. The Surface on
   top shows all of it on its display, the rack's status screen (SCREEN). A click on a
   machine fires rack3d:pick on the figure, the pointer resting on one rack3d:point, both
   with its node's name. A machine from outside the rack that has a model of its own takes
   the stack's place on the stage while it is picked (aside(), ASIDE): the laptops, the
   tablet and the iMac.

   The model is stack.gltf beside this file, written by forma's models/export_web.py from
   models/stack.blend there and copied here by its npm run vendor: one node per machine, by name, fronts facing +z, metres.
   Everything tunable is in STEPS, POWER, LAMPS, VIEW, SCREEN, INTROS, POST, HALO and BOOT. */
import {
  AdditiveBlending, AgXToneMapping, Box3, CanvasTexture, Color, DirectionalLight, Float32BufferAttribute, GLTFLoader, Matrix4,
  Mesh, MeshBasicMaterial, PMREMGenerator, PerspectiveCamera, PlaneGeometry, RoomEnvironment, SRGBColorSpace, Scene,
  Vector3, WebGLRenderer,
} from '../../intro/vendor/three.bundle.min.js?v=e30641a573';

// the version belongs to the model: export_web.py prints it after every export
const MODEL_URL = new URL('stack.gltf?v=5ef3364e54', import.meta.url).href;
const DEG = Math.PI / 180;
const ENV = 0.54;   // how strongly the room's reflection shows
// how far up the room's light goes once it is in: the key, the fill and the reflections
const ROOM = 0.58;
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
  ['a1311', 'set', 8.15, 0.8],
  ['al1716', 'set', 8.5, 0.8],
  ['a1243', 'set', 8.85, 0.6],
];
const FADE = 0.3;                 // of a step's length, spent coming out of nothing
// then the lamps, one machine after the other from the bottom, each warming up over `ramp`
const POWER = { at: 8.8, apart: 0.12, ramp: 0.35 };
// lamps that come and go with traffic; the others just stay lit
const BUSY = new Set(['led_drive', 'led_drive_status', 'led_link', 'led_link-100', 'led_activity']);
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
  pitch: 9,         // above the middle of a machine in question
  wholePitch: 15,   // and above the middle of the whole stack
  turn: 30,         // how far either way the whole stack turns, sway and drag together
  fit: 1.04,        // room round the stack at its widest turn (VIEW.turn)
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

// The cinematic openings, in place of the build (INTRO, or ?rackintro=pullback|crane|cascade
// to see another; ?rackintro=build is the build above). The stack stands from the first frame, in
// the dark, the camera on its front; its lamps come on, then the room's light, and
// the camera pulls back to the whole (VIEW). Each is made for the stack once it is in:
// powerAt(m, i) when machine m's lamps come on (i its place bottom up), shot(t, whole) the
// camera at t ({ target, distance, yaw, pitch }; whole is where it ends), pull [from, to] the seconds the
// camera takes from the shot to the whole, light [from, to] those the room's light takes
// to come up (the violet rim first). Halos glow round the lamps, strongest in the dark.
const INTRO_PARAM = new URLSearchParams(location.search).get('rackintro');
const INTRO = INTRO_PARAM || 'pullback';
// halos: how strong in the dark and once lit, their size (m) and how much bigger than the
// lamp, the biggest lamp that gets one; how hot the lamps run in the dark; how much of the
// violet rim the dark keeps, so the stack is a shape in it and not nothing; how long a
// lamp takes to catch
const HALO = { dark: 1, lit: 0, size: [0.011, 0.045], grow: 4, biggest: 0.03, gap: 0.0015, most: 160, hot: 1.4, edge: 0.1, ramp: 0.5 };
// how far the room's light is already up by the end of the pull back: a little of it
// comes in with the camera, so the stack is more than its lamps while it widens
const DUSK = 0.28;
// the faintest blue, with a touch of violet, on the fronts while the lamps come on, up over these seconds, so the stack
// is there to be seen being switched on; it goes as the room's light comes
const WAKE = { color: '#a2a4ff', light: 0.09, over: [0.2, 1.4] };
// The switch's power-on self test, which the pullback opens on: its power light comes on,
// then a run of amber goes once across every port light from the left, green right
// behind it, each light holding a moment (trail) after the run has passed; then all dark
// a moment before the links come up as they are. In seconds of the opening.
const POST = {
  node: 'es48lite',
  power: 0.4,
  amber: [0.8, 1.9],   // the run's start at the first port and the last
  green: [1.1, 2.2],
  trail: 0.25,
  dark: 0.3,
  colors: { amber: '#ffae2a', system: '#ffffff' },   // amber as the palette's led_link-100
};
// how long the patch cables take to fade in, from the start of the pull back
const CABLES = 1.8;
const inOut = (p) => (p < 0.5 ? 4 * p * p * p : 1 - (-2 * p + 2) ** 3 / 2);
const span = (t, [a, b]) => clamp01((t - a) / (b - a));
// a fixed shuffle, so the cascade comes on the same way every time
const shuffled = (n, seed) => {
  const order = [...Array(n).keys()];
  let s = seed;
  for (let i = n - 1; i > 0; i--) {
    s = (s * 16807) % 2147483647;
    const j = s % (i + 1);
    [order[i], order[j]] = [order[j], order[i]];
  }
  return order;
};
const INTROS = {
  // dead ahead on the switch, all of it in frame, drifting back a little while it runs its
  // self test (POST); while it runs, the rest of the stack and the towers already come on
  // round it from the switch out, it last, and the camera pulls straight back and swings
  // round to the whole, still in the dark, before the room's light comes up
  pullback: ({ byName, machines, camera }) => {
    const sw = byName.get(POST.node);
    const front = sw.front.getCenter(new Vector3());
    const up = POST.green[1] + POST.trail + POST.dark;
    const away = (m) => m.front.getCenter(new Vector3()).distanceTo(front);
    const near = machines.filter((m) => m !== sw).sort((a, b) => away(a) - away(b));
    const halfWidth = (sw.front.max.x - sw.front.min.x) / 2;
    // beside the words it stays in the stack's own column; alone on a phone it fills the width
    const beside = matchMedia('(min-width:1141px)');
    return {
      post: sw,
      powerAt: (m) => (m === sw ? up : POST.amber[0] + 0.5 + near.indexOf(m) * 0.08),
      shot: (t) => {
        const fit = halfWidth * (beside.matches ? 2.1 : 1.14) / (Math.tan((VIEW.fov / 2) * DEG) * Math.min(camera.aspect, 1.6));
        return { target: front, distance: Math.max(0.75, fit) * (1 + 0.08 * inOut(span(t, [0, up]))), yaw: 0, pitch: 0 };
      },
      // the pull starts in the dark, so the whole stack and the towers beside it show as
      // their lamps first; the room's light only comes up once it is all in frame
      pull: [up + 0.2, up + 3.4],
      light: [up + 3.6, up + 5.8],
    };
  },
  // close on the Dell low in the stack, its power light breathing, looking a little up;
  // the camera rises with the lamps as they come on up the stack, to the status screen
  // on top, and there pulls back
  crane: ({ target, box, byName }) => {
    const low = byName.get('r720').front.getCenter(new Vector3());
    const high = byName.get('ds918').front.getCenter(new Vector3());
    const at = new Vector3();
    const near = 0.5;
    return {
      powerAt: (m, i) => 0.6 + i * 0.24,
      shot: (t) => {
        const p = inOut(span(t, [0.5, 4.4]));
        at.lerpVectors(low, high, p);
        at.x = target.x;
        at.z = target.z;
        return { target: at, distance: box.max.z - target.z + near, yaw: 6 - 6 * p, pitch: -6 + 10 * p };
      },
      pull: [4.2, 8.4],
      light: [4.4, 7.4],
    };
  },
  // a macro of the switch's ports; its links wake first, then the rest of the stack comes
  // on at random round it, flickering, and the camera drifts out and round
  cascade: ({ box, byName, machines }) => {
    const hero = byName.get('es48lite');
    const front = hero.front.getCenter(new Vector3());
    const order = shuffled(machines.length, 720);
    return {
      powerAt: (m) => (m === hero ? 0.7 : 1.9 + order.indexOf(machines.indexOf(m)) * 0.11),
      shot: (t) => ({ target: front, distance: 0.26 + 0.08 * span(t, [0, 3.4]), yaw: -14, pitch: 4 }),
      pull: [3.4, 8.8],
      light: [3.9, 7.6],
    };
  },
};

// The Acer on the upper table is chimera's console, on the end of the VGA cable from the
// Supermicro: SUBSTRAT's screen for it (substrat.webp beside this file, 1280 x 1024 as its
// panel is; substrat.html is the same screen as a page of its own, moving).
const CONSOLE = {
  node: 'al1716',
  image: new URL('substrat.webp?v=22838efd88', import.meta.url).href,
  size: [1280, 1024],               // the panel's 5:4
  glow: 1.1,
};

// The Surface on the upper table is the rack's status screen: every machine the list
// has, with its light, its state and, while the probe reports it, its load; the rack's
// time over them, the one in question marked. Drawn on a canvas that its display shows.
const SCREEN = {
  node: 'surfacepro5',
  rack: 'SUBSTRAT',                 // the rack's name and type, as its nameplate has them
  type: 'MAIN RACK · MR-01',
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
// In an opening the status screen boots first, verbosely, from when the Surface gets power:
// the kernel's lines, then systemd's, a probe of each machine in the rack with its state,
// then the status screen. seconds: how long it takes, size the type, line its leading.
const BOOT = {
  seconds: 3.2,
  size: 15,
  line: 19,
  ok: '#5fd77a',
  wait: '#f2c14e',
  fail: '#e0524d',
  kernel: [
    [0.0, 'Linux version 6.12.6-surface (build@rack-01) (gcc 14.2.0) #1 SMP PREEMPT_DYNAMIC'],
    [0.0, 'Command line: BOOT_IMAGE=/vmlinuz root=/dev/nvme0n1p2 ro console=tty1 loglevel=7'],
    [0.0, 'DMI: Microsoft Corporation Surface Pro/Surface Pro'],
    [0.0142, 'ACPI: Core revision 20240827'],
    [0.0623, 'smpboot: CPU0: Intel(R) Core(TM) i5-7300U CPU @ 2.60GHz (family: 0x6, model: 0x8e)'],
    [0.1188, 'smp: Brought up 1 node, 4 CPUs'],
    [0.3025, 'PCI: Using configuration type 1 for base access'],
    [0.4410, 'usbcore: registered new interface driver usbhid'],
    [0.5119, 'nvme nvme0: 4/0/0 default/read/poll queues'],
    [0.5233, ' nvme0n1: p1 p2'],
    [0.7348, 'i915 0000:00:02.0: [drm] Panel: 2736x1824'],
    [0.8814, 'fbcon: i915drmfb (fb0) is primary device'],
    [1.0201, 'EXT4-fs (nvme0n1p2): mounted filesystem with ordered data mode'],
    [1.2049, 'systemd[1]: systemd 256 running in system mode'],
    [1.2110, 'systemd[1]: Hostname set to <rack-01>.'],
  ],
  units: [
    'Started Journal Service.',
    'Finished Load Kernel Modules.',
    'Mounted /boot/efi.',
    'Reached target Local File Systems.',
    'Started Network Time Synchronization.',
    'Started WPA supplicant.',
    'Reached target Network.',
  ],
  done: ['Started rack status display.', 'Reached target Graphical Interface.'],
};

// The models that can stand in the stack's place, by the name the sheet gives them,
// loaded the first time they are asked for: the lid open this far (where there is one),
// looked at from this far above, with this much room round it, swaying this much of the
// stack's sway, and how it is opened. Each display shows the sheet in a terminal on the
// desktop its system has.
//   cf-qv9: kira, the intro's laptop (intro/laptop), over the desktop in its theme;
//   the rest from forma's models/, one script each (a2141.py and so on), exported by
//   export_web.py, with --apart lid where the lid turns; the version after each file is
//   the one export_web.py prints:
//   a2141: aoi, the 16-inch MacBook Pro of 2019, on a Mac's desktop, Terminal in Dracula;
//   a1534: ceres, the 12-inch MacBook of 2017, Ghostty; its base a wedge 2.8 degrees back;
//   a1502: rubicon, the 13-inch MacBook Pro of 2014, KDE Plasma (Kubuntu);
//   elitebook2570p: delta, HP's EliteBook 2570p, KDE Plasma (Arch);
//   yogabook: motte, Lenovo's Yoga Book, Windows 11 in its teal;
//   surfacepro7: kolibri, the Surface Pro 7 on its kickstand, its Type Cover before it;
//   a1311: orcus, the 21.5-inch iMac of 2011, Terminal.
const MAC = { fill: 'rgba(40,42,54,.97)', head: '#21222c', ink: '#f8f8f2' };
const LAPTOP = { hinge: 112, pitch: 21, margin: 1.08, sway: 0.7 };
const ASIDE = {
  'cf-qv9': { ...LAPTOP, open: letsnote },
  a2141: { ...LAPTOP, open: model('a2141.gltf?v=5ec397a5f1', macScreen(MAC)) },
  a1534: { ...LAPTOP, open: model('a1534.gltf?v=8fb136fa16',
    macScreen({ fill: 'rgba(40,44,52,.97)', head: '#21252b', ink: '#ffffff' }), 2.797) },
  a1502: { ...LAPTOP, open: model('a1502.gltf?v=e5497ec98d', plasmaScreen) },
  elitebook2570p: { ...LAPTOP, hinge: 116, open: model('elitebook2570p.gltf?v=db52b605b7', plasmaScreen) },
  yogabook: { ...LAPTOP, hinge: 116, open: model('yogabook.gltf?v=985b2a5843', windowsScreen) },
  surfacepro7: { pitch: 18, margin: 1.1, sway: 0.7, open: model('surfacepro7.gltf?v=5f25bb49c2', windowsScreen) },
  a1311: { pitch: 9, margin: 1.12, sway: 0.6, open: model('a1311.gltf?v=ddd97e93a8',
    macScreen({ fill: 'rgba(30,30,30,.97)', head: '#2b2b2b', ink: '#f2f2f2' })) },
};
const LAPTOP_URL = '../../intro/laptop/GltfLaptop.js?v=130d78cf23';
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

/** The display under node: the mesh in the material 'screen', given the coordinates
 *  across its face that the model leaves out, for a picture to go on it: across x and
 *  up y in the frame of the part it is joined into (a lid, or the machine), whichever
 *  way the export laid the mesh's own axes (the iMac's lie on their side), and however
 *  far a lid stands open; its face toward +z, upright or leaning back. Its width over
 *  its height along that face goes in userData.aspect. */
function screenOf(node) {
  let mesh = null;
  node.traverse((o) => {
    if (o.isMesh && o.material.name === 'screen') mesh = o;
  });
  if (!mesh) return null;
  // into the frame of the part it is joined into: the node over its <part>-mesh, as
  // export_web.py names them (three.js may put a group between that and the mesh)
  let held = mesh;
  while (held !== node && !held.name.endsWith('-mesh')) held = held.parent;
  const frame = held === node ? node : held.parent;
  const into = new Matrix4();
  for (let o = mesh; o !== frame; o = o.parent) {
    o.updateMatrix();
    into.premultiply(o.matrix);
  }
  const pos = mesh.geometry.attributes.position;
  const at = Array.from({ length: pos.count }, (_, i) => new Vector3().fromBufferAttribute(pos, i).applyMatrix4(into));
  const { min, max } = new Box3().setFromPoints(at);
  const uv = new Float32Array(pos.count * 2);
  at.forEach((p, i) => {
    uv[i * 2] = (p.x - min.x) / (max.x - min.x);
    uv[i * 2 + 1] = (p.y - min.y) / (max.y - min.y);
  });
  mesh.geometry.setAttribute('uv', new Float32BufferAttribute(uv, 2));
  mesh.userData.aspect = (max.x - min.x) / Math.hypot(max.y - min.y, max.z - min.z);
  return mesh;
}

/** The status screen on machine m's display (SCREEN): a canvas to light it. update(lit,
 *  version) paints it again when the minute, the machine in question or the version of
 *  the power states moved on; stale() says the minute has. Null if m has no display. */
function statusScreen(m, byName, units, anisotropy) {
  const mesh = screenOf(m.node);
  if (!mesh) return null;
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
    ctx.fillText(SCREEN.rack, PAD, 84);
    ctx.fillStyle = SCREEN.dim;
    ctx.font = font(400, 19, SCREEN.mono);
    ctx.fillText(`${SCREEN.type} · ${rows.length} MACHINES`, PAD, 120);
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

  // the boot's lines, the probes in the order the screen lists the machines; each one
  // [kind, text], kind 'k' a kernel line, or the systemd status it shows
  const probe = { on: ['ok', 'online'], standby: ['wait', 'on demand'], off: ['skip', 'reserve'], down: ['fail', 'down'] };
  const bootLines = () => [
    ...BOOT.kernel.map(([at, text]) => ['k', `[${at.toFixed(6).padStart(12)}] ${text}`]),
    ...BOOT.units.map((text) => ['ok', text]),
    ...rows.map(([name, unit]) => {
      const [kind, word] = probe[byName.get(name)?.state || 'on'];
      return [kind, `rack-probe@${unit.label}.service: ${word}`];
    }),
    ...BOOT.done.map((text) => ['ok', text]),
  ];
  const TAG = { ok: ['  OK  ', BOOT.ok], wait: [' WAIT ', BOOT.wait], skip: [' SKIP ', SCREEN.dim], fail: ['FAILED', BOOT.fail] };
  function paintBoot(shown) {
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, W, H);
    const lines = bootLines().slice(0, shown);
    const fit = Math.floor((H - 24) / BOOT.line);
    ctx.font = font(400, BOOT.size, SCREEN.mono);
    ctx.textBaseline = 'alphabetic';
    ctx.textAlign = 'left';
    const tagWidth = ctx.measureText('[FAILED] ').width;
    lines.slice(-fit).forEach(([kind, text], i) => {
      const y = 22 + (i + 1) * BOOT.line - 4;
      if (kind === 'k') {
        ctx.fillStyle = 'rgba(236,235,231,.72)';
        ctx.fillText(text, 16, y);
        return;
      }
      const [tag, colour] = TAG[kind];
      ctx.fillStyle = SCREEN.ink;
      ctx.fillText('[', 16, y);
      ctx.fillStyle = colour;
      ctx.fillText(tag, 16 + ctx.measureText('[').width, y);
      ctx.fillStyle = SCREEN.ink;
      ctx.fillText(']', 16 + ctx.measureText(`[${tag}`).width, y);
      ctx.fillText(text, 16 + tagWidth, y);
    });
    // the cursor under the last line, while it is still going
    if (shown && shown < bootLines().length) {
      ctx.fillStyle = SCREEN.ink;
      ctx.fillRect(16, 22 + Math.min(lines.length, fit) * BOOT.line + 4, 9, 3);
    }
    map.needsUpdate = true;
  }

  let painted = '';
  return {
    /** lit: the machine in question; version: of the power states; boot: seconds since
     *  the Surface got power in an opening (the boot shows until BOOT.seconds), or null. */
    update(lit, version, boot = null) {
      if (boot != null && boot < BOOT.seconds) {
        const total = bootLines().length;
        // the kernel's lines come quickly, systemd's at a steadier pace
        const shown = boot <= 0 ? 0 : Math.min(total, Math.ceil(total * (boot / BOOT.seconds) ** 0.75));
        const key = `boot|${shown}|${version}`;
        if (key === painted) return;
        painted = key;
        paintBoot(shown);
        return;
      }
      const key = `${minute()}|${lit}|${version}`;
      if (key === painted) return;
      painted = key;
      paint(lit);
    },
    stale: () => !painted.startsWith(`${minute()}|`),
  };
}

/** chimera's console on the Acer (CONSOLE): its picture on the display, black until the
 *  picture is in. Null if m has no display. */
function consoleScreen(m, anisotropy) {
  const mesh = screenOf(m.node);
  if (!mesh) return null;
  const [W, H] = CONSOLE.size;
  const canvas = document.createElement('canvas');
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#000';
  ctx.fillRect(0, 0, W, H);
  const map = new CanvasTexture(canvas);
  map.colorSpace = SRGBColorSpace;
  map.anisotropy = anisotropy;
  const picture = new Image();
  picture.onload = () => {
    ctx.drawImage(picture, 0, 0, W, H);
    map.needsUpdate = true;
  };
  picture.src = CONSOLE.image;
  const mat = mesh.material;
  mat.color.set(0x000000);
  mat.emissive.set(0xffffff);
  mat.emissiveMap = map;
  mat.userData.env = 0;
  mat.envMapIntensity = 0;
  mat.needsUpdate = true;
  const lamp = m.lamps.find((l) => l.m === mat);
  if (lamp) lamp.base = CONSOLE.glow;
  return mesh;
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

// the apple in the menu bar, as forma's models/logos/apple.svg has it (814 x 1000)
const APPLE = 'M788.1 340.9c-5.8 4.5-108.2 62.2-108.2 190.5 0 148.4 130.3 200.9 134.2 202.2-.6 3.2-20.7 71.9-68.7 141.9-42.8 61.6-87.5 123.1-155.5 123.1s-85.5-39.5-164-39.5c-76.5 0-103.7 40.8-165.9 40.8s-105.6-57-155.5-127C46.7 790.7 0 663 0 541.8c0-194.4 126.4-297.5 250.8-297.5 66.1 0 121.2 43.4 162.7 43.4 39.5 0 101.1-46 176.3-46 28.5 0 130.9 2.6 198.3 99.2zm-234-181.5c31.1-36.9 53.1-88.1 53.1-139.3 0-7.1-.6-14.3-1.9-20.1-50.6 1.9-110.8 33.7-147.1 75.8-28.5 32.4-55.1 83.6-55.1 135.5 0 7.8 1.3 15.6 1.9 18.1 3.2.6 8.4 1.3 13.6 1.3 45.4 0 102.5-30.4 135.5-71.3z';

/** What the sheet says after `key:` on one of its lines, or ''. */
function field(runs, key) {
  const find = new RegExp(`(?:^|\\s)${key}:\\s*(.+)$`);
  for (const line of runs) {
    const m = line.map((r) => r[0]).join('').match(find);
    if (m) return m[1].trim();
  }
  return '';
}

/** The sheet's user and host, as its first line has them: lucya@Ceres. */
function whoOf(runs) {
  const m = runs.map((l) => l.map((r) => r[0]).join('')).join('\n').match(/([\w.-]+)@([\w.-]+)/);
  return m ? { user: m[1], host: m[2] } : { user: 'lucya', host: 'localhost' };
}

/** A colour as the page writes it (#rgb, #rrggbb or rgb(r, g, b)) in 0-255 parts. */
function rgbOf(c) {
  const hex = c.match(/^#([\da-f]{3}|[\da-f]{6})$/i);
  if (hex) {
    const h = hex[1].length === 3 ? [...hex[1]].map((d) => d + d).join('') : hex[1];
    return [0, 2, 4].map((i) => Number.parseInt(h.slice(i, i + 2), 16));
  }
  const m = c.match(/rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)/);
  return m ? [Number(m[1]), Number(m[2]), Number(m[3])] : null;
}

const rgba = ([r, g, b], a) => `rgba(${r},${g},${b},${a})`;

/** How coloured a colour is, 0 for a grey; the desktops glow in the sheet's colours,
 *  not its greys and whites. */
function chroma([r, g, b]) {
  return (Math.max(r, g, b) - Math.min(r, g, b)) / 255;
}

/** The sheet's own colours, the most used first, the greys and near-whites left out. */
function huesOf(runs) {
  const count = new Map();
  for (const line of runs) {
    for (const [text, color] of line) {
      const rgb = color && rgbOf(color);
      if (!rgb || chroma(rgb) < 0.25) continue;
      const key = rgb.join(',');
      count.set(key, (count.get(key) || 0) + text.replace(/\s/g, '').length);
    }
  }
  return [...count].sort((a, b) => b[1] - a[1]).map(([k]) => k.split(',').map(Number));
}

/** A canvas W wide in the display's own proportions, drawn by draw(ctx, W, H), as a
 *  texture for it. */
function painted(aspect, anisotropy, draw) {
  const W = 1600;
  const H = Math.round(W / (aspect || 1.6));
  const canvas = document.createElement('canvas');
  canvas.width = W;
  canvas.height = H;
  draw(canvas.getContext('2d'), W, H);
  const map = new CanvasTexture(canvas);
  map.colorSpace = SRGBColorSpace;
  map.anisotropy = anisotropy;
  return map;
}

/** A dark desktop with the sheet's colours glowing through it from `blooms`
 *  ([x, y, radius, alpha] in parts of the width), the most used colour first. */
function wallpaper(ctx, W, H, top, bottom, hues, blooms) {
  const wall = ctx.createLinearGradient(0, 0, 0, H);
  wall.addColorStop(0, top);
  wall.addColorStop(1, bottom);
  ctx.fillStyle = wall;
  ctx.fillRect(0, 0, W, H);
  blooms.forEach(([x, y, r, a], i) => {
    const hue = hues[i % Math.max(1, hues.length)] || [120, 140, 200];
    const bloom = ctx.createRadialGradient(x * W, y * H, 0, x * W, y * H, r * W);
    bloom.addColorStop(0, rgba(hue, a));
    bloom.addColorStop(1, rgba(hue, 0));
    ctx.fillStyle = bloom;
    ctx.fillRect(0, 0, W, H);
  });
}

/** A window: its shadow, its body in `fill`, its head `head` high in `headFill`. */
function windowAt(ctx, x, y, w, h, r, fill, head, headFill) {
  ctx.save();
  ctx.shadowColor = 'rgba(0,0,0,.55)';
  ctx.shadowBlur = 40;
  ctx.shadowOffsetY = 12;
  ctx.fillStyle = fill;
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
  ctx.fill();
  ctx.restore();
  ctx.fillStyle = headFill;
  ctx.beginPath();
  ctx.roundRect(x, y, w, head, [r, r, 0, 0]);
  ctx.fill();
}

/** The whole sheet in the box, logo and all, as large as the box lets it be, cell by
 *  cell in its own colours (`ink` where it gives none), then the prompt and a cursor,
 *  a block or a bar. Returns the terminal's size in cells, for its title. */
function sheetInto(ctx, runs, box, prompt, ink, cursor = 'block') {
  const mono = '"JetBrains Mono", ui-monospace, monospace';
  const lines = [...runs];
  while (lines.length && !lines[0].some(([text]) => text.trim())) lines.shift();
  while (lines.length && !lines[lines.length - 1].some(([text]) => text.trim())) lines.pop();
  const cols = Math.max(40, ...lines.map((l) => [...l.map((r) => r[0]).join('')].length));
  const rows = lines.length + 2;
  ctx.font = `400 100px ${mono}`;
  const em = ctx.measureText('M').width / 100;
  const size = Math.min(box.w / (cols * em), box.h / (rows * 1.28));
  const LINE = size * 1.28;
  ctx.textAlign = 'left';
  ctx.textBaseline = 'alphabetic';
  ctx.font = `400 ${size.toFixed(2)}px ${mono}`;
  const cell = ctx.measureText('M').width;
  const ty = box.y + size;
  lines.forEach((line, i) => {
    let col = 0;
    for (const [text, color] of line) {
      ctx.fillStyle = color || ink;
      // cell by cell, so a glyph the font lacks cannot push the rest of the line along
      for (const ch of text) {
        if (ch.trim()) ctx.fillText(ch, box.x + col * cell, ty + i * LINE);
        col++;
      }
    }
  });
  const py = ty + (lines.length + 1) * LINE;
  ctx.fillStyle = ink;
  ctx.fillText(prompt, box.x, py);
  ctx.globalAlpha = 0.85;
  const cx = box.x + [...prompt].length * cell;
  if (cursor === 'bar') ctx.fillRect(cx, py - size * 0.82, Math.max(2, size * 0.12), size * 1.05);
  else ctx.fillRect(cx, py - size * 0.82, cell, size * 1.05);
  ctx.globalAlpha = 1;
  return { cols, rows };
}

/** A Mac's display: the menu bar, the dock, and the terminal the sheet names (Terminal
 *  or Ghostty) in the colours given, with the whole sheet in it and the zsh prompt
 *  under it. The desktop glows in the sheet's own colours. */
function macScreen({ fill, head, ink }) {
  return (runs, aspect, anisotropy) => painted(aspect, anisotropy, (ctx, W, H) => {
    const sans = '"Space Grotesk", system-ui, sans-serif';
    const mono = '"JetBrains Mono", ui-monospace, monospace';
    const hues = huesOf(runs);
    wallpaper(ctx, W, H, '#1f2140', '#0b0c15', hues, [[0.82, 0.92, 0.7, 0.42], [0.08, 0.12, 0.5, 0.14],
      [0.5, 1.1, 0.55, 0.18]]);
    const ghostty = /ghostty/i.test(field(runs, 'Terminal'));
    const app = ghostty ? 'Ghostty' : 'Terminal';

    // the menu bar: the apple, the app and its menus, the battery where the sheet has one
    const BAR = 34;
    ctx.fillStyle = 'rgba(14,15,24,.5)';
    ctx.fillRect(0, 0, W, BAR);
    ctx.save();
    ctx.translate(28, 7);
    ctx.scale(0.0196, 0.0196);
    ctx.fillStyle = '#ecebe7';
    ctx.fill(new Path2D(APPLE));
    ctx.restore();
    ctx.textBaseline = 'middle';
    ctx.fillStyle = '#ecebe7';
    ctx.font = `600 19px ${sans}`;
    ctx.fillText(app, 66, BAR / 2 + 1);
    ctx.font = `400 19px ${sans}`;
    let mx = 66 + ctx.measureText(app).width + 26;
    for (const menu of [ghostty ? 'File' : 'Shell', 'Edit', 'View', 'Window', 'Help']) {
      ctx.fillText(menu, mx, BAR / 2 + 1);
      mx += ctx.measureText(menu).width + 24;
    }
    const text = runs.map((l) => l.map((r) => r[0]).join('')).join('\n');
    const charge = text.match(/(?:Charge\s*->|Battery[^:\n]*:)\s*(\d+)\s*%/);
    if (charge) {
      const level = Number(charge[1]) / 100;
      ctx.strokeStyle = 'rgba(236,235,231,.8)';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.roundRect(W - 70, 10, 40, 16, 4);
      ctx.stroke();
      ctx.fillRect(W - 28, 15, 3, 6);
      ctx.fillRect(W - 67, 13, 34 * level, 10);
      ctx.textAlign = 'right';
      ctx.fillText(`${Math.round(level * 100)}%`, W - 82, BAR / 2 + 1);
      ctx.textAlign = 'left';
    }

    // the dock, the terminal's tile lit
    const tiles = ['#5aa9ff', '#ff9f43', '#2b2d3a', '#50fa7b', '#bd93f9', '#ff6e67', '#f1fa8c', '#8be9fd'];
    const T = 54;
    const TG = 14;
    const dw = tiles.length * (T + TG) + TG;
    const dy = H - T - 30;
    ctx.fillStyle = 'rgba(236,235,231,.16)';
    ctx.beginPath();
    ctx.roundRect((W - dw) / 2, dy - 10, dw, T + 20, 22);
    ctx.fill();
    tiles.forEach((c, i) => {
      const x = (W - dw) / 2 + TG + i * (T + TG);
      ctx.fillStyle = c;
      ctx.globalAlpha = i === 2 ? 1 : 0.78;
      ctx.beginPath();
      ctx.roundRect(x, dy, T, T, 13);
      ctx.fill();
      ctx.globalAlpha = 1;
      if (i !== 2) return;
      ctx.fillStyle = '#ecebe7';
      ctx.font = `600 22px ${mono}`;
      ctx.fillText('>_', x + 10, dy + T / 2);
      ctx.beginPath();
      ctx.arc(x + T / 2, dy + T + 5, 2.5, 0, Math.PI * 2);
      ctx.fill();
    });

    // the terminal, its traffic lights, then the sheet
    const wx = 90;
    const wy = BAR + 26;
    const ww = W - wx * 2;
    const wh = dy - 22 - wy;
    const HEAD = 46;
    windowAt(ctx, wx, wy, ww, wh, 18, fill, HEAD, head);
    ['#ff5f57', '#febc2e', '#28c840'].forEach((c, i) => {
      ctx.fillStyle = c;
      ctx.beginPath();
      ctx.arc(wx + 26 + i * 24, wy + HEAD / 2, 7.5, 0, Math.PI * 2);
      ctx.fill();
    });
    const { user, host } = whoOf(runs);
    const PAD = 34;
    const { cols, rows } = sheetInto(ctx, runs, { x: wx + PAD, y: wy + HEAD + PAD * 0.8, w: ww - PAD * 2,
      h: wh - HEAD - PAD * 1.6 }, `${user}@${host} ~ % `, ink);
    ctx.fillStyle = 'rgba(236,235,231,.55)';
    ctx.font = `400 17px ${sans}`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(ghostty ? '~' : `${user} — -zsh — ${cols}×${rows}`, wx + ww / 2, wy + HEAD / 2 + 1);
    ctx.textAlign = 'left';
  });
}

/** KDE Plasma in Breeze Dark: the floating panel at the bottom, the launcher, the tasks
 *  with Konsole's lit, the tray; Konsole with its toolbar, the whole sheet in it and the
 *  zsh prompt under it. The wallpaper glows in the sheet's own colours. */
function plasmaScreen(runs, aspect, anisotropy) {
  return painted(aspect, anisotropy, (ctx, W, H) => {
    const sans = '"Space Grotesk", system-ui, sans-serif';
    const BLUE = '#3daee9';   // Breeze's highlight
    const hues = huesOf(runs);
    wallpaper(ctx, W, H, '#16202c', '#07090d', hues, [[0.15, 0.2, 0.75, 0.38], [0.9, 0.85, 0.6, 0.3],
      [0.55, 0.5, 0.4, 0.1]]);

    // the panel, floating, the launcher at its left end, the tasks, the tray at the right
    const P = 46;
    const py = H - P - 8;
    ctx.fillStyle = 'rgba(32,35,38,.96)';
    ctx.beginPath();
    ctx.roundRect(8, py, W - 16, P, 10);
    ctx.fill();
    ctx.strokeStyle = 'rgba(252,252,252,.07)';
    ctx.lineWidth = 1;
    ctx.stroke();
    const mid = py + P / 2;
    ctx.fillStyle = BLUE;
    ctx.beginPath();
    ctx.arc(36, mid, 14, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#fcfcfc';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.arc(36, mid, 6.5, 0, Math.PI * 2);
    ctx.stroke();
    const tasks = ['#3daee9', '#ff7139', '#1d99f3', '#7f8c8d', '#31363b'];
    tasks.forEach((c, i) => {
      const x = 78 + i * 46;
      if (i === tasks.length - 1) {
        ctx.fillStyle = 'rgba(61,174,233,.2)';
        ctx.beginPath();
        ctx.roundRect(x - 6, py + 4, 40, P - 8, 6);
        ctx.fill();
        ctx.fillStyle = BLUE;
        ctx.fillRect(x - 2, py + P - 6, 32, 3);
      }
      ctx.fillStyle = c;
      ctx.beginPath();
      ctx.roundRect(x, mid - 14, 28, 28, 6);
      ctx.fill();
      if (i === tasks.length - 1) {
        ctx.fillStyle = '#fcfcfc';
        ctx.font = '600 14px "JetBrains Mono", ui-monospace, monospace';
        ctx.textBaseline = 'middle';
        ctx.fillText('>_', x + 4, mid + 1);
      }
    });
    ctx.fillStyle = 'rgba(252,252,252,.72)';
    for (let i = 0; i < 4; i++) {
      ctx.beginPath();
      ctx.roundRect(W - 60 - i * 34, mid - 8, 16, 16, 4);
      ctx.fill();
    }

    // Konsole: the head with its title and buttons, the toolbar, the view
    const wx = 110;
    const wy = 44;
    const ww = W - wx * 2;
    const wh = py - 34 - wy;
    const HEAD = 38;
    const TOOLS = 36;
    windowAt(ctx, wx, wy, ww, wh, 8, '#232627', HEAD + TOOLS, '#2a2e32');
    ctx.fillStyle = 'rgba(252,252,252,.06)';
    ctx.fillRect(wx, wy + HEAD + TOOLS - 1, ww, 1);
    ctx.textBaseline = 'middle';
    ctx.fillStyle = 'rgba(252,252,252,.86)';
    ctx.font = `500 17px ${sans}`;
    ctx.textAlign = 'center';
    ctx.fillText('~ : zsh — Konsole', wx + ww / 2, wy + HEAD / 2 + 1);
    ctx.textAlign = 'left';
    ctx.fillStyle = '#31363b';
    ctx.beginPath();
    ctx.roundRect(wx + 12, wy + 9, 20, 20, 4);
    ctx.fill();
    // minimise, maximise, close
    ctx.strokeStyle = 'rgba(252,252,252,.86)';
    ctx.lineWidth = 2;
    const by = wy + HEAD / 2;
    const bx = wx + ww - 24;
    ctx.beginPath();
    ctx.moveTo(bx - 76, by - 3);
    ctx.lineTo(bx - 70, by + 3);
    ctx.lineTo(bx - 64, by - 3);
    ctx.moveTo(bx - 46, by + 3);
    ctx.lineTo(bx - 40, by - 3);
    ctx.lineTo(bx - 34, by + 3);
    ctx.stroke();
    ctx.fillStyle = 'rgba(252,252,252,.86)';
    ctx.beginPath();
    ctx.arc(bx, by, 9, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#2a2e32';
    ctx.beginPath();
    ctx.moveTo(bx - 3.5, by - 3.5);
    ctx.lineTo(bx + 3.5, by + 3.5);
    ctx.moveTo(bx + 3.5, by - 3.5);
    ctx.lineTo(bx - 3.5, by + 3.5);
    ctx.stroke();
    ctx.fillStyle = 'rgba(252,252,252,.7)';
    ctx.font = `400 15px ${sans}`;
    const ty = wy + HEAD + TOOLS / 2;
    let tx = wx + 18;
    for (const tool of ['New Tab', 'Split View']) {
      ctx.fillText(tool, tx, ty);
      tx += ctx.measureText(tool).width + 30;
    }
    tx = wx + ww - 18;
    ctx.textAlign = 'right';
    for (const tool of ['☰', 'Find', 'Paste', 'Copy']) {
      ctx.fillText(tool, tx, ty);
      tx -= ctx.measureText(tool).width + 30;
    }
    ctx.textAlign = 'left';
    const { user, host } = whoOf(runs);
    const PAD = 28;
    sheetInto(ctx, runs, { x: wx + PAD, y: wy + HEAD + TOOLS + PAD * 0.8, w: ww - PAD * 2,
      h: wh - HEAD - TOOLS - PAD * 1.6 }, `${user}@${host} ~ % `, '#fcfcfc');
  });
}

/** Windows 11, dark: the bloom in the sheet's accent colour (its WM Theme), the taskbar
 *  in the middle with the Terminal lit, and Windows Terminal with the shell the sheet
 *  names (PowerShell on its blue, or cmd on black), the whole sheet in it, the prompt
 *  under it. */
function windowsScreen(runs, aspect, anisotropy) {
  return painted(aspect, anisotropy, (ctx, W, H) => {
    const sans = '"Space Grotesk", system-ui, sans-serif';
    const hues = huesOf(runs);
    const theme = field(runs, 'WM Theme').match(/#[\da-f]{6}/i);
    const set = theme && rgbOf(theme[0]);
    // a grey accent cannot glow: the sheet's own colour stands in for it
    const accent = set && chroma(set) >= 0.2 ? set : hues[0] || [0, 120, 212];
    const lit = accent.map((v) => Math.round(v + (255 - v) * 0.45));
    wallpaper(ctx, W, H, '#0b0f18', '#05070b', [accent, ...hues], [[0.5, 0.5, 0.42, 0.55], [0.85, 0.15, 0.35, 0.18]]);
    // the bloom's petals, fanned out from under the middle
    ctx.save();
    ctx.translate(W * 0.5, H * 0.62);
    for (let i = 0; i < 7; i++) {
      ctx.save();
      ctx.rotate(-0.9 + i * 0.3);
      const petal = ctx.createLinearGradient(0, 0, 0, -H * 0.5);
      petal.addColorStop(0, rgba(accent, 0.05));
      petal.addColorStop(1, rgba(lit, 0.22));
      ctx.fillStyle = petal;
      ctx.beginPath();
      ctx.ellipse(0, -H * 0.26, W * 0.06, H * 0.27, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
    ctx.restore();

    // the taskbar: Start, search, the apps, the Terminal lit; the tray at the right
    const B = 52;
    const ty = H - B;
    ctx.fillStyle = 'rgba(30,30,32,.9)';
    ctx.fillRect(0, ty, W, B);
    ctx.fillStyle = 'rgba(255,255,255,.08)';
    ctx.fillRect(0, ty, W, 1);
    const S = 50;
    const apps = ['start', 'search', 'view', 'files', 'edge', 'store', 'term'];
    const x0 = W / 2 - (apps.length * S) / 2;
    const mid = ty + B / 2;
    apps.forEach((app, i) => {
      const cx = x0 + i * S + S / 2;
      if (app === 'term') {
        ctx.fillStyle = 'rgba(255,255,255,.08)';
        ctx.beginPath();
        ctx.roundRect(cx - 21, ty + 5, 42, B - 10, 6);
        ctx.fill();
        ctx.fillStyle = rgba(lit, 1);
        ctx.beginPath();
        ctx.roundRect(cx - 8, ty + B - 8, 16, 3, 1.5);
        ctx.fill();
      }
      ctx.lineWidth = 2;
      switch (app) {
        case 'start':
          ctx.fillStyle = '#4cc2ff';
          for (const dx of [-12, 1]) for (const dy of [-12, 1]) ctx.fillRect(cx + dx, mid + dy, 11, 11);
          break;
        case 'search':
          ctx.strokeStyle = 'rgba(255,255,255,.85)';
          ctx.beginPath();
          ctx.arc(cx - 2, mid - 2, 7, 0, Math.PI * 2);
          ctx.moveTo(cx + 3, mid + 3);
          ctx.lineTo(cx + 9, mid + 9);
          ctx.stroke();
          break;
        case 'view':
          ctx.strokeStyle = 'rgba(255,255,255,.85)';
          ctx.strokeRect(cx - 11, mid - 8, 13, 15);
          ctx.strokeRect(cx - 2, mid - 5, 13, 15);
          break;
        case 'files':
          ctx.fillStyle = '#f8c14b';
          ctx.beginPath();
          ctx.roundRect(cx - 12, mid - 9, 24, 19, 3);
          ctx.fill();
          break;
        case 'edge': {
          const g = ctx.createLinearGradient(cx - 12, mid - 12, cx + 12, mid + 12);
          g.addColorStop(0, '#2fc1f5');
          g.addColorStop(1, '#3ccf6c');
          ctx.fillStyle = g;
          ctx.beginPath();
          ctx.arc(cx, mid, 12, 0, Math.PI * 2);
          ctx.fill();
          break;
        }
        case 'store':
          ctx.fillStyle = '#0f6cbd';
          ctx.beginPath();
          ctx.roundRect(cx - 11, mid - 8, 22, 19, 3);
          ctx.fill();
          break;
        default:
          ctx.fillStyle = '#2b2b2b';
          ctx.beginPath();
          ctx.roundRect(cx - 12, mid - 11, 24, 22, 4);
          ctx.fill();
          ctx.fillStyle = '#e6e6e6';
          ctx.font = '600 12px "JetBrains Mono", ui-monospace, monospace';
          ctx.textBaseline = 'middle';
          ctx.fillText('>_', cx - 8, mid + 1);
      }
    });
    ctx.fillStyle = 'rgba(255,255,255,.78)';
    for (let i = 0; i < 3; i++) {
      ctx.beginPath();
      ctx.roundRect(W - 52 - i * 30, mid - 7, 14, 14, 3);
      ctx.fill();
    }

    // Windows Terminal: the tab, the buttons, the view in the shell's own colours
    const ps = /powershell/i.test(field(runs, 'Shell'));
    const back = ps ? '#012456' : '#0c0c0c';
    const wx = 120;
    const wy = 56;
    const ww = W - wx * 2;
    const wh = ty - 40 - wy;
    const HEAD = 42;
    windowAt(ctx, wx, wy, ww, wh, 8, back, HEAD, '#202020');
    ctx.fillStyle = back;
    ctx.beginPath();
    ctx.roundRect(wx + 10, wy + 8, 250, HEAD - 8, [8, 8, 0, 0]);
    ctx.fill();
    ctx.fillStyle = ps ? '#2671be' : '#3a3a3a';
    ctx.fillRect(wx + 24, wy + 17, 16, 16);
    ctx.textBaseline = 'middle';
    ctx.fillStyle = 'rgba(255,255,255,.9)';
    ctx.font = `400 16px ${sans}`;
    ctx.fillText(ps ? 'Windows PowerShell' : 'Command Prompt', wx + 50, wy + 8 + (HEAD - 8) / 2);
    ctx.fillStyle = 'rgba(255,255,255,.75)';
    ctx.font = `400 20px ${sans}`;
    ctx.fillText('+', wx + 276, wy + HEAD / 2 + 3);
    ctx.textAlign = 'center';
    ctx.font = `400 17px ${sans}`;
    ['—', '☐', '✕'].forEach((b, i) => ctx.fillText(b, wx + ww - 140 + i * 50, wy + HEAD / 2 + 1));
    ctx.textAlign = 'left';
    const PAD = 24;
    sheetInto(ctx, runs, { x: wx + PAD, y: wy + HEAD + PAD * 0.8, w: ww - PAD * 2, h: wh - HEAD - PAD * 1.6 },
      ps ? 'PS C:\\Users\\lucya> ' : 'C:\\Users\\lucya>', '#cccccc', 'bar');
  });
}

/** kira's CF-QV9: the intro's laptop at the stack's scale, its display the desktop with
 *  the sheet's info (laptopScreen). */
async function letsnote(spec, env, anisotropy) {
  const { createGltfLaptop } = await import(LAPTOP_URL);
  const laptop = await createGltfLaptop(laptopScreen(spec.lines || [], anisotropy), env);
  // the file is in metres, as the stack; the intro scales it to its centimetres
  laptop.root.scale.setScalar(1);
  return laptop;
}

/** A model of forma's beside this file, written by export_web.py (with --apart lid
 *  where a lid opens): its display painted by paint(runs, aspect, anisotropy) from the
 *  sheet, in the display's own proportions. A lid turns about x at its hinge, upright at
 *  0 as the model has it, so open d degrees is 90 - d from shut, and `tilt` more where
 *  the base it hangs from is a wedge tipped back that far (ceres). */
function model(file, paint, tilt = 0) {
  return async (spec, env, anisotropy) => {
    const { scene } = await new GLTFLoader().loadAsync(new URL(file, import.meta.url).href);
    const lid = scene.getObjectByName('lid');
    const screen = screenOf(scene);
      if (!screen) throw new Error(`${file}: no display in the model`);
    // unlit, as kira's: the picture alone, the glass round it keeps the room's shine
    const map = paint(spec.runs || [], screen.userData.aspect, anisotropy);
    screen.material = new MeshBasicMaterial({ map, toneMapped: false });
    return {
      root: scene,
      setHinge(deg) {
        if (lid && deg !== undefined) lid.rotation.set((90 - deg + tilt) * DEG, 0, 0);
      },
    };
  };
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

function shade(m, glow, room = 1) {
  m.glow = glow;
  m.mats.forEach((mat, i) => {
    mat.color.copy(m.colors[i]).multiplyScalar(glow);
    mat.envMapIntensity = (mat.userData.env ?? ENV) * glow * room * ROOM;
  });
}

/** A soft round glow, added over what is behind it: the halo round a lamp in the dark. */
let haloMap = null;
function haloTexture() {
  if (haloMap) return haloMap;
  const size = 64;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext('2d');
  const g = ctx.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  g.addColorStop(0, 'rgba(255,255,255,1)');
  g.addColorStop(0.12, 'rgba(255,255,255,.55)');
  g.addColorStop(0.4, 'rgba(255,255,255,.12)');
  g.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, size, size);
  haloMap = new CanvasTexture(canvas);
  return haloMap;
}

/** Machine m's small lamps (not its displays), one by one, and those of the materials
 *  named in `dark` too, lights that are not lit as built (lamp null there): a mesh that holds a row of
 *  them (a switch's link lights) is taken apart into the lamps it holds, its vertices
 *  gathered where they lie within HALO.gap of each other. Each with its lamp and the box
 *  it fills, in the world. */
function spots(m, dark = []) {
  const out = [];
  const v = new Vector3();
  const size = new Vector3();
  m.node.updateMatrixWorld(true);
  m.node.traverse((o) => {
    if (!o.isMesh || o.material.name === 'screen' || o.material.name.startsWith('lcd')) return;
    const lamp = m.lamps.find((l) => l.m === o.material) || null;
    if (!lamp && !dark.includes(o.material.name)) return;
    const pos = o.geometry.attributes.position;
    const boxes = [];
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld);
      let into = boxes.find((c) => c.distanceToPoint(v) <= HALO.gap);
      if (!into) boxes.push((into = new Box3()));
      into.expandByPoint(v);
    }
    // two parts of one lamp can be found apart before what joins them: merge them
    for (let i = 0; i < boxes.length; i++) {
      for (let j = boxes.length - 1; j > i; j--) {
        if (boxes[i].clone().expandByScalar(HALO.gap).intersectsBox(boxes[j])) boxes[i].union(boxes.splice(j, 1)[0]);
      }
    }
    if (boxes.length > HALO.most) return;
    for (const box of boxes) {
      box.getSize(size);
      // only lamps on the front half: a halo stands in front of its lamp along +z
      const front = box.max.z > (m.box.min.z + m.box.max.z) / 2;
      if (front && Math.max(size.x, size.y) <= HALO.biggest) out.push({ lamp, box });
    }
  });
  return out;
}

/** A halo over each of these lamps, a little in front of it, in the lamp's colour (or
 *  `color`), set each frame from the lamp, or from `level` where something else drives it. */
function halos(list, scene, color = null) {
  const map = haloTexture();
  const geo = new PlaneGeometry(1, 1);
  const size = new Vector3();
  return list.map((spot) => {
    const mat = new MeshBasicMaterial({
      map, color: (color || spot.lamp?.m.emissive || new Color(1, 1, 1)).clone().multiplyScalar(1.8), transparent: true, opacity: 0,
      blending: AdditiveBlending, depthWrite: false, toneMapped: false,
    });
    const halo = new Mesh(geo, mat);
    spot.box.getCenter(halo.position);
    halo.position.z = spot.box.max.z + 0.004;
    spot.box.getSize(size);
    halo.scale.setScalar(Math.min(HALO.size[1], Math.max(HALO.size[0], Math.max(size.x, size.y) * HALO.grow)));
    halo.renderOrder = 2;
    halo.visible = false;
    scene.add(halo);
    return { halo, lamp: spot.lamp, level: null };
  });
}

/** The switch's self test (POST) on machine m, whose lamps' spots and halos these are:
 *  a cap over each of its lamps that lights it in the test's colours while the lamps
 *  themselves are still off, and an amber halo beside each port light's own. update(t)
 *  sets them for the moment t, and leaves the lamps to themselves once it is over. */
function selfTest(m, list, glows, scene) {
  const geo = new PlaneGeometry(1, 1);
  const amber = new Color(POST.colors.amber);
  const white = new Color(POST.colors.system);
  const size = new Vector3();
  // every jack's light runs, those of the ports without a link (led_link-off) too; green
  // is the model's own (led_link), amber the palette's for 100 Mbps (led_link-100)
  const isLink = (name) => name.startsWith('led_link');
  const green = m.lamps.find((l) => l.m.name === 'led_link')?.m.emissive.clone() || new Color(0.04, 1, 0.09);
  const unlit = spots(m, ['led_link-off']).filter((s) => !s.lamp);
  const unlitGlows = halos(unlit, scene, green);
  glows.push(...unlitGlows);
  const link = [
    ...list.map((s, i) => ({ ...s, glow: glows[i] })).filter((s) => isLink(s.lamp.m.name)),
    ...unlit.map((s, i) => ({ ...s, glow: unlitGlows[i], unlit: true })),
  ];
  const others = list.map((s, i) => ({ ...s, glow: glows[i] })).filter((s) => !isLink(s.lamp.m.name));
  const xs = link.map((s) => (s.box.min.x + s.box.max.x) / 2);
  const left = Math.min(...xs);
  const right = Math.max(...xs);
  const cap = (spot) => {
    const c = new Mesh(geo, new MeshBasicMaterial({ color: 0, toneMapped: false }));
    spot.box.getCenter(c.position);
    c.position.z = spot.box.max.z + 0.0004;
    spot.box.getSize(size);
    c.scale.set(size.x * 1.15, size.y * 1.15, 1);
    c.visible = false;
    scene.add(c);
    return c;
  };
  const amberGlows = halos(link, scene, amber);
  link.forEach((s, i) => {
    s.cap = cap(s);
    s.u = right > left ? (xs[i] - left) / (right - left) : 0;
    s.amberGlow = amberGlows[i];
  });
  others.forEach((s) => { s.cap = cap(s); });
  glows.push(...amberGlows);
  const mix = new Color();
  // how lit a port light is by a run from `from` (first port) to `to` (last) at t
  const run = (t, [from, to], u) => {
    const at = from + (to - from) * u;
    return t < at ? 0 : clamp01(1 - (t - at) / POST.trail) ** 1.5;
  };
  let done = false;
  // seen: whether the stack is on stage (not a machine aside in its place)
  return (t, seen) => {
    const over = t >= m.powerAt + HALO.ramp;
    if (over && done) return;
    done = over;
    for (const s of link) {
      const a = over ? 0 : run(t, POST.amber, s.u);
      const g = over ? 0 : run(t, POST.green, s.u);
      s.cap.visible = seen && a + g > 0.01;
      s.cap.material.color.copy(amber).multiplyScalar(a).add(mix.copy(green).multiplyScalar(g));
      s.amberGlow.level = a;
      s.glow.level = over ? (s.unlit ? 0 : null) : g;
    }
    for (const s of others) {
      const on = !over && t >= POST.power ? 1 : 0;
      s.cap.visible = seen && on > 0;
      s.cap.material.color.copy(white).multiplyScalar(on);
      s.glow.level = over ? null : on;
    }
  };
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
  stage.setAttribute('aria-label', 'The machines as 3D models. First the rack: two white LACK tables '
    + 'stacked, the servers and the switch screwed in under them, the NAS with the Mac mini and a Surface on top '
    + 'that shows how each machine stands, a Raspberry Pi on the Dell and two HP towers beside it. A machine off '
    + 'the rack picked in the list beside it, a laptop, the tablet or the iMac, takes its place.');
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
    // a held moment keeps its picture, so it can be saved from the canvas. The stencil is
    // asked for though nothing uses it: with it, phones give the depth buffer 24 bits, not 16
    renderer = new WebGLRenderer({
      canvas, antialias: true, alpha: true, stencil: true, powerPreference: 'high-performance',
      preserveDrawingBuffer: Number.isFinite(HOLD),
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
  const key = new DirectionalLight(0xfff4ea, 1.45 * ROOM);
  key.position.set(1.6, 2.6, 2.4);
  // the room's violet, from the side behind and low: it edges the sides, and the lids,
  // which mirror anything at their grazing angle, only catch a sheen of it
  const rim = new DirectionalLight(new Color('#8f72ff'), 0.85);
  rim.position.set(-2.4, 0.5, -1.1);
  const fill = new DirectionalLight(new Color('#b9c6ff'), 0.38 * ROOM);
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
  if (byName.has(CONSOLE.node)) consoleScreen(byName.get(CONSOLE.node), renderer.capabilities.getMaxAnisotropy());
  // the patch cables hang in front of the switch's lights: in an opening they stay out
  // of the close shot and fade in as the camera pulls back, still in the dark. Their
  // materials are their own, so nothing else fades with them
  const cables = model.getObjectByName('cables');
  const strands = new Map();   // each material, with whether it is see-through anyway and how much
  cables?.traverse((o) => {
    if (!o.isMesh) return;
    const own = (m) => {
      const kept = [...strands].find(([, was]) => was.of === m);
      if (kept) return kept[0];
      const mine = m.clone();
      strands.set(mine, { of: m, clear: m.transparent, opacity: m.opacity });
      return mine;
    };
    o.material = Array.isArray(o.material) ? o.material.map(own) : own(o.material);
  });
  let strung = 1;
  const string = (to) => {
    if (!cables || to === strung) return;
    strung = to;
    cables.visible = to > 0;
    for (const [m, was] of strands) {
      const through = was.clear || to < 1;
      if (m.transparent !== through) { m.transparent = through; m.needsUpdate = true; }
      m.opacity = was.opacity * to;
    }
  };
  let version = 0;   // of the power states, for the screen
  const box = new Box3().setFromObject(model);
  const target = box.getCenter(new Vector3());
  // the middle the whole view looks at, set by frameWhole()
  const middle = target.clone();
  const floor = contactShadow(box);
  scene.add(floor);
  // a cinematic opening (INTROS) in place of the build: everything stands from the start,
  // and comes on in the dark as the opening has it
  const intro = !reduced && INTROS[INTRO] ? INTROS[INTRO]({ target, box, byName, machines, camera }) : null;
  const glows = [];
  let post = null;
  if (intro) {
    machines.forEach((m, i) => {
      m.start = -m.length;
      m.powerAt = intro.powerAt(m, i);
      const list = spots(m);
      const mine = halos(list, scene);
      if (m === intro.post) post = selfTest(m, list, mine, scene);
      glows.push(...mine);
    });
  }
  const wake = new DirectionalLight(new Color(WAKE.color), 0);   // the opening's alone
  wake.position.set(-1.5, 2, 5);
  scene.add(wake);
  const lights = [[key, key.intensity], [rim, rim.intensity], [fill, fill.intensity]];
  const section = frame.closest('section');
  let room = 1;   // how far the room's light is up, 0 to 1 (the rim runs ahead of it)
  const lastStep = Math.max(...machines.map((m) => m.start + m.length));
  const settled = Math.max(lastStep, ...machines.map((m) => m.powerAt + POWER.ramp),
    intro ? Math.max(intro.pull[1], intro.light[1]) : 0);

  // ---- what is in question: picked (focus), pointed at in the list (hover) or here
  // under the pointer (point)
  let focus = null;
  let hover = null;
  let point = null;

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
        // { root, setHinge, and where it has lights, setPower and setLeds }
        const laptop = await view.open(spec, env, renderer.capabilities.getMaxAnisotropy());
        laptop.setHinge(view.hinge);
        laptop.setPower?.(1);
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
  const cam = { target: middle.clone(), distance: 4, sway: 1, pitch: VIEW.wholePitch };
  const goal = { target: middle.clone(), distance: 4, sway: 1, pitch: VIEW.wholePitch };
  const aim = () => {
    if (shown) {
      goal.target.copy(shown.target);
      goal.distance = shown.distance;
      goal.sway = shown.view.sway;
      goal.pitch = shown.view.pitch;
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
      goal.pitch = VIEW.pitch;
    } else {
      goal.target.copy(middle);
      goal.distance = wholeDistance;
      goal.sway = 1;
      goal.pitch = VIEW.wholePitch;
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
    cam.pitch = goal.pitch;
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
  const shotPos = new Vector3();
  const shotTarget = new Vector3();
  function pose(t, k) {
    const lit = hover || focus;
    // the room's light: some of it (DUSK) with the pull back, after a hint of blue (WAKE), then the violet rim first,
    // the key, the fill, the reflections and the stage's own glow behind the canvas
    const dusk = DUSK * inOut(span(t, intro?.pull ?? [0, 1]));
    const up = intro && !shown ? dusk + (1 - dusk) * inOut(span(t, intro.light)) : 1;
    const edge = intro && !shown
      ? HALO.edge + (1 - HALO.edge) * Math.max(up, inOut(span(t, [intro.light[0] - 0.6, intro.light[0] + 1.2])))
      : 1;
    if (up !== room || intro) {
      lights[0][0].intensity = lights[0][1] * up;
      lights[1][0].intensity = lights[1][1] * edge;
      lights[2][0].intensity = lights[2][1] * up;
      wake.intensity = WAKE.light * inOut(span(t, WAKE.over)) * (1 - up);
      if (up !== room) {
        room = up;
        for (const m of machines) shade(m, m.glow, room);
        floor.material.opacity = room;
        renderer.setClearColor(0x000000, 1 - room);
        section?.style.setProperty('--room', room.toFixed(3));   // the glow behind it is the section's (concept.css)
      }
    }
    string(intro && !shown ? inOut(span(t, [intro.pull[0], intro.pull[0] + CABLES])) : 1);
    for (const m of machines) {
      const p = reduced ? 1 : clamp01((t - m.start) / m.length);
      if (t < m.start && !reduced) {
        look(m, 'hidden');
        continue;
      }
      const fade = clamp01(p / FADE);
      look(m, fade < 1 ? 'fading' : 'solid', fade);
      m.node.position.copy(m.home).addScaledVector(m.from, 1 - ease[m.how](p));
      const ramp = intro ? HALO.ramp : POWER.ramp;
      let power = reduced ? 1 : clamp01((t - m.powerAt) / ramp);
      // in the dark a lamp catches before it holds: a few stutters while it comes on
      if (intro && power > 0 && power < 1 && m !== intro.post) {
        power = (Math.sin(t * 91 + m.powerAt * 37) + Math.sin(t * 53 + m.powerAt * 11)) > -0.4 ? Math.max(power, 0.7) : 0.06;
      }
      const hot = intro ? 1 + (HALO.hot - 1) * (1 - room) : 1;
      for (const lamp of m.lamps) {
        lamp.m.emissiveIntensity = lamp.base * hot * power * lampLevel(lamp, m.state, m.load, t, reduced);
      }
      const glow = lit && m.name !== lit ? VIEW.dim : 1;
      if (m.glow !== glow) shade(m, Math.abs(glow - m.glow) < 0.004 ? glow : m.glow + (glow - m.glow) * k, room);
    }
    cam.target.lerp(goal.target, k);
    cam.distance += (goal.distance - cam.distance) * k;
    cam.sway += (goal.sway - cam.sway) * k;
    cam.pitch += (goal.pitch - cam.pitch) * k;
    const sway = reduced ? 0 : Math.sin((t / VIEW.swaySeconds) * Math.PI * 2) * VIEW.sway * cam.sway;
    if (shown) shown.laptop.setLeds?.(t);
    let yaw = VIEW.yaw + sway + userYaw;
    // the whole stack turns no further than it was fitted for (VIEW.turn)
    if (!shown && !focus) yaw = Math.min(VIEW.yaw + VIEW.turn, Math.max(VIEW.yaw - VIEW.turn, yaw));
    let pitch = cam.pitch;
    let distance = cam.distance;
    shotTarget.copy(cam.target);
    // the opening's close shot, eased into the whole: the distance by its ratio, so the
    // pull back starts slow and keeps its pace as it widens
    const pulled = intro && !shown ? inOut(span(t, intro.pull)) : 1;
    stage.classList.toggle('is-near', pulled < 1);
    if (pulled < 1) {
      const shot = intro.shot(t);
      shotTarget.lerpVectors(shot.target, cam.target, pulled);
      distance = shot.distance * (cam.distance / shot.distance) ** pulled;
      yaw = shot.yaw + (yaw - shot.yaw) * pulled;
      pitch = shot.pitch + (pitch - shot.pitch) * pulled;
    }
    orbit(back, yaw, pitch);
    camera.position.copy(shotTarget).addScaledVector(back, distance);
    camera.lookAt(shotTarget);
    // the halos: full in the dark, faint once the room is lit, each as bright as its lamp
    post?.(t, model.visible);
    if (glows.length) {
      const strength = HALO.dark + (HALO.lit - HALO.dark) * room;
      for (const { halo, lamp, level: own } of glows) {
        const level = own ?? (lamp?.base ? lamp.m.emissiveIntensity / lamp.base : 0);
        const o = strength * Math.min(1, level) * (model.visible ? 1 : 0);
        halo.visible = o > 0.01;
        halo.material.opacity = o;
        halo.quaternion.copy(camera.quaternion);
      }
    }
    // the near plane goes out with the camera: the depth buffer spends its steps by it, and
    // a label 0.1 mm on its lid must still come out in front from across the room
    const near = Math.min(Math.max(distance * 0.25, 0.05), 0.8);
    if (Math.abs(near - camera.near) > 1e-4) {
      camera.near = near;
      camera.updateProjectionMatrix();
    }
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

  // The whole view: as near as the stack fits across its turn (VIEW.fit, VIEW.turn),
  // looking down at VIEW.wholePitch, and set in the middle of the frame both ways. Worked out on a camera
  // of its own, the frame's height being what perspective makes of it.
  const probe = new PerspectiveCamera(VIEW.fov, 1, 0.05, 20);
  const corner = new Vector3();
  const lift = new Vector3();
  const right = new Vector3();
  const up = new Vector3();
  function placed(d) {
    probe.aspect = camera.aspect;
    probe.updateProjectionMatrix();
    orbit(lift, VIEW.yaw, VIEW.wholePitch);
    probe.position.copy(middle).addScaledVector(lift, d);
    probe.lookAt(middle);
    probe.updateMatrixWorld();
    const out = { left: Infinity, right: -Infinity, low: Infinity, high: -Infinity };
    for (let i = 0; i < 8; i++) {
      corner.set(i & 1 ? box.max.x : box.min.x, i & 4 ? box.max.y : box.min.y, i & 2 ? box.max.z : box.min.z)
        .project(probe);
      out.left = Math.min(out.left, corner.x);
      out.right = Math.max(out.right, corner.x);
      out.low = Math.min(out.low, corner.y);
      out.high = Math.max(out.high, corner.y);
    }
    return out;
  }
  function frameWhole() {
    middle.copy(target);
    const d = fitDistance(box, middle, camera.aspect, VIEW.fit, VIEW.yaw - VIEW.turn, VIEW.yaw + VIEW.turn,
      VIEW.wholePitch);
    // then the point looked at moved until the stack, as perspective draws it, sits in
    // the middle of the frame both ways
    const half = d * Math.tan((VIEW.fov / 2) * DEG);
    for (let i = 0; i < 8; i++) {
      const p = placed(d);
      probe.matrixWorld.extractBasis(right, up, lift);
      middle.addScaledVector(right, ((p.left + p.right) / 2) * half * camera.aspect);
      middle.addScaledVector(up, ((p.low + p.high) / 2) * half);
    }
    wholeDistance = d;
  }

  function resize() {
    const w = stage.clientWidth;
    const h = stage.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    // the canvas is the whole stage, the picture is framed in what its padding leaves free
    // (concept.css): camera.aspect is that part's, and the view runs on past it on all sides
    const pad = getComputedStyle(stage);
    const [left, right, top, bottom] = ['Left', 'Right', 'Top', 'Bottom'].map((side) => parseFloat(pad[`padding${side}`]) || 0);
    camera.setViewOffset(Math.max(80, w - left - right), Math.max(80, h - top - bottom), -left, -top, w, h);
    frameWhole();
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
    const surface = intro && byName.get(SCREEN.node);
    screen?.update(point || hover || focus, version, surface ? t - surface.powerAt : null);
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
    if (!shown && !focus) userYaw = Math.min(VIEW.turn + VIEW.sway, Math.max(-VIEW.turn - VIEW.sway, userYaw));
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
  string(0.5);
  await renderer.compileAsync(scene, camera);
  for (const m of machines) look(m, 'solid');
  string(1);
  await renderer.compileAsync(scene, camera);
  pose(0, 1);

  frame.append(controls);
  show(true);
  return api;
}
