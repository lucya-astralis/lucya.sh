/* The land of the travel globe, from map.json (tools/travel/build.mjs). A point is its
   longitude and its z, the latitude turned to three's south: [lon, -lat], in degrees.
   Shared by the globe (map.js) and the flat map (flat.js). */
export const place = ([lon, lat]) => [lon, -lat];

export async function loadLand() {
  const r = await fetch(new URL('map.json?v=6220e36d2a', import.meta.url));
  if (!r.ok) throw new Error(`map.json: http ${r.status}`);
  const { q, regions } = await r.json();
  for (const region of regions) {
    region.at = region.at.map((v) => v / q);
    region.polys = region.polys.map((poly) => poly.map((flat) => {
      const pts = [];
      let lon = 0, z = 0;
      for (let i = 0; i < flat.length; i += 2) {
        lon += flat[i];
        z += flat[i + 1];
        pts.push([lon / q, z / q]);
      }
      return pts;
    }));
    region.boxes = region.polys.map((poly) => boxOf(poly[0]));
  }
  return regions;
}

export function boxOf(pts) {
  const b = [Infinity, Infinity, -Infinity, -Infinity];
  for (const [x, z] of pts) {
    b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], z);
    b[2] = Math.max(b[2], x); b[3] = Math.max(b[3], z);
  }
  return b;
}

const EUROPE = new Set(['DE', 'AT', 'CZ', 'HR', 'FR', 'ES']);
/** What each view has to have in it, as the outlines of the regions' biggest pieces. The
 *  world is for the maps themselves to frame. */
export function viewPoints(view, regions) {
  const pick = {
    europe: (r) => EUROPE.has(r.country),
    germany: (r) => r.country === 'DE',
    japan: (r) => r.country === 'JP',
  }[view];
  return regions.filter(pick).flatMap((r) => r.polys[0][0]);
}
/** The same for one place: a region, a whole country or an airport (with room round it). */
export function placePoints(id, regions, airport) {
  if (airport) {
    const [x, z] = place(airport.at);
    return [[x - 3, z - 2], [x + 3, z - 2], [x - 3, z + 2], [x + 3, z + 2]];
  }
  const own = regions.filter((r) => r.id === id || r.country === id);
  const pts = own.flatMap((r) => r.polys[0][0]);
  const [x0, z0, x1, z1] = boxOf(pts), w = x1 - x0, h = z1 - z0;
  const room = Math.max(0.35 * Math.max(w, h), 0.9);    // its neighbours show where it is
  return [[x0 - room, z0 - room], [x1 + room, z0 - room], [x0 - room, z1 + room], [x1 + room, z1 + room]];
}
