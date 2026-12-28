/* The travel globe laid flat, for Lite devices and without WebGL 2: the same land as one SVG in
   Equal Earth (Šavrič, Patterson and Jenny, 2018), each visited place drawn twice, the lower
   copy its edge. Up close the middle meridian goes to the place looked at, or Japan, far out
   on the right, would lie slanted. It answers to the same calls as map.js. */
import { boxOf, loadLand, place, placePoints, viewPoints } from './land.js?v=5585834b7e';

const A1 = 1.340264, A2 = -0.081106, A3 = 0.000893, A4 = 0.003796, DEG = Math.PI / 180;
function project(lon, z) {
  const t = Math.asin(Math.sqrt(3) / 2 * Math.sin(-z * DEG)), t2 = t * t, t6 = t2 ** 3;
  return [
    lon * 2 * Math.sqrt(3) * Math.cos(t) / (3 * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2))),
    -t * (A1 + A2 * t2 + t6 * (A3 + A4 * t2)) / DEG,
  ];
}
const side = (lon) => Array.from({ length: 61 }, (_, i) => project(lon, i * 3 - 90));
const outline = () => [...side(180), ...side(-180).reverse()];

const NS = 'http://www.w3.org/2000/svg';
const make = (tag, attrs) => {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  return el;
};

export async function startFlat(stage, { visited, airports, nameOf, onPick }) {
  const regions = await loadLand();
  const isVisited = (id) => visited.has(id);
  const svg = make('svg', { class: 'atlas__flat', preserveAspectRatio: 'xMidYMid meet', 'aria-hidden': 'true' });
  const paths = new Map();
  let middle = 0;
  const flatten = ([lon, z]) => project(lon - middle, z);
  const line = (pts) => `M${pts.map((p) => p.map((v) => v.toFixed(3)).join(' ')).join('L')}Z`;
  const drawn = [];          // each path and its region, to be drawn again when the meridian moves
  const land = make('g', {}), edge = make('g', { class: 'is-edge' }), top = make('g', {});
  for (const r of regions) {
    const on = isVisited(r.id);
    const path = make('path', { class: on ? 'is-visited' : r.id === r.country ? '' : 'is-part', 'fill-rule': 'evenodd' });
    const title = make('title', {});
    title.textContent = on ? nameOf(r.id) : `${r.name} · not yet`;
    path.append(title);
    drawn.push([path, r]);
    if (on) {
      const under = make('path', { 'fill-rule': 'evenodd' });
      edge.append(under);
      drawn.push([under, r]);
      path.addEventListener('click', () => onPick(r.id));
      paths.set(r.id, [path, r.country]);
    }
    (on ? top : land).append(path);
  }
  const dots = airports.map((a) => {
    const dot = make('circle', { class: 'is-airport' });
    const title = make('title', {});
    title.textContent = `${a.id} · ${a.name}`;
    dot.append(title);
    dot.addEventListener('click', () => onPick(a.id));
    return [a.id, dot, place(a.at)];
  });
  svg.append(make('path', { d: line(outline()), class: 'is-sea' }), land, edge, top, ...dots.map(([, dot]) => dot));
  const me = make('g', { class: 'is-here', visibility: 'hidden' });
  me.append(make('circle', { r: 7 }));
  svg.append(me);
  let mine = null, unit = 1;
  const drawMe = () => {
    if (!mine) return;
    const [x, y] = flatten(mine);
    me.setAttribute('transform', `translate(${x} ${y}) scale(${unit})`);   // drawn in pixels
  };
  stage.prepend(svg);
  stage.classList.add('is-flat');

  let box = [0, 0, 1, 1];
  const show = (x, z, w, h) => {
    box = [x, z, w, h];
    svg.setAttribute('viewBox', box.join(' '));
    unit = Math.max(w / Math.max(1, stage.clientWidth), h / Math.max(1, stage.clientHeight));   // one pixel
    edge.setAttribute('transform', `translate(0 ${5 * unit})`);
    for (const [, dot] of dots) dot.setAttribute('r', 4 * unit);
    drawMe();
  };
  function turn(to) {
    if (drawn.done && Math.abs(to - middle) < 0.01) return;
    middle = to;
    drawn.done = true;
    for (const [path, r] of drawn) path.setAttribute('d', r.polys.flat().map((ring) => line(ring.map(flatten))).join(''));
    for (const [, dot, at] of dots) { const [cx, cy] = flatten(at); dot.setAttribute('cx', cx); dot.setAttribute('cy', cy); }
  }
  const frame = (pts, pad) => {
    const lons = boxOf(pts);
    turn((lons[0] + lons[2]) / 2);
    const [x0, z0, x1, z1] = boxOf(pts.map(flatten)), p = pad * Math.max(x1 - x0, z1 - z0);
    show(x0 - p, z0 - p, x1 - x0 + 2 * p, z1 - z0 + 2 * p);
  };
  const world = () => { turn(0); show(-160, -82, 320, 164); };
  const select = (id) => {
    for (const [key, [path, country]] of paths) path.classList.toggle('is-active', key === id || country === id);
    for (const [key, dot] of dots) dot.classList.toggle('is-active', key === id);
  };
  addEventListener('resize', () => show(...box), { passive: true });
  return {
    view(name) { select(null); if (name === 'world') world(); else frame(viewPoints(name, regions), 0.04); },
    focus(id) { select(id); frame(placePoints(id, regions, airports.find((a) => a.id === id)), 0); },
    hover() {},
    here(spot) {
      mine = spot && place(spot.at);
      me.setAttribute('visibility', mine ? 'visible' : 'hidden');
      drawMe();
    },
    // out past half the world it is the whole of it, so that no cut edge ever comes into view
    zoom(k) {
      const [x, y, w, h] = box;
      if (w * k > 130) world();
      else show(x + w * (1 - k) / 2, y + h * (1 - k) / 2, w * k, h * k);
    },
  };
}
