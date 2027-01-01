// What the page shows of music, shelves, buttons, places and the words about me. It is edited
// in Lucent (the lucyash tool), which writes /content.json on the server; that file is not in
// git. Without it, or without one of its parts, the page takes content.example.json, which is.
const SHIPPED = 'content.example.json?v=cc894b2c5b';
const PATIENCE = 4000;   // ms for the live file before the shipped one stands in

const read = async (url, options) => {
  const r = await fetch(url, options);
  if (!r.ok) throw new Error(`${url}: http ${r.status}`);
  return r.json();
};

const fits = {
  songs: (v) => Array.isArray(v) && v.length > 0,   // the player needs one to show
  about: (v) => !!v && typeof v === 'object',
};
const PARTS = ['songs', 'albums', 'artists', 'shelves', 'buttons', 'places', 'airports', 'about'];

export async function loadContent() {
  const live = await read('content.json', { cache: 'no-cache', signal: AbortSignal.timeout(PATIENCE) }).catch(() => null);
  const good = (key) => (fits[key] || Array.isArray)(live?.[key]);
  if (PARTS.every(good)) return live;
  const shipped = await read(SHIPPED);
  return {
    ...Object.fromEntries(PARTS.map((key) => [key, good(key) ? live[key] : shipped[key]])),
    here: live?.here, updated: live?.updated,   // where I am (js/weather.js); nothing stands in for it
  };
}
