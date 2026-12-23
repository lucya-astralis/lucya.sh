// Builds concept/travel/map.json, the land under the travel map, from Natural Earth (public
// domain, 1:10m): every country, with Germany cut into its Länder
// and Japan into its prefectures. Not needed to mark a place as visited: every region is in
// the file, js/travel-data.js says which ones count.
//
//   node tools/travel/build.mjs <dir with the two geojson files>
//
// The files, from github.com/nvkelso/natural-earth-vector, geojson/:
//   ne_10m_admin_0_countries.geojson, ne_10m_admin_1_states_provinces.geojson
//
// Also bundles earcut (ISC, from three's own copy), which the page needs to fill the shapes.
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from 'esbuild';

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const src = process.argv[2];
if (!src) throw new Error('usage: node tools/travel/build.mjs <dir with the Natural Earth geojson>');
const load = (name) => JSON.parse(readFileSync(join(src, name), 'utf8')).features;

const Q = 200;                                    // steps to a degree of longitude
const SPLIT = new Set(['DE', 'JP']);              // shown by their states
const FINE = new Set(['DE', 'JP', 'AT', 'CZ', 'HR', 'FR', 'ES']);

// longitude and z, the latitude turned south as three has it (land.js)
const project = ([lon, lat]) => [Math.round(lon * Q), Math.round(-lat * Q)];

const regions = [];
function add(f, id, country, name) {
  const g = f.geometry;
  const polys = (g.type === 'MultiPolygon' ? g.coordinates : [g.coordinates])
    .map((poly) => poly.map((ring) => {
      const pts = ring.slice(0, -1).map(project);
      return pts.filter((p, i) => { const q = pts[(i + 1) % pts.length]; return p[0] !== q[0] || p[1] !== q[1]; });
    }))
    .filter((poly) => poly[0].length > 2)
    .map((poly) => poly.filter((ring) => ring.length > 2));
  // France's land overseas is no part of having been to France
  const far = id === 'FR' ? polys.filter(([ring]) => ring[0][0] < -6 * Q || ring[0][0] > 10 * Q || ring[0][1] > -41 * Q) : [];
  if (far.length) regions.push({ id: 'FR-OM', country: 'FR-OM', name: 'Overseas France', polys: far });
  const near = polys.filter((poly) => !far.includes(poly));
  if (near.length) regions.push({ id, country, name, polys: near });
}
for (const f of load('ne_10m_admin_0_countries.geojson')) {
  const p = f.properties;
  const iso = p.ISO_A2_EH === '-99' ? p.ADM0_A3 : p.ISO_A2_EH;
  if (!SPLIT.has(iso)) add(f, iso, iso, p.NAME_EN);
}
for (const f of load('ne_10m_admin_1_states_provinces.geojson')) {
  const p = f.properties;
  if (SPLIT.has(p.iso_a2)) add(f, p.iso_3166_2, p.iso_a2, p.name_en.replace(/ Prefecture$/, '').replace('Free Hanseatic ', ''));
}

// ---- thinning that keeps shared borders shared ------------------------------
// A point where the lines part (its neighbours are not the same two everywhere) is a node.
// Rings are cut at nodes, and each piece is thinned the same way whichever side it is met from.
const key = (p) => p[0] * 1e6 + p[1];
const around = new Map();
for (const r of regions) for (const poly of r.polys) for (const ring of poly) {
  ring.forEach((p, i) => {
    const k = key(p);
    if (!around.has(k)) around.set(k, new Set());
    around.get(k).add(key(ring[(i + 1) % ring.length])).add(key(ring[(i + ring.length - 1) % ring.length]));
  });
}
const isNode = (p) => around.get(key(p)).size !== 2;

function peucker(pts, tol) {
  const keep = new Uint8Array(pts.length);
  keep[0] = keep[pts.length - 1] = 1;
  const stack = [[0, pts.length - 1]];
  while (stack.length) {
    const [a, b] = stack.pop();
    const [ax, ay] = pts[a], dx = pts[b][0] - ax, dy = pts[b][1] - ay, len = dx * dx + dy * dy;
    let far = 0, at = -1;
    for (let i = a + 1; i < b; i++) {
      const px = pts[i][0] - ax, py = pts[i][1] - ay;
      const k = len ? Math.min(1, Math.max(0, (px * dx + py * dy) / len)) : 0;
      const d = (px - k * dx) ** 2 + (py - k * dy) ** 2;
      if (d > far) { far = d; at = i; }
    }
    if (far > tol * tol) { keep[at] = 1; stack.push([a, at], [at, b]); }
  }
  return pts.filter((_, i) => keep[i]);
}
function thinArc(arc, tol) {
  const flip = key(arc[0]) > key(arc[arc.length - 1]);
  const out = peucker(flip ? arc.slice().reverse() : arc, tol);
  return flip ? out.reverse() : out;
}
function thin(ring, tolOf) {
  let start = ring.findIndex(isNode);
  if (start < 0) {                                  // an island: two fixed points, the same from any side
    start = ring.reduce((m, p, i) => (key(p) < key(ring[m]) ? i : m), 0);
    const r = [...ring.slice(start), ...ring.slice(0, start)];
    const far = r.reduce((m, p, i) => (Math.hypot(p[0] - r[0][0], p[1] - r[0][1]) > Math.hypot(r[m][0] - r[0][0], r[m][1] - r[0][1]) ? i : m), 0);
    const tol = tolOf(ring);
    return [...thinArc(r.slice(0, far + 1), tol).slice(0, -1), ...thinArc([...r.slice(far), r[0]], tol).slice(0, -1)];
  }
  const r = [...ring.slice(start), ...ring.slice(0, start), ring[start]];
  const out = [];
  for (let a = 0, i = 1; i < r.length; i++) {
    if (i < r.length - 1 && !isNode(r[i])) continue;
    const arc = r.slice(a, i + 1);
    out.push(...thinArc(arc, tolOf(arc)).slice(0, -1));
    a = i;
  }
  return out;
}
// a border's tolerance has to be the same from both sides, so it goes by who owns its points
const fine = new Set();
for (const r of regions) if (FINE.has(r.country)) for (const poly of r.polys) for (const ring of poly) for (const p of ring) fine.add(key(p));
const tolOf = (arc) => (arc.every((p) => fine.has(key(p))) ? 0.009 : arc[0][0] / Q > 45 || arc[0][0] / Q < -30 || arc[0][1] > -32 * Q ? 0.12 : 0.05) * Q;

