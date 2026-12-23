/* The travel globe: a thing to turn by hand. A lacquered ball with the land as slabs on it,
   held in a machined ring whose scale turns along with it. Where I have been stands up in pale
   metal, the rest lies low and dark; a place pointed at or picked rises and puts its flag on,
   and the airports are pins with their codes. The light is the page's, one lamp from the upper
   left, and it stays with the viewer while the globe turns under it.

   What counts as visited is js/travel-data.js, the land is map.json (land.js), and
   js/travel.js holds the index beside it and tells this file what to show. three.js is the
   page's one copy, the intro's bundle, imported by the same URL; this asks it for nothing it
   does not already export.

   Every shape is built once at the ball's surface with walls that reach down inside it, and is
   raised by scaling it a little about the ball's centre. Heights go with the camera's distance
   (liftAt), so a slab looks as thick over Osaka as from far off. It draws only when something
   moves and only while it is on screen. */
import {
  BufferGeometry, CanvasTexture, Color, CylinderGeometry, DirectionalLight, Float32BufferAttribute,
  Group, Matrix4, Mesh, MeshBasicMaterial, MeshStandardMaterial,
  NeutralToneMapping, PMREMGenerator, PerspectiveCamera, RoomEnvironment, SRGBColorSpace, Scene,
  Vector3, WebGLRenderer,
} from '../../intro/vendor/three.bundle.min.js?v=3500c89a37';
import earcut from './earcut.min.js?v=dcd3425844';
import { boxOf, loadLand, place, placePoints, viewPoints } from './land.js?v=eb2b04d1a6';

const DEG = Math.PI / 180;
const R = 100;                                        // the ball
const UNIT = R * DEG;                                 // a degree on it
const FOV = 28;
const LOW = 0.3, HIGH = 1, HOVER = 1.55, PICKED = 1.75;   // heights, in visited slabs
const DEEP = 9;                                       // how far the walls reach into the ball
const NEAR = 9;                                       // how close the camera comes
const NAMES = { DE: 68, JP: 95 };                     // closer than this the regions have names, not their country
const RING = [1.075, 1.2];                            // the ring's inner and outer edge, in balls
const HOME = { lon: 66, z: -50 };                     // the world's view: Europe on the left, Japan on the right
const YAW = { europe: -6, germany: -8, japan: 16 };
const COLORS = { sea: 0x0b1322, land: 0x3b3e4a, part: 0x62626e, visited: 0xcbc3b2, pin: 0xffdf9c, metal: 0xc6c1b5 };

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const smooth = (k) => k * k * (3 - 2 * k);
const ease = (k) => (k < 0.5 ? 4 * k * k * k : 1 - (-2 * k + 2) ** 3 / 2);
// 0 close over the ground, 1 when the globe is seen as a whole
const farOf = (dist) => smooth(clamp(Math.log(dist / 120) / Math.log(330 / 120), 0, 1));
const pitchOf = (dist) => (54 + 36 * farOf(dist)) * DEG;
const liftAt = (dist) => 0.0135 * dist * clamp(1.15 - dist / 330, 0.42, 1);

/* ---- shapes ---------------------------------------------------------------------------- */
// the way out, east and south at a longitude and z (land.js)
function frameAt(lon, z) {
  const l = lon * DEG, p = -z * DEG, sl = Math.sin(l), cl = Math.cos(l), sp = Math.sin(p), cp = Math.cos(p);
  return { n: [cp * sl, sp, cp * cl], e: [cl, 0, -sl], s: [sp * sl, -cp, sp * cl] };
}
const cosAt = (z) => Math.cos(z * DEG);

// flat triangles cut until none is longer than 2 degrees, or they would dive under the sea. An
// edge is halved by its own length alone, so both its sides are cut alike and no gap opens.
function bend(pts, tri) {
  const mids = new Map(), out = [], stack = [];
  const long = (a, b) => {
    const [p, q] = [pts[a], pts[b]];
    return Math.hypot((p[0] - q[0]) * cosAt((p[1] + q[1]) / 2), p[1] - q[1]);
  };
  for (let i = 0; i < tri.length; i += 3) stack.push([tri[i], tri[i + 1], tri[i + 2]]);
  while (stack.length) {
    const [a, b, c] = stack.pop();
    const [ab, bc, ca] = [long(a, b), long(b, c), long(c, a)], most = Math.max(ab, bc, ca);
    if (most <= 2) { out.push(a, b, c); continue; }
    const [p, q, r] = most === ab ? [a, b, c] : most === bc ? [b, c, a] : [c, a, b];
    const key = p < q ? `${p},${q}` : `${q},${p}`;
    if (!mids.has(key)) { mids.set(key, pts.length); pts.push([(pts[p][0] + pts[q][0]) / 2, (pts[p][1] + pts[q][1]) / 2]); }
    const m = mids.get(key);
    stack.push([p, m, r], [m, q, r]);
  }
  return out;
}
// where a ring runs along the date line or through the pole it is a cut in the data, no shore
const isCut = (a, b) => (Math.abs(a[0]) === 180 && a[0] === b[0]) || (a[1] > 89.9 && b[1] > 89.9);
// a point as it lies on its own country's flag (r.mid): east and south of the middle, in degrees
const onFlag = (r, [lon, z]) => [(lon - r.mid[0]) * cosAt(r.mid[1]), z];

