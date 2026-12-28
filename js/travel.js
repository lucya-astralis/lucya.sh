// The travel section: how many of what, the index of every place, the views, and what is
// said about the one picked. The map itself (concept/travel/) loads when the section comes
// near: a globe, or flat on a Lite device and without WebGL 2.

import { picker } from './utils.js?v=858ad11972';

// the countries the map cuts up: how many parts, what one is called, where the country's name goes
const SPLIT = {
  DE: { of: 16, part: 'Bundesland', at: [10.2, 51] },
  JP: { of: 47, part: 'Prefecture', at: [138, 36.4] },
};
const VIEWS = [['world', 'World'], ['europe', 'Europe'], ['germany', 'Germany'], ['japan', 'Japan']];
const el = (tag, cls, text) => {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text != null) node.textContent = text;
  return node;
};
const flagImage = (src) => {
  const img = new Image();
  img.className = 'flag';
  img.alt = '';
  img.loading = 'lazy';
  img.decoding = 'async';
  img.src = src;
  return img;
};

/** `places` are countries (DE) and parts of the ones in SPLIT (DE-BY), by ISO 3166; `airports`
 *  stand `in` one of them, `at` their longitude and latitude, their code to the `side` ('l', 'r')
 *  where neighbours keep clear of each other */
export function initTravel({ places, airports }, { reduced = false, lite = false, here = null } = {}) {
  const $ = (id) => document.getElementById(id);
  const stage = $('atlas'), index = $('atlasIndex'), note = $('atlasNote'), views = $('atlasViews');
  if (!stage) return;
  const countries = places.filter((p) => !p.id.includes('-')).map((p) => ({ ...p, ...SPLIT[p.id] }));
  const regions = places.filter((p) => p.id.includes('-'));
  const flagOf = (id) => all.get(id)?.flag || `images/flags/${id}.svg`;
  const flag = (id) => flagImage(flagOf(id));
  const partsOf = (id) => regions.filter((r) => r.id.startsWith(`${id}-`));
  const all = new Map([...countries, ...regions, ...airports].map((p) => [p.id, p]));
  let map = null, picked = null;
  let view = 'europe';

  /* the counts */
  const count = (n, of, what) => {
    const li = el('li');
    const b = el('b', '', n);
    if (of) b.append(el('small', '', ` / ${of}`));
    li.append(b, el('span', '', what));
    return li;
  };
  $('atlasCount').append(
    count(countries.length, 0, 'Countries'),
    ...countries.filter((c) => c.of).map((c) => count(partsOf(c.id).length, c.of, c.id === 'DE' ? 'Bundesländer' : 'Prefectures')),
    count(airports.length, 0, 'Airports'),
  );

  /* the index */
  const keys = new Map();
  const group = (title, items) => {
    const set = el('div', 'hosts__set');
    set.setAttribute('role', 'group');
    set.setAttribute('aria-label', title);
    for (const p of items) {
      const b = el('button', 'host');
      b.type = 'button';
      b.setAttribute('aria-pressed', 'false');
      if (p.at && p.in) {
        b.append(p.id);
        b.title = p.name;
        b.setAttribute('aria-label', `${p.id}, ${p.name}`);
      } else b.append(flag(p.id), p.name);
      b.addEventListener('click', () => (picked === p.id ? show(view) : pick(p.id)));
      b.addEventListener('pointerenter', (e) => e.pointerType === 'mouse' && map?.hover(p.id));
      b.addEventListener('pointerleave', () => map?.hover(null));
      keys.set(p.id, b);
      set.append(b);
    }
    index.append(el('span', 'hosts__grp', title), set);
  };
  const lists = [['Countries', countries], ...countries.filter((c) => c.of).map((c) => [c.name, partsOf(c.id)]), ['Airports', airports]];
  for (const [title, items] of lists) group(title, items);

  // on a phone or a tablet one line stands in for the index (concept.css). Its keys go through what the
  // view on show is about: the countries, or the parts of the one looked at and its airports
  const round = () => {
    const at = picked && (all.get(picked).in || picked);
    const of = at?.includes('-') ? at.slice(0, 2) : (!at && { germany: 'DE', japan: 'JP' }[view]) || '';
    return of ? [...partsOf(of), ...airports.filter((a) => a.in.startsWith(of))] : [...countries, ...airports];
  };
  const line = picker({
    label: 'Place',
    empty: 'Pick a place',
    groups: lists.map(([title, items]) => [title, items.map((p) => ({ id: p.id, text: p.in ? `${p.id} · ${p.name}` : p.name }))]),
    onPick: (id) => pick(id),
    onStep: (by) => {
      const ids = round().map((p) => p.id), i = ids.indexOf(picked);
      pick(ids[i < 0 ? (by > 0 ? 0 : ids.length - 1) : (i + by + ids.length) % ids.length]);
    },
  });
  index.after(line.root);

  /* what is said about it */
  function say(id) {
    note.replaceChildren();
    const p = all.get(id);
    if (!p) return;
    const parent = p.in ? all.get(p.in) : null;
    const country = all.get((p.in || p.id).slice(0, 2));
    const name = el('b', '', p.in ? `${p.id} · ${p.name}` : p.name);
    note.append(flag(p.in || p.id), name);
    if (p.ja) {
      const ja = el('span', '', p.ja);
      ja.lang = 'ja';
      note.append(ja);
    }
    const about = [];
    if (p.in) about.push('Airport', parent === country ? country.name : `${parent.name}, ${country.name}`);
    else if (country !== p) about.push(`${country.part} in ${country.name}`);
    else if (p.of) about.push(`${partsOf(id).length} of ${p.of} ${p.id === 'DE' ? 'Bundesländer' : 'prefectures'}`);
    else about.push('Country');
    const landed = airports.filter((a) => a.in === id || a.in.startsWith(`${id}-`)).map((a) => a.id);
    if (landed.length) about.push(`Airport${landed.length > 1 ? 's' : ''}: ${landed.join(', ')}`);
    note.append(el('em', '', about.join(' · ')));
  }

  const mark = () => {
    for (const [id, b] of keys) {
      b.classList.toggle('is-active', id === picked);
      b.setAttribute('aria-pressed', String(id === picked));
    }
    for (const b of views.children) b.setAttribute('aria-pressed', String(!picked && b.dataset.view === view));
    const p = all.get(picked);
    if (p) line.show(p.id, flag(p.in || p.id), el('b', '', p.in ? p.id : p.name), ...(p.in ? [el('small', '', p.name)] : []));
    else line.show('', el('b', '', 'Pick a place'));
  };
  function pick(id) {
    picked = id;
    mark();
    say(id);
    map?.focus(id);
  }
  function show(name) {
    view = name;
    picked = null;
    mark();
    say(null);
    map?.view(name);
  }
  for (const [name, text] of VIEWS) {
    const b = el('button', '', text);
    b.type = 'button';
    b.dataset.view = name;
    b.addEventListener('click', () => show(name));
    views.append(b);
  }
  mark();
  for (const b of stage.querySelectorAll('[data-zoom]')) b.addEventListener('click', () => map?.zoom(Number(b.dataset.zoom)));

  /* the map */
  const options = {
    visited: new Set([...countries.filter((c) => !c.of), ...regions].map((p) => p.id)),
    countries, airports, flagOf, reduced,
    nameOf: (id) => all.get(id)?.name || id,
    onPick: pick,
    onHover: (id) => { for (const [key, b] of keys) b.classList.toggle('is-hover', key === id); },
  };
  const flat = () => import('../concept/travel/flat.js?v=420bda7b88').then(({ startFlat }) => startFlat(stage, options));
  // ?travel=flat shows the flat one anywhere
  const plain = lite || new URLSearchParams(location.search).get('travel') === 'flat';
  // where I am right now, from the weather (js/weather.js); until someone picks a view the
  // map opens on the one that place is in
  let spot = null, asked = false;
  const locate = (wx) => {
    spot = Array.isArray(wx?.at) && wx.at.length === 2 && wx.at.every(Number.isFinite) ? { at: wx.at, name: wx.place } : null;
    map?.here(spot);
    if (!spot || asked || picked) return;
    asked = true;
    const home = wx.tz === 'Asia/Tokyo' ? 'japan' : String(wx.tz).startsWith('Europe/') ? 'europe' : 'world';
    if (home !== view) show(home);
  };
  views.addEventListener('click', () => { asked = true; });
  window.addEventListener('lucya:weather', ({ detail }) => locate(detail));
  locate(here);
  const start = async () => {
    let gl2 = false;
    try { gl2 = !plain && !!document.createElement('canvas').getContext('webgl2'); } catch { /* none */ }
    try {
      map = await (gl2
        ? import('../concept/travel/map.js?v=e063fea47c').then(({ startMap }) => startMap(stage, options)).catch((err) => {
          console.warn('[travel] the flat map instead:', err);
          return flat();
        })
        : flat());
      map.here(spot);
      if (picked) map.focus(picked); else map.view(view);
    } catch (err) {
      console.warn('[travel] no map:', err);
      stage.hidden = true;               // the index says it all without it
    }
  };
  const near = new IntersectionObserver(([entry]) => {
    if (!entry.isIntersecting) return;
    near.disconnect();
    start();
  }, { rootMargin: '900px 0px' });
  near.observe(stage);
}
