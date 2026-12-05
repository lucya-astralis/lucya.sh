# lucya.sh

Static personal site, served directly without a build step or npm dependencies.

## Local preview

```sh
python3 -m http.server 8000
```

Open `http://localhost:8000`. Use an HTTP server: the main page uses native
JavaScript modules, which browsers do not load reliably from `file://` URLs.

## Code map

- `lite.js`: synchronous, pre-paint device detection and saved Lite preference.
- `js/utils.js`: text escaping and number formatting.
- `js/text-scramble.js`: shared animated text renderer.
- `js/systems-data.js`: hardware snapshots and rack inventory; whitespace in
  snapshot templates is significant for ASCII art.
- `js/systems.js`: hardware tabs, live host readings, and interactive rack.
- `js/music-data.js`: tracks, albums and artists. New tracks go here, sorted by
  release date (newest first), with title, credits, date and length from Spotify.
- `js/spotify.js`: music rotation and the library dialog.
- `js/media-data.js` / `js/shelves.js`: the games, TV shows and films tabs. A
  shelf with no items shows as "soon" until it has some.
- `js/weather.js`: "I'm in" KPI card (where I am right now: local time and
  weather there), from `/weather.json`.
- `legal.html` / `legal.js` / `styles.css`: bilingual legal page, language
  selection and its base styles.
- `concept/hero-planet.js`: the planet behind the hero, physically lit by @lucya/planet
  (`concept/vendor/planet.js`). It has no three.js of its own: it imports the intro's
  `intro/vendor/three.bundle.min.js` by the same URL, so the page loads three once; what it
  needs from it is in `concept/vendor/planet.three.json`. Don't edit the bundle: it is built in
  `projects/planet` and copied here with `npm run vendor` there, which also rebuilds the intro's
  three when the planet needs more of it (`npm run intro:vendor`), and sets the `?v=` of
  everything that imports either (and of anything else changed since the last commit) to content
  hashes, up to `index.html`. The world (frame, air, weather) is the package's; this file only
  frames it. `concept/hero-planet.webp`: the still for lite devices, rendered with the same
  camera by `lab/still.html` in `projects/planet`. `concordia.js`: standalone orrery, same renderer.
- `concept/sat-*.webp`: the two satellites over the hero's name, which rise with the planet;
  `sat-*-glint.webp` is the sun glint on their cells, swept across the wings once they arrive
  and again every 40-50 s. On scroll each keeps its own depth: the relay runs ahead of the
  page, the observer lags it a little.
  Modelled and rendered in Blender by `tools/satellites/scene.py`; `python tools/satellites/build.py`
  renders them in the background and writes the WebPs. The same scene builds in an open
  Blender too (see the script's docstring), and `tools/satellites/satellites.blend` holds it.
  They are marked as flight hardware is: the Shinsei Concordia flag (`tools/satellites/concordia-flag.png`,
  from the sc branding) and the wordmark printed on a black blanket, and a small data plate on a unit
  out on the deck, set in the site's fonts; its fields are `PLATES` in `scene.py`.
- `index.html` / `concept/`: the site. It opens with the laptop intro
  and reuses `js/systems.js`, `js/weather.js` and the same live JSON files.
- `concept/buttons.js`: the 88 × 31 walls. `concordia` is the group of the Shinsei Concordia
  sites' own buttons; their GIFs are copies of `sc/branding/buttons/<site>-88x31.gif`
  (rendered there by `export.py`), saved as `images/88x31 buttons/<site>.gif`. Re-copy them when
  a button changes, and bump the `?v=` on the `buttons.js` import.
- `intro/`: 3D laptop intro with its own committed vendor bundles, see
  `intro/README.md`. Only `index.html` loads it. `package.json` is dev tooling for it.
- `data.json`: profile, KPI, ticker, and specification content.
- `worker/`: Cloudflare Worker serving the terminal card for curl clients.
- `server/`: server-side pullers that write JSON into the web root.
- `tools/`: asset generation scripts.

Feature modules expose initialization functions. `concept/concept.js` calls
them in order and passes the shared status feed and text renderer explicitly.
Keep `lite.js` render-blocking in the head.

`/status.json` is produced by the server-side CheckMK puller and is intentionally
not committed. `/nowplaying.json` works the same way: `server/spotify-nowplaying.py`
writes it while Spotify plays, and the music card falls back to the favourites
rotation when nothing plays or the file is older than 90s. It reads the
account's playback, so any device counts (phone, desktop, speakers).

## Languages and caching

Japanese text carries `lang="ja"` (static markup and the labels the scripts
write), so screen readers and font fallback treat it as Japanese.
Cache lifetimes are set at Cloudflare, not in this repo. Recommended Cache
Rule ("Browser TTL: override"): `/fonts/*` one year, `/images/*` seven days;
CSS and JS keep the default and carry a `?v=` that is bumped when they
change (module imports included).

## Spotify now-playing puller

Runs as a container from `server/` and writes
`/srv/websites/lucya.sh/nowplaying.json` plus `nowplaying-cover.jpg` next to it
(covers are mirrored so the CSP needs no Spotify host and visitors never
contact Spotify).

1. Create an app at https://developer.spotify.com/dashboard and add
   `http://127.0.0.1:8888/callback` as a Redirect URI.
2. On the server, in `server/`: `cp .env.example .env`, fill in client id and
   secret, set `PUID`/`PGID` to a user that can write `./data` and the web
   root, then `mkdir -p data && docker compose up -d --build`.
3. Authorize once: `docker compose run --rm nowplaying auth`. Open the printed
   URL on any device, approve, and paste back the URL the browser ends up on
   (the page itself fails to load; the code is in the address bar).

The running container picks up the token within 30s.
`docker compose logs -f` shows poll errors. Local previews use the offline fallback. Photos also retain their
static fallback if the remote gallery is unavailable.

## Weather puller

`server/weather.py` runs as the `weather` service in the same compose file and
image. It polls Open-Meteo (no account or key) every 10 minutes and writes
`weather.json` into the web root, including the place's time zone. A KPI card
shows the local time there next to the weather, and falls back to "awaiting"
when the file is missing or older than 3h.

The card is labelled as where I am right now, so update the location when
travelling. It comes from `server/.env`:

- `WEATHER_PLACE` (plus `WEATHER_COUNTRY`, an ISO code, when the name is
  ambiguous) is looked up once at container start, or
- `WEATHER_LAT` / `WEATHER_LON` give exact coordinates and win over the name.
- `WEATHER_LABEL` overrides the name shown on the page.

To change it, edit `.env` and run `docker compose up -d weather` (the
container is recreated with the new environment); `docker compose logs weather`
prints the place it resolved. Only the label reaches the page, never the
coordinates, but the weather itself narrows things down, so prefer a town over
your exact address.

## Checks

Check JavaScript syntax without installing dependencies:

```sh
for file in *.js js/*.js worker/src/*.js; do
  node --check "$file" || exit 1
done
git diff --check
```

For browser checks, cover desktop (at least 1100px), tablet, and phone (below
768px), with Lite mode both on and off. Check the boot handoff, navigation,
hardware tabs/rack, music dialog, photos, and legal language toggle.

Worker preview and deployment commands are documented in `worker/wrangler.toml`.