const areaOf = (ring) => ring.reduce((s, p, i) => { const q = ring[(i + 1) % ring.length]; return s + p[0] * q[1] - q[0] * p[1]; }, 0) / 2;
const inside = (poly, x, y) => poly.reduce((odd, ring) => ring.reduce((o, a, i) => {
  const b = ring[(i + 1) % ring.length];
  return (a[1] > y) !== (b[1] > y) && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0] ? !o : o;
}, odd), false);
const edgeDist = (poly, x, y) => {
  let min = Infinity;
  for (const ring of poly) ring.forEach((a, i) => {
    const b = ring[(i + 1) % ring.length], dx = b[0] - a[0], dy = b[1] - a[1];
    const k = Math.min(1, Math.max(0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy || 1)));
    min = Math.min(min, Math.hypot(a[0] + k * dx - x, a[1] + k * dy - y));
  });
  return min;
};
// where a name sits: the point of the biggest piece that is furthest from its edges
function middle(poly) {
  const xs = poly[0].map((p) => p[0]), ys = poly[0].map((p) => p[1]);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  let best = [(x0 + x1) / 2, (y0 + y1) / 2], score = -1;
  for (let i = 1; i < 32; i++) for (let j = 1; j < 32; j++) {
    const x = x0 + (x1 - x0) * i / 32, y = y0 + (y1 - y0) * j / 32;
    if (!inside(poly, x, y)) continue;
    const d = edgeDist(poly, x, y);
    if (d > score) { score = d; best = [x, y]; }
  }
  return best.map(Math.round);
}

// a long straight line has to bend round the globe: give it joints
const JOINT = 2 * Q;
function joint(ring) {
  return ring.flatMap((a, i) => {
    const b = ring[(i + 1) % ring.length];
    const n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / JOINT);
    const back = key(a) > key(b), [s, e] = back ? [b, a] : [a, b];       // the same from both sides
    const mids = Array.from({ length: Math.max(0, n - 1) }, (_, k) => [0, 1].map((c) => Math.round(s[c] + (e[c] - s[c]) * (k + 1) / n)));
    return [a, ...(back ? mids.reverse() : mids)];
  });
}

let points = 0;
const out = regions.map((r) => {
  const small = (FINE.has(r.country) ? 0.0008 : 0.035) * Q * Q;
  const polys = r.polys
    .map((poly) => poly.map((ring) => joint(thin(ring, tolOf))).filter((ring) => ring.length > 2))
    .filter((poly) => poly.length && Math.abs(areaOf(poly[0])) > small)
    .sort((a, b) => Math.abs(areaOf(b[0])) - Math.abs(areaOf(a[0])));
  if (!polys.length) return null;
  return {
    id: r.id, country: r.country, name: r.name, at: middle(polys[0]),
    // every ring as one flat list: the first point, then steps
    polys: polys.map((poly) => poly.map((ring, h) => {
      if (areaOf(ring) > 0 === h > 0) ring.reverse();      // outlines one way round, holes the other
      points += ring.length;
      return ring.flatMap((p, i) => (i ? [p[0] - ring[i - 1][0], p[1] - ring[i - 1][1]] : p));
    })),
  };
}).filter(Boolean);

const file = join(root, 'concept', 'travel', 'map.json');
writeFileSync(file, `{"q":${Q},"regions":[\n${out.map((r) => JSON.stringify(r)).join(',\n')}\n]}\n`);
console.log(`${out.length} regions, ${points} points, ${(readFileSync(file).length / 1024).toFixed(0)} KB`);

await build({
  entryPoints: [join(root, 'node_modules/three/src/extras/lib/earcut.js')],
  bundle: true, format: 'esm', minify: true, target: 'es2020', legalComments: 'none',
  banner: { js: '/* earcut (ISC, (c) Mapbox) - https://github.com/mapbox/earcut */' },
  outfile: join(root, 'concept', 'travel', 'earcut.min.js'),
});