// A slab: the filled top at the surface and a wall down from every ring. aTop tells the
// shader which is which, since only the top wears the flag; aFlat is its place on that flag.
function slab(regions) {
  const pos = [], nor = [], top = [], flag = [], idx = [];
  for (const r of regions) for (const poly of r.polys) {
    const pts = poly.flat(), holes = [], base = pos.length / 3;
    let n = 0;
    poly.forEach((ring, h) => { if (h) holes.push(n); n += ring.length; });
    const tri = bend(pts, earcut(pts.flat(), holes));
    for (const p of pts) {
      const { n: o } = frameAt(...p);
      pos.push(o[0] * R, o[1] * R, o[2] * R); nor.push(...o); top.push(1); flag.push(...onFlag(r, p));
    }
    for (let i = 0; i < tri.length; i += 3) {
      const [a, b, c] = [pts[tri[i]], pts[tri[i + 1]], pts[tri[i + 2]]];
      const cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
      idx.push(base + tri[i], base + tri[i + (cross < 0 ? 1 : 2)], base + tri[i + (cross < 0 ? 2 : 1)]);
    }
    for (const ring of poly) ring.forEach((a, i) => {
      const b = ring[(i + 1) % ring.length];
      if (isCut(a, b)) return;
      const dx = (b[0] - a[0]) * cosAt(a[1]), dz = b[1] - a[1], l = Math.hypot(dx, dz) || 1;
      const fa = frameAt(...a), fb = frameAt(...b), k = pos.length / 3;
      const out = [0, 1, 2].map((c) => (fa.e[c] * dz - fa.s[c] * dx) / l);
      for (const [f, h] of [[fa, R - DEEP], [fa, R], [fb, R], [fb, R - DEEP]]) {
        pos.push(f.n[0] * h, f.n[1] * h, f.n[2] * h); nor.push(...out); top.push(0); flag.push(0, 0);
      }
      idx.push(k, k + 1, k + 2, k, k + 2, k + 3);
    });
  }
  const g = shape(pos, idx, nor);
  g.setAttribute('aTop', new Float32BufferAttribute(top, 1));
  g.setAttribute('aFlat', new Float32BufferAttribute(flag, 2));
  return g;
}
function shape(pos, idx, nor, inn) {
  const g = new BufferGeometry();
  g.setAttribute('position', new Float32BufferAttribute(pos, 3));
  if (nor) g.setAttribute('normal', new Float32BufferAttribute(nor, 3));
  if (inn) g.setAttribute('aIn', new Float32BufferAttribute(inn, 3));
  g.setIndex(idx);
  return g;
}

// The rim: a ribbon just inside every ring, mitred at the corners. Its inner side is pushed
// in by the shader (aIn), so it stays about a pixel wide at any distance.
function rim(regions) {
  const pos = [], inn = [], idx = [];
  for (const { polys } of regions) for (const ring of polys.flat()) {
    const n = ring.length, base = pos.length / 3;
    const side = ring.map((a, i) => {
      const b = ring[(i + 1) % n], dx = (b[0] - a[0]) * cosAt(a[1]), dz = b[1] - a[1], l = Math.hypot(dx, dz) || 1;
      return [-dz / l, dx / l];
    });
    ring.forEach((point, i) => {
      const p = side[(i + n - 1) % n], q = side[i], f = frameAt(...point);
      const mx = p[0] + q[0], mz = p[1] + q[1], k = 2 / Math.max(0.8, mx * mx + mz * mz);
      for (const w of [0, k]) {
        pos.push(f.n[0] * R, f.n[1] * R, f.n[2] * R);
        inn.push(...[0, 1, 2].map((c) => (f.e[c] * mx + f.s[c] * mz) * w));
      }
      if (isCut(point, ring[(i + 1) % n])) return;
      const a = base + i * 2, b = base + ((i + 1) % n) * 2;
      idx.push(a, a + 1, b, b, a + 1, b + 1);
    });
  }
  return shape(pos, idx, null, inn);
}
// meridians and parallels every 15 degrees, as ribbons too
function graticule() {
  const pos = [], inn = [], idx = [];
  const strip = (pts, way) => pts.forEach((p, i) => {
    const f = frameAt(...p), a = pos.length / 3;
    for (const w of [-0.5, 0.5]) { pos.push(f.n[0] * R, f.n[1] * R, f.n[2] * R); inn.push(...f[way].map((v) => v * w)); }
    if (i) idx.push(a - 2, a - 1, a, a, a - 1, a + 1);
  });
  for (let lon = -180; lon < 180; lon += 15) strip(Array.from({ length: 76 }, (_, i) => [lon, i * 2 - 75]), 'e');
  for (let z = -75; z <= 75; z += 15) strip(Array.from({ length: 181 }, (_, i) => [i * 2 - 180, z]), 's');
  return shape(pos, idx, null, inn);
}
function ball(radius, w = 48, h = 24) {
  const pos = [], nor = [], idx = [];
  for (let j = 0; j <= h; j++) for (let i = 0; i <= w; i++) {
    const { n } = frameAt(i / w * 360, j / h * 180 - 90);
    pos.push(...n.map((v) => v * radius)); nor.push(...n);
    if (i < w && j < h) { const a = j * (w + 1) + i, b = a + w + 1; idx.push(a, b, a + 1, a + 1, b, b + 1); }
  }
  return shape(pos, idx, nor);
}
// a profile [radius, height] turned round the z axis, each face flat across, as a lathe leaves it
function turned(profile, n = 256) {
  const pos = [], nor = [], idx = [];
  for (let s = 0; s < profile.length - 1; s++) {
    const [a, b] = [profile[s], profile[s + 1]];
    const l = Math.hypot(b[0] - a[0], b[1] - a[1]), nr = -(b[1] - a[1]) / l, nz = (b[0] - a[0]) / l;
    for (let i = 0; i <= n; i++) {
      const c = Math.cos(i / n * 2 * Math.PI), d = Math.sin(i / n * 2 * Math.PI), k = pos.length / 3;
      for (const [r, z] of [a, b]) { pos.push(c * r, d * r, z); nor.push(c * nr, d * nr, nz); }
      if (i < n) idx.push(k, k + 1, k + 2, k + 2, k + 1, k + 3);
    }
  }
  return shape(pos, idx, nor);
}
// the ring's scale: a stroke every 2 degrees, longer at 10 and 30
function scale(r, z) {
  const pos = [], nor = [], idx = [];
  for (let d = 0; d < 360; d += 2) {
    const a = d * DEG, c = Math.cos(a), s = Math.sin(a), long = d % 30 === 0 ? 7 : d % 10 === 0 ? 4.6 : 2.6;
    const w = d % 30 === 0 ? 0.34 : 0.17, k = pos.length / 3;
    for (const [x, y] of [[r, -w], [r + long, -w], [r + long, w], [r, w]]) { pos.push(c * x - s * y, s * x + c * y, z); nor.push(0, 0, 1); }
    idx.push(k, k + 1, k + 2, k, k + 2, k + 3);
  }
  return shape(pos, idx, nor);
}

const within = (poly, x, z) => {
  let odd = false;
  for (const ring of poly) for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const a = ring[i], b = ring[j];
    if ((a[1] > z) !== (b[1] > z) && x < (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) + a[0]) odd = !odd;
  }
  return odd;
};
const holds = (r, x, z) => r.polys.some((poly, i) => {
  const b = r.boxes[i];
  return x >= b[0] && x <= b[2] && z >= b[1] && z <= b[3] && within(poly, x, z);
});

export async function startMap(stage, { visited, countries, airports, nameOf, flagOf, reduced, onPick, onHover }) {
  const canvas = stage.querySelector('canvas');
  const labelBox = stage.querySelector('.atlas__labels');
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'low-power' });
  let regions;
  try { regions = await loadLand(); } catch (err) { renderer.dispose(); throw err; }
  renderer.setClearColor(0x000000, 0);
  renderer.outputColorSpace = SRGBColorSpace;
  renderer.toneMapping = NeutralToneMapping;
  renderer.shadowMap.enabled = true;

  const isVisited = (id) => visited.has(id);
  const scene = new Scene();
  const camera = new PerspectiveCamera(FOV, 1, 1, 1000);
  const pmrem = new PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.03).texture;
  pmrem.dispose();
  const lamp = new DirectionalLight(0xfff0d6, 2.5);
  lamp.castShadow = true;
  lamp.shadow.mapSize.set(1536, 1536);
  scene.add(lamp, lamp.target);

  /* ---- the ball ---- */
  const sea = new Mesh(ball(R - 0.02, 128, 64), new MeshStandardMaterial({ color: COLORS.sea, roughness: 0.2, metalness: 0.25 }));
  sea.receiveShadow = true;
  sea.renderOrder = 1;                 // after the land, which hides much of it
  const world = new Group();
  scene.add(sea, world);

  const uWide = { value: 0.01 };
  const lineMaterial = (color, opacity) => {
    const m = new MeshBasicMaterial({ color, transparent: true, opacity, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4, depthWrite: false });
    m.onBeforeCompile = (sh) => {
      sh.uniforms.uWide = uWide;
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nattribute vec3 aIn;\nuniform float uWide;')
        .replace('#include <begin_vertex>', 'vec3 transformed = position + aIn * uWide;');
    };
    return m;
  };
  world.add(new Mesh(graticule(), lineMaterial(0xaab4d8, 0.12)));

  // a place's middle on its flag; the parts of a country share one, since they share its flag
  for (const c of new Set(regions.map((r) => r.country))) {
    const own = regions.filter((r) => r.country === c);
    const [x0, z0, x1, z1] = boxOf(own.flatMap((r) => r.polys[0][0]));
    for (const r of own) r.mid = [(x0 + x1) / 2, (z0 + z1) / 2];
  }
  const lows = [];
  function lay(list, color, line, opacity) {
    const g = new Group();
    const body = new Mesh(slab(list), new MeshStandardMaterial({ color, roughness: 0.72, metalness: 0.15 }));
    body.receiveShadow = body.castShadow = true;
    g.add(body, new Mesh(rim(list), lineMaterial(line, opacity)));
    world.add(g);
    lows.push(g);
  }
  const low = regions.filter((r) => !isVisited(r.id));
  lay(low.filter((r) => r.id === r.country), COLORS.land, 0x05060a, 0.6);
  lay(low.filter((r) => r.id !== r.country), COLORS.part, 0x05060a, 0.6);

  const blank = new CanvasTexture(document.createElement('canvas'));
  const rimPale = lineMaterial(0xfffaf0, 0.75);
  const slabs = new Map();
  for (const r of regions.filter((x) => isVisited(x.id))) {
    const u = { uFlag: { value: blank }, uBox: { value: new Vector3() }, uSize: { value: new Vector3(1, 1, 0) }, uMix: { value: 0 } };
    const mat = new MeshStandardMaterial({ color: COLORS.visited, roughness: 0.42, metalness: 0.35 });
    mat.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, u);
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nattribute float aTop;\nattribute vec2 aFlat;\nuniform vec3 uBox, uSize;\nvarying vec2 vFlag;\nvarying float vTop;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvTop = aTop;\nvFlag = vec2( ( aFlat.x - uBox.x ) / uSize.x, ( uBox.y - aFlat.y ) / uSize.y ) + 0.5;');
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', '#include <common>\nuniform sampler2D uFlag;\nuniform float uMix;\nvarying vec2 vFlag;\nvarying float vTop;')
        .replace('#include <map_fragment>', '#include <map_fragment>\nfloat worn = uMix * step( 0.5, vTop );\ndiffuseColor.rgb = mix( diffuseColor.rgb, texture2D( uFlag, clamp( vFlag, 0.004, 0.996 ) ).rgb, worn );')
        .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor *= 1.0 - worn;');   // enamel, where the flag is
    };
    const g = new Group();
    const body = new Mesh(slab([r]), mat);
    body.castShadow = body.receiveShadow = true;
    g.add(body, new Mesh(rim([r]), rimPale));
    world.add(g);
    // they stand up one after the other, from Munich outwards
    const wait = Math.min(1.5, Math.hypot(r.at[0] - 11.6, r.at[1] + 48.1) ** 0.6 * 0.09);
    slabs.set(r.id, { r, g, u, h: reduced ? HIGH : LOW, mix: 0, flag: null, wait });
  }

  /* ---- the ring ---- */
  // It stays square to the viewer, like the bezel of an instrument; its scale turns with the
  // globe, under a fixed mark at the top. Coming closer one goes through it.
  const ring = new Group(), dial = new Group();
  const [r0, r1] = RING.map((k) => k * R);
  const metal = new MeshStandardMaterial({ color: COLORS.metal, metalness: 1, roughness: 0.32 });
  const ringBody = new Mesh(turned([[r0, -5], [r0, 1.4], [r0 + 1.3, 2.6], [r1 - 1.6, 2.6], [r1, 1], [r1, -5]]), metal);
  dial.add(new Mesh(scale(r0 + 2.4, 2.66), new MeshStandardMaterial({ color: 0x14130f, roughness: 0.8 })));
  const mark = new Mesh(new CylinderGeometry(0.8, 0.8, 6.5, 20), new MeshBasicMaterial({ color: COLORS.pin, toneMapped: false }));
  mark.position.set(0, r1 - 4.6, 2.5);
  ring.add(ringBody, dial, mark);
  scene.add(ring);

  /* ---- flags ---- */
  const flags = new Map();
  function loadFlag(id) {
    if (!flags.has(id)) {
      flags.set(id, new Promise((ok) => {
        const img = new Image();
        img.onload = () => {
          const c = document.createElement('canvas');
          const ratio = img.width / img.height || 1.5;
          c.width = 768;
          c.height = Math.round(768 / ratio);
          c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
          const tex = new CanvasTexture(c);
          tex.colorSpace = SRGBColorSpace;
          tex.anisotropy = 4;
          ok({ tex, ratio });
        };
        img.onerror = () => ok(null);
        img.src = flagOf(id);
      }));
    }
    return flags.get(id);
  }
  // the flag covers the box of the place it stands for: a region's own, or its whole country's
  async function dress(s, id) {
    if (s.flag === id) return;
    s.flag = id;
    const flag = await loadFlag(id);
    if (!flag || s.flag !== id) return;
    const list = id === s.r.id ? [s.r] : regions.filter((r) => r.country === id);
    const [x0, z0, x1, z1] = boxOf(list.flatMap((r) => r.polys[0][0].map((p) => onFlag(r, p))));
    const w = Math.max(x1 - x0, (z1 - z0) * flag.ratio);
    s.u.uFlag.value = flag.tex;
    s.u.uBox.value.set((x0 + x1) / 2, (z0 + z1) / 2, 0);
    s.u.uSize.value.set(w, w / flag.ratio, 0);
    s.dressed = id;
    wake();
  }

  /* ---- pins and names ---- */
  const pinGeo = new CylinderGeometry(1, 0.7, 1, 10), headGeo = ball(1, 16, 8);
  const pinMat = new MeshStandardMaterial({ color: 0xe8e2d4, metalness: 0.9, roughness: 0.3 });
  const headMat = new MeshStandardMaterial({ color: 0xe8a83a, emissive: 0x7a4a08, roughness: 0.15 });
  const label = (cls, text, flag) => {
    const el = document.createElement('span');
    el.className = `atlas__label ${cls}`;
    if (flag) {
      const img = new Image();
      img.alt = '';
      img.src = flagOf(flag);
      el.append(img);
    }
    el.append(text);
    labelBox.append(el);
    return el;
  };
  const vec = (a) => new Vector3(a[0], a[1], a[2]);
  const pins = airports.map((a, i) => {
    const f = frameAt(...place(a.at)), n = vec(f.n);
    const pin = new Mesh(pinGeo, pinMat), head = new Mesh(headGeo, headMat);
    pin.quaternion.setFromRotationMatrix(new Matrix4().makeBasis(vec(f.e), n, vec(f.s)));
    pin.castShadow = head.castShadow = true;
    scene.add(pin, head);
    return { id: a.id, a, n, pin, head, tall: 0.032 + (i % 2) * 0.012, el: label('is-airport', a.id), side: a.side };
  });
  const names = [
    ...countries.map((c) => ({ id: c.id, n: vec(frameAt(...(c.at ? place(c.at) : regions.find((r) => r.id === c.id).at)).n), country: true, el: label('is-country', c.name, c.id) })),
    ...[...slabs.values()].filter((s) => s.r.id !== s.r.country)
      .map(({ r }) => ({ id: r.id, n: vec(frameAt(...r.at).n), country: false, el: label('is-region', nameOf(r.id), r.id) })),
  ];
  const tip = { el: label('is-tip', ''), region: null };

  /* ---- the camera ---- */
  // the point of the ground it looks at, how far off, and turned how; it looks straight down
  // on the whole globe and comes in at a slant (pitchOf)
  const cam = { ...HOME, dist: 400, yaw: 0 };
  // pixels to one of the page's: at rest, and in motion, where a frame has to be quick
  let sharp = 1, quick = 1.5, ratio = 0;
  let flight = null, W = 0, H = 0, worldDist = 400;
  const lean = { x: 0, tx: 0 }, spin = { lon: 0, z: 0 };
  const ground = new Vector3(), out = new Vector3(), east = new Vector3(), south = new Vector3(), v = new Vector3();
  function aim(c = cam, sway = 0) {
    const f = frameAt(c.lon, c.z), pitch = pitchOf(c.dist), yaw = c.yaw * DEG * (1 - farOf(c.dist)) + sway;
    out.set(...f.n); east.set(...f.e); south.set(...f.s);
    ground.copy(out).multiplyScalar(R);
    const flat = Math.cos(pitch) * c.dist;
    camera.position.copy(ground).addScaledVector(out, Math.sin(pitch) * c.dist)
      .addScaledVector(east, Math.sin(yaw) * flat).addScaledVector(south, Math.cos(yaw) * flat);
    camera.up.copy(south).negate();
    camera.near = c.dist * 0.2;
    camera.far = c.dist * 3 + R * 2.5;
    camera.updateProjectionMatrix();
    camera.lookAt(ground);
    camera.updateMatrixWorld();
  }
  // where the camera has to be for these points to fill the frame
  function fit(pts, yaw, pad) {
    const [x0, z0, x1, z1] = boxOf(pts);
    const c = { lon: (x0 + x1) / 2, z: (z0 + z1) / 2, dist: 90, yaw };
    const few = (pts.length > 600 ? pts.filter((_, i) => i % 4 === 0) : pts).map((p) => vec(frameAt(...p).n).multiplyScalar(R));
    const half = Math.tan(FOV * DEG / 2);
    for (let i = 0; i < 18; i++) {
      aim(c);
      let l = Infinity, r = -Infinity, b = Infinity, t = -Infinity;
      for (const p of few) {
        v.copy(p).applyMatrix4(camera.matrixWorldInverse);
        const d = Math.max(0.1 * c.dist, -v.z), px = v.x / d, py = v.y / d;
        l = Math.min(l, px); r = Math.max(r, px); b = Math.min(b, py); t = Math.max(t, py);
      }
      const mx = (l + r) / 2 * c.dist, my = (b + t) / 2 * c.dist / Math.sin(pitchOf(c.dist)), y = yaw * DEG;
      c.lon += (Math.cos(y) * mx - Math.sin(y) * my) / UNIT / cosAt(c.z);
      c.z -= (Math.sin(y) * mx + Math.cos(y) * my) / UNIT;
      c.dist = clamp(c.dist * clamp(Math.max((r - l) / 2 / (half * camera.aspect), (t - b) / 2 / half) / pad, 0.4, 2.5), NEAR, worldDist);
    }
    return c;
  }
  function fly(to, secs = 1.6) {
    spin.lon = spin.z = 0;
    to = { ...to, lon: cam.lon + ((to.lon - cam.lon + 540) % 360 + 360) % 360 - 180 };    // the short way round
    if (reduced || !W) { Object.assign(cam, to); flight = null; } else {
      // a long way is flown higher: the distance bows out over it
      const way = Math.hypot((to.lon - cam.lon) * cosAt(cam.z), to.z - cam.z) * UNIT, top = Math.max(cam.dist, to.dist);
      flight = { from: { ...cam }, to, t: 0, secs: secs + Math.min(0.9, way / 160), bow: Math.max(0, Math.log(clamp(way * 1.6, top, Math.max(top, worldDist * 0.8)) / top)) };
    }
    wake();
  }

  let shown = { view: 'europe' };     // what is on show, to fit again when the stage changes its shape
  const target = () => (shown.view === 'world' ? { ...HOME, dist: worldDist, yaw: 0 }
    : shown.view ? fit(viewPoints(shown.view, regions), YAW[shown.view], 0.8)
      : fit(placePoints(shown.id, regions, airports.find((a) => a.id === shown.id)), shown.yaw, 0.92));

  function resize() {
    const w = stage.clientWidth, h = stage.clientHeight;
    if (!w || !h || (w === W && h === H)) return;
    W = w; H = h;
    sharp = Math.min(devicePixelRatio || 1, 2, Math.sqrt(4e6 / (w * h)));
    quick = Math.min(quick, sharp);
    ratio = 0;
    camera.aspect = w / h;
    // the ring just fits
    worldDist = RING[1] * R / (Math.tan(FOV * DEG / 2) * Math.min(0.95, camera.aspect * 0.96)) - R;
    if (!risen) Object.assign(cam, HOME, { dist: worldDist, yaw: 0 });     // the whole globe, until it is in view
    else if (shown) { flight = null; Object.assign(cam, target()); } else cam.dist = Math.min(cam.dist, worldDist);
    for (const l of [...pins, ...names]) l.size = null;
    wake();
  }

  /* ---- drawing ---- */
  let picked = null, pointed = null, hinted = null;
  const lit = (s, id) => id && (s.r.id === id || s.r.country === id);
  function move(dt) {
    let busy = false;
    if (flight) {
      flight.t = Math.min(1, flight.t + dt / flight.secs);
      const k = ease(flight.t), { from, to, bow } = flight;
      cam.dist = Math.exp(Math.log(from.dist) * (1 - k) + Math.log(to.dist) * k + bow * Math.sin(Math.PI * k));
      for (const key of ['lon', 'z', 'yaw']) cam[key] = from[key] + (to[key] - from[key]) * k;
      if (flight.t >= 1) flight = null; else busy = true;
    }
    // let go in a turn it runs on, as a weight on a good bearing
    if (!down.size && Math.hypot(spin.lon, spin.z) > 0.4 * cam.dist / 400) {
      turn(spin.lon * dt, spin.z * dt);
      spin.lon *= Math.exp(-dt * 2.4);
      spin.z *= Math.exp(-dt * 2.4);
      busy = true;
    }
    if (Math.abs(lean.tx - lean.x) > 0.0004) { lean.x += (lean.tx - lean.x) * Math.min(1, dt * 5); busy = true; }
    for (const s of slabs.values()) {
      if (risen && s.wait > 0) { s.wait -= dt; busy = true; }
      const on = lit(s, picked), over = lit(s, pointed);
      const want = !risen || s.wait > 0 ? s.h : on ? PICKED : over ? HOVER : HIGH;
      const flag = over ? pointed : on ? picked : null;
      if (flag) dress(s, flag);
      const mix = flag && s.dressed === flag ? 1 : 0;
      const k = reduced ? 1 : 1 - Math.exp(-dt * 7);
      if (Math.abs(want - s.h) > 0.002 || Math.abs(mix - s.mix) > 0.004) {
        s.h += (want - s.h) * k;
        s.mix += (mix - s.mix) * k;
        busy = true;
      } else { s.h = want; s.mix = mix; }
      s.u.uMix.value = s.mix;
    }
    return busy;
  }

  function put(l, x, y, on) {
    if (on) l.el.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`;
    l.el.classList.toggle('is-on', on);
  }
  // a point over the ground on the stage, and whether it is on this side of the globe
  function project(n, up) {
    v.copy(camera.position).addScaledVector(n, -(R + up));
    const seen = v.dot(n) > R * 0.02;
    v.copy(n).multiplyScalar(R + up).project(camera);
    return [(v.x + 1) / 2 * W, (1 - v.y) / 2 * H, seen];
  }
  function annotate(lift) {
    // the ones that matter most go first, and a name that would lie on another, or half out
    // of the window or under the keys at its top, stays away
    const taken = [[0, 0, W, 58]];
    const free = (b) => b[0] > 8 && b[2] < W - 8 && b[3] < H - 8 && !taken.some((t) => b[0] < t[2] && b[2] > t[0] && b[1] < t[3] && b[3] > t[1]);
    const set = (l, [x, y, seen], dx, dy, show, force) => {
      l.size ??= [l.el.offsetWidth, l.el.offsetHeight];
      const [w, h] = l.size, left = x + dx * w, top = y + dy * h;
      const box = [left - 2, top - 1, left + w + 2, top + h + 1];
      const ok = seen && show && (force || free(box));
      if (ok) taken.push(box);
      put(l, left, top, ok);
      return ok;
    };
    const heightAt = (id) => (slabs.get(id)?.h ?? HIGH) * lift;
    if (hinted) {
      if (tip.region !== hinted) { tip.region = hinted; tip.el.textContent = `${hinted.name} · not yet`; tip.size = null; }
      set(tip, project(vec(frameAt(...hinted.at).n), LOW * lift), -0.5, -0.5, true, true);
    } else put(tip, 0, 0, false);
    // the picked one goes without: its flag is to be seen, and the note says its name
    for (const l of names) {
      if (l.id === picked) put(l, 0, 0, false);
      else if (l.id === pointed) set(l, project(l.n, heightAt(l.id)), -0.5, -0.5, true, true);
    }
    for (const p of [...pins].sort((a, b) => (b.id === picked) - (a.id === picked))) {
      p.at = project(p.n, p.up);
      p.el.classList.toggle('is-active', p.id === picked);
      const left = p.side === 'l';
      set(p, [p.at[0] + (left ? -9 : 9), p.at[1], p.at[2]], left ? -1 : 0, -0.5, cam.dist < 210 || p.id === picked, p.id === picked);
    }
    for (const l of names) {
      if (l.id === pointed || l.id === picked) continue;
      const show = l.country ? cam.dist > (NAMES[l.id] || 28) : cam.dist < NAMES[l.id.slice(0, 2)];
      // on its place, or if something is there already, just below or above it
      const at = project(l.n, heightAt(l.id));
      for (const dy of [-0.5, 0.4, -1.4]) if (set(l, at, -0.5, dy, show, false) || !show) break;
    }
  }

  function draw() {
    const lift = liftAt(cam.dist), far = farOf(cam.dist);
    aim(cam, lean.x);
    scene.environmentIntensity = 0.16 + 0.26 * far;     // up close the room's lights would lie on the sea as glare
    uWide.value = 2 * cam.dist * Math.tan(FOV * DEG / 2) / H * 1.2;
    for (const g of lows) g.scale.setScalar(1 + LOW * lift / R);
    for (const s of slabs.values()) s.g.scale.setScalar(1 + s.h * lift / R);

    // the lamp and the room stay with the viewer. Close over the ground the lamp comes from in
    // front, so that the walls one looks at are lit; on the whole globe from above.
    const reach = Math.min(R * 1.25, cam.dist * Math.max(0.5, 0.36 * camera.aspect));
    lamp.target.position.copy(ground);
    lamp.position.copy(ground).addScaledVector(out, cam.dist * 1.15).addScaledVector(east, cam.dist * -0.62)
      .addScaledVector(south, cam.dist * (0.4 - 1.05 * far));
    lamp.target.updateMatrixWorld();
    const sc = lamp.shadow.camera;
    sc.left = sc.bottom = -reach;
    sc.right = sc.top = reach;
    sc.near = cam.dist * 0.1;
    sc.far = cam.dist * 3 + R;
    sc.updateProjectionMatrix();
    lamp.shadow.normalBias = cam.dist * 0.0006;
    scene.environmentRotation.setFromQuaternion(camera.quaternion);

    ring.visible = far > 0.02;
    if (ring.visible) {
      ring.quaternion.copy(camera.quaternion);
      ring.scale.setScalar(1 + (1 - far) * 2.2);
      dial.rotation.z = cam.lon * DEG;
    }
    for (const p of pins) {
      const base = (slabs.get(p.a.in)?.h ?? LOW) * lift, hot = p.id === picked ? 1.5 : 1;
      const tall = cam.dist * p.tall * hot * (1 - 0.35 * far), wide = cam.dist * 0.0011;
      p.up = base + tall;
      p.pin.scale.set(wide, tall, wide);
      p.pin.position.copy(p.n).multiplyScalar(R + base + tall / 2);
      p.head.scale.setScalar(cam.dist * 0.0036 * hot * (1 - 0.3 * far));
      p.head.position.copy(p.n).multiplyScalar(R + p.up);
    }
    renderer.render(scene, camera);
    annotate(lift);
  }

  let raf = 0, last = 0, onScreen = false, risen = reduced, dead = false;
  function loop(ms) {
    raf = 0;
    const gap = ms - last, dt = clamp(gap / 1000, 0.001, 0.12);
    last = ms;
    const busy = move(dt) || down.size > 0;
    // too slow for a smooth turn: fewer pixels, as many as this machine can do in time
    if (busy && gap < 400) {
      pace += (gap - pace) * 0.2;
      if (pace > 26 && ms - tuned > 180) { quick = Math.max(0.7, quick * 0.8); tuned = ms; pace = 17; }
    }
    clearTimeout(settle);
    detail(busy ? quick : ratio || quick);
    draw();
    if (busy) wake();
    else if (ratio < sharp) settle = setTimeout(() => { if (!raf && onScreen && !dead) { detail(sharp); draw(); } }, 140);
  }
  let pace = 17, tuned = 0, settle = 0;
  function detail(to) {
    if (to === ratio) return;
    ratio = to;
    renderer.setPixelRatio(to);
    renderer.setSize(W, H, false);
  }
  function wake() {
    if (raf || !onScreen || !W || dead || document.hidden) return;
    raf = requestAnimationFrame(loop);
  }

  /* ---- the hand ---- */
  // the longitude and z under a point of the stage, on the ball grown by `up`; null beside it
  const ray = new Vector3();
  function under(px, py, up) {
    ray.set(px / W * 2 - 1, 1 - py / H * 2, 0.5).unproject(camera).sub(camera.position).normalize();
    const b = ray.dot(camera.position), c = camera.position.lengthSq() - (R + up) ** 2, d = b * b - c;
    if (d < 0) return null;
    v.copy(camera.position).addScaledVector(ray, -b - Math.sqrt(d)).normalize();
    return [Math.atan2(v.x, v.z) / DEG, -Math.asin(clamp(v.y, -1, 1)) / DEG];
  }
  function hit(px, py) {
    if (cam.dist < 210) {
      const near = pins.find((p) => p.at?.[2] && Math.hypot(p.at[0] - px, p.at[1] - py) < 13);
      if (near) return { id: near.id };
    }
    const lift = liftAt(cam.dist);
    for (const s of slabs.values()) {
      const p = under(px, py, s.h * lift);
      if (p && holds(s.r, ...p)) return { id: s.r.id };
    }
    const p = under(px, py, LOW * lift);
    const r = p && low.find((x) => holds(x, ...p));
    return r ? { hint: r } : null;
  }
  const spot = (e) => { const b = canvas.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
  function point(id, hint = null) {
    if (id === pointed && hint === hinted) return;
    pointed = id;
    hinted = hint;
    canvas.style.cursor = id ? 'pointer' : '';
    onHover(id);
    wake();
  }
  function steer() { shown = null; flight = null; }
  function zoomBy(k) { cam.dist = clamp(cam.dist * k, NEAR, worldDist); wake(); }
  function turn(dLon, dZ) {
    cam.lon = ((cam.lon + dLon + 540) % 360 + 360) % 360 - 180;
    cam.z = clamp(cam.z + dZ, -80, 80);
  }

  // A finger up or down is the page's scroll, and the browser's own (touch-action in
  // concept.css). But a swipe that starts a little sideways it hands over whole, and then the
  // page would stick: so of one finger only the way across turns the globe, and the way up or
  // down scrolls the page from here, running on when let go. Two fingers turn and zoom.
  const roll = { v: 0, rest: 0, raf: 0, ours: false, from: null };        // v in pixels a second
  function scrollPage(dy) {
    roll.rest += dy;
    const whole = Math.trunc(roll.rest);
    roll.rest -= whole;
    if (whole) window.scrollBy({ top: whole, behavior: 'instant' });
  }
  function halt() { cancelAnimationFrame(roll.raf); roll.v = roll.rest = roll.raf = 0; }
  function coast() {
    let before = performance.now();
    const step = (now) => {
      const dt = clamp((now - before) / 1000, 0, 0.05), y = window.scrollY;
      before = now;
      scrollPage(roll.v * dt);
      roll.v *= Math.exp(-dt * 2.1);
      const stuck = Math.abs(roll.v * dt) > 2 && dt && window.scrollY === y;      // the page's end
      if (Math.abs(roll.v) < 16 || stuck) halt(); else roll.raf = requestAnimationFrame(step);
    };
    roll.raf = requestAnimationFrame(step);
  }
  for (const type of ['pointerdown', 'wheel', 'keydown']) window.addEventListener(type, halt, { capture: true, passive: true });
  const down = new Map();
  let dragged = false, lastMove = 0;
  canvas.addEventListener('pointerdown', (e) => {
    if (e.button) return;
    if (!down.size) { dragged = roll.ours = false; roll.from = [e.clientX, e.clientY]; }
    spin.lon = spin.z = 0;                 // a hand on it stops it
    down.set(e.pointerId, [...spot(e), e.clientY]);
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove', (e) => {
    const at = spot(e), was = down.get(e.pointerId);
    if (!was) {
      if (e.pointerType === 'mouse') {
        lean.tx = (at[0] / W - 0.5) * (reduced ? 0 : 0.1);
        const h = flight ? null : hit(...at);
        point(h?.id || null, h?.hint);
        wake();
      }
      return;
    }
    if (!dragged && down.size < 2 && Math.hypot(at[0] - was[0], at[1] - was[1]) < 6) return;
    if (!dragged) { dragged = true; steer(); point(null); }
    canvas.style.cursor = 'grabbing';
    const spread = (pts) => (pts.length > 1 ? Math.hypot(pts[0][0] - pts[1][0], pts[0][1] - pts[1][1]) : 0);
    const before = spread([...down.values()]);
    down.set(e.pointerId, [...at, e.clientY]);
    const after = spread([...down.values()]);
    // the ground under the middle of the stage keeps up with the hand
    const per = 2 * cam.dist * Math.tan(FOV * DEG / 2) / H / UNIT / down.size;
    const scrolls = e.pointerType === 'touch' && down.size < 2, up = was[2] - e.clientY;
    const dx = (at[0] - was[0]) * per, dy = scrolls ? 0 : (at[1] - was[1]) * per / Math.sin(pitchOf(cam.dist));
    const y = cam.yaw * DEG * (1 - farOf(cam.dist));
    const dLon = -(Math.cos(y) * dx + Math.sin(y) * dy) / Math.max(0.35, cosAt(cam.z)), dZ = Math.sin(y) * dx - Math.cos(y) * dy;
    turn(dLon, dZ);
    const now = performance.now(), dt = clamp((now - lastMove) / 1000, 0.004, 0.1);
    lastMove = now;
    // the browser takes a scroll of its own within the first pixels; past them this one is ours
    if (scrolls && !roll.ours) roll.ours = Math.hypot(e.clientX - roll.from[0], e.clientY - roll.from[1]) > 24;
    else if (scrolls) {
      scrollPage(up);
      roll.v += (clamp(up / dt, -4000, 4000) - roll.v) * 0.35;
    } else roll.v = 0;
    if (down.size < 2 && !reduced) {
      spin.lon += (clamp(dLon / dt, -110, 110) - spin.lon) * 0.35;
      spin.z += (clamp(dZ / dt, -40, 40) - spin.z) * 0.35;
    }
    if (before > 8 && after > 8) zoomBy(before / after);
    wake();
  });
  const release = (e) => {
    if (!down.delete(e.pointerId)) return;
    canvas.style.cursor = '';
    if (performance.now() - lastMove > 80) spin.lon = spin.z = roll.v = 0;      // held still before it was let go
    if (e.type === 'pointerup' && dragged && !down.size && Math.abs(roll.v) > 60) coast(); else halt();
    wake();
    if (e.type === 'pointercancel' || dragged || down.size) return;
    const h = hit(...spot(e));
    if (h?.id) { point(null); onPick(h.id); } else point(null, h?.hint);
  };
  canvas.addEventListener('pointerup', release);
  canvas.addEventListener('pointercancel', release);
  canvas.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse' && !down.size) { lean.tx = 0; point(null); wake(); } });
  // The plain wheel is the page's; with ctrl (a trackpad's pinch sends it) it zooms. Two
  // fingers sideways turn the globe, where the browser would go back a page.
  canvas.addEventListener('wheel', (e) => {
    if (!e.ctrlKey && !e.metaKey) {
      if (Math.abs(e.deltaX) <= Math.abs(e.deltaY)) return;
      e.preventDefault();
      steer();
      spin.lon = spin.z = 0;
      turn(e.deltaX * 2 * cam.dist * Math.tan(FOV * DEG / 2) / H / UNIT / Math.max(0.35, cosAt(cam.z)), 0);
      wake();
      return;
    }
    e.preventDefault();
    steer();
    zoomBy(Math.exp(clamp(e.deltaY, -60, 60) * 0.009));
  }, { passive: false });

  /* ---- on and off ---- */
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); dead = true; });
  canvas.addEventListener('webglcontextrestored', () => { dead = false; wake(); });
  document.addEventListener('visibilitychange', wake);
  new ResizeObserver(resize).observe(stage);
  new IntersectionObserver(([e]) => { onScreen = e.isIntersecting; wake(); }).observe(stage);
  // once it is well in view it comes in on the view chosen and the visited places stand up
  const rise = new IntersectionObserver(([e]) => {
    if (!e.isIntersecting) return;
    rise.disconnect();
    risen = true;
    if (!reduced && shown) fly(target(), 2.2);
    wake();
  }, { threshold: 0.35 });
  resize();
  rise.observe(stage);
  document.fonts?.ready.then(() => { for (const l of [...pins, ...names]) l.size = null; wake(); });
  stage.classList.add('is-live');

  return {
    view(name) { picked = null; shown = { view: name }; if (W && risen) fly(target()); },
    focus(id) {
      picked = id;
      const r = regions.find((x) => x.id === (airports.find((a) => a.id === id)?.in || id));
      shown = { id, yaw: YAW[(r?.country || id) === 'JP' ? 'japan' : 'europe'] };
      if (W) fly(target());
    },
    hover(id) { pointed = id; hinted = null; wake(); },
    zoom(k) {
      shown = null;
      const to = { ...(flight?.to || cam) };
      to.dist = clamp(to.dist * k, NEAR, worldDist);
      fly(to, 0.45);
    },
  };
}
