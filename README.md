# lucya.sh

Static personal site, served directly without a build step or npm dependencies.

## Local preview

```sh
python3 -m http.server 8000
```

Open `http://localhost:8000`. Use an HTTP server: the main page uses native
JavaScript modules, which browsers do not load reliably from `file://` URLs.

## Before a commit

```sh
npm run stamp   # sets every ?v= to its file's hash
npm run check   # versions, links, and the test of worker/ (CI runs the same)
```

Files under a `?v=` are cached for a year, so one that changes without `npm run stamp` stays old
for everyone who has been here before. Both run on Node 24 alone, without `npm install`.

## Code map

- `lite.js`: synchronous, pre-paint device detection and saved Lite preference.
- `js/utils.js`: text escaping and number formatting.
- `js/text-scramble.js`: shared animated text renderer.
- `js/haptics.js`: a light tap for every control the page answers (buttons, tabs, jumps
  within the page, a machine picked in the 3D stack): the Vibration API where there is
  one, and on iOS Safari a hidden `<input type="checkbox" switch>` clicked through its label,
  whose toggle plays the system haptic. Only from the visitor's own taps, as WebKit allows;
  `data-haptic="confirm"` gives a control two taps, `"off"` none.
- `js/systems-data.js`: hardware snapshots and rack inventory; whitespace in
  snapshot templates is significant for ASCII art. `rackData` runs top to bottom as the
  stack stands: `table` ('top', 'upper' or 'lower' LACK), `at` (lowest unit) and `u`
  place a machine, `model` names its node in `concept/rack/stack.gltf`.
- `js/systems.js`: the machines beside the 3D stack: one short index (the rack top to
  bottom, then the desks and the bags), the neofetch sheet of the one picked with its
  live host readings, and under it what a rack machine is for. A rack
  unit with no sheet yet gets a short one from `rackData`. Each sheet's type is set by
  its widest line, and a terminal too narrow for logo and info sets the logo above.
- `content.example.json` / `js/content.js`: the content that changes, see "Content" below.
- `js/about.js`: the words about me and the profile picture.
- `js/spotify.js`: music rotation and the library dialog.
- `js/shelves.js`: the games, TV shows and films tabs. A shelf with no items shows as
  "soon" until it has some.
- `js/weather.js`: "I'm in" KPI card (where I am right now: local time and
  weather there), from `/weather.json`. It stands beside the travel section's index.
- `js/travel.js`: the travel section: the index, counts and note made from the countries,
  Bundesländer, prefectures and airports I have been to. A place without a `flag` of its own
  has it as `images/flags/<ISO 3166 id>.svg`; the globe already holds every region. The flags are public domain files from Wikimedia Commons, the
  Bundesländer in their civil versions where there is one; Brandenburg's is drawn here, as Commons has it with
  the arms only.
- `concept/travel/`: its globe, loaded as the section comes near. It fills the screen with the
  section's heading lying on it; `--sky` on `.atlas` is the height kept free for those words. `map.js` is a dark matt ball
  in three.js (the intro's bundle) with the land as low slabs, free on the page's black; no blue
  and no air round it, those are the hero planet's, which is another one. Visited places stand
  up in pale metal, and one pointed at or picked wears its flag. A drag turns it
  and it runs on when let go; so do two fingers sideways on a trackpad; the plain wheel and a finger up or down stay the
  page's. It draws
  only while something moves, then with as many pixels as the machine manages in time (`quick`),
  and once more in full when it rests (`sharp`). Its look is in the constants on top and in
  "travel" in `concept.css`. `flat.js` is the same land as an SVG in Equal Earth, for Lite and
  without WebGL 2 (`?travel=flat` shows it anywhere). `map.json` is Natural Earth's 1:10m land
  (public domain), thinned by `node tools/travel/build.mjs <dir>`, which also bundles
  `earcut.min.js`; it needs running again only for finer land or to cut up another country
  (`SPLIT`).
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
- `concept/street/`: the footer's street corner, a Japanese utility pole (電柱) under the sky of
  the visitor's own hour (their clock, read in the browser; nothing is sent anywhere): day, dusk
  with the street lamp coming on, night with stars. `street.js` loads when the footer is two
  screens away and draws only while it is on screen. The pole is `mast.gltf` + `.bin`; its lines
  come as data (`mast.lines.json`) and are hung and swung in the wind in `street.js`. The sky and
  its stars (`stars.webp`, the hero's) are CSS, shared with `still.webp`, the Blender still that
  Lite, reduced motion and browsers without WebGL 2 get. It uses only what the intro's three
  bundle already exports, so the bundle needs no rebuild for it; the sky's light is a
  directional light flagged as a hemisphere light (`skyLight()`), to check when three is bumped.
  `?street-hour=18.5` shows another hour. Modelled in Blender by `tools/mast/scene.py`;
  `python tools/mast/build.py` exports the model and lines, renders the still and writes the WebP
  (`--draft` for a quick look, `--skip-render` to only convert `tools/mast/renders/still.png`).
  After an export, set the `?v=` of `mast.gltf` and `mast.lines.json` in `street.js`.
- `index.html` / `concept/`: the site. It opens with the laptop intro
  and reuses `js/systems.js`, `js/weather.js` and the same live JSON files.
- `images/88x31 buttons/`: the 88 × 31 walls' pictures. `concordia` is the group of the Shinsei Concordia
  sites' own buttons; their GIFs are copies of `sc/branding/buttons/<site>-88x31.gif`
  (rendered there by `export.py`), saved as `images/88x31 buttons/<site>.gif`. Re-copy them when
  a button changes.
- `intro/`: 3D laptop intro with its own committed vendor bundles, see
  `intro/README.md`. Only `index.html` loads it. `package.json` is dev tooling for it.
- `data.json`: profile, KPI, ticker, and specification content.
- `worker/`: Cloudflare Worker serving the terminal card for curl clients.
- `server/`: server-side pullers that write JSON into the web root.
- `tools/`: asset generation scripts, and `stamp.mjs` / `links.mjs` (above). `npm run images`
  (`webp.mjs`) makes `concept/stickers/` and the rack's WebP textures; run it, then
  `npm run stamp`, after forma's `npm run vendor`. Nothing in here is needed on the server.
- The rack's hardware and the machines off the rack are modelled in forma
  (`projects/ls/forma`, a repository of its own; it was `tools/rack/` here): one Blender
  script per machine, to the makers' own drawings. Its `npm run vendor` copies the exports
  into `concept/rack/` (`stack.gltf` + `.bin` with `stack.ports.json`, and a model per
  machine off the rack). They are committed here and served as they are, except the stack's
  textures, which `npm run images` turns into WebP.
  How to build and export a model is in forma's README.
- `concept/rack/rack3d.js`: the stack in 3D in place of the rack photo in #inventory. The section
  is one pair in the middle of the page: the stack, on a canvas that runs from edge to edge and
  frames it in what the stage's padding leaves free, and the terminal beside it ("the rack's room" in `concept.css`). It
  loads when the section comes near and opens in the dark, in its place and hardly larger (`OPENING`), with the faintest blue on it (`WAKE`), on the switch: its power
  light, then its power-on self test, a run of amber and green right behind it once across
  every jack's light (the ES-48-Lite's lights are one per jack in two colours, `led_link`
  for 1000 Mbps, `led_link-100` for 100, `led_link-off` dark, as forma's `--speed` builds
  them); then the rest of the stack's lamps and the towers' come on from the switch out,
  the Surface boots verbosely (the kernel's lines, systemd's, a probe of each machine with
  its state; `BOOT`) into the status screen, the camera pulls back to the whole while it is
  still dark, and then the room's light comes up (`INTROS`, `POST`, `HALO`; halos glow
  round the lamps in the dark). The whole view looks down a little (`VIEW.wholePitch`), with
  the stack in the middle of the frame, and turns no further than `VIEW.turn`. `?rackintro=crane` or `cascade` shows the other openings,
  `?rackintro=build` the old build from the bottom up. Then it sways; a sideways drag turns it, and one press brings the photo back. It shows
  what the index beside it says, wired in `concept/concept.js` through events on
  #rackView: a machine picked in the index is turned to and lit while the rest dim (one
  outside the rack turns it back to the whole), one clicked in the stack is picked in the
  index, a machine outside the rack with a model of its own takes the stack's place (kira:
  the intro's CF-QV9 from `intro/laptop`, lid open, a terminal with its sheet on the
  display; the others their models from forma, each display the desktop of the
  system its sheet names with the whole sheet in a terminal in its own colours: macOS
  for aoi, ceres and orcus (Terminal, or Ghostty where the sheet says so), KDE Plasma in
  Breeze Dark with Konsole for rubicon and delta, Windows 11 with Windows Terminal for
  motte and kolibri, in the accent colour the sheet gives and the shell it names; each
  loaded the first time it is picked, by the sheet's `model` in `js/systems-data.js`),
  a tag names
  the machine in question, and each machine's lamps show its power state (on, on demand
  with its power light breathing, reserve dark), live from /status.json where the probe
  reports the host. The Surface on top is the rack's status screen: the machines with
  their lights and states, the load the probe reports, the rack's time, the one in
  question marked, drawn on a canvas its display shows. `RACK_3D` in `concept/concept.js`
  or `?rack=photo` turns it off, `?rack=3d` forces it past Lite; `?rackt=4.5` holds the
  build at that second while tuning. Its timing, lamps, light, camera and screen are in
  `STEPS`, `POWER`, `LAMPS`, `VIEW`, `SCREEN` and, for the openings, `INTROS`, `POST`, `HALO` and `BOOT`. Reduced motion gets the finished stack
  without the build, and cuts where it would move.
- `tools/connectors.py`: the ports the laptop's sides take (`tools/laptop/ports.py`), built
  to the standards' sizes. The original moved to forma with the rack's models; this copy
  stays until the laptop follows, and a change to one goes to the other.

## Content

Music, shelves, buttons, places, airports, where I am and the words about me are edited in Lucent, with the
tool lucyash (`projects/ls/lucya.sh-tools`). It writes `content.json` into the web root and its
uploads into `images/lucent/`. Neither is in git, and a deployment must leave both alone.

`content.example.json` is what the repository ships: `js/content.js` takes it when there is no
`content.json`, or for a part that is missing there, and lucyash starts from it. Once lucyash has
written, a change here no longer shows on the site. The words about me also stand in `index.html`;
`npm run check` fails when the two differ.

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

The card is labelled as where I am right now. The town is set in Lucent (lucyash, "Wo ich bin"),
which writes it into `content.json` as `here`. The puller looks there every 15 seconds, and until
it has the new weather the page shows the new place and its time without (`whereabouts` in
`js/weather.js`). While nothing is set in Lucent, the place comes from `server/.env`:

- `WEATHER_PLACE` (plus `WEATHER_COUNTRY`, an ISO code, when the name is
  ambiguous) is looked up once at container start, or
- `WEATHER_LAT` / `WEATHER_LON` give exact coordinates and win over the name.
- `WEATHER_LABEL` overrides the name shown on the page.

To change it, edit `.env` and run `docker compose up -d weather` (the
container is recreated with the new environment); `docker compose logs weather`
prints the place it resolved. The page gets the label and, as `at`, the middle of the
town that label names, which the travel map marks with a blue dot; never the coordinates
the weather is asked for, but the weather itself narrows things down, so prefer a town over
your exact address.

## Checks

Check JavaScript syntax without installing dependencies:

```sh
for file in *.js js/*.js worker/src/*.js; do
  node --check "$file" || exit 1
done
git diff --check
```

`tools/dev_server.py` serves the page with test feeds; `TEST_DATE` moves its clock, and on a day
outside the trip in `data.json` the weather is Munich's. `.claude/launch.json` starts it at
2027-01-10, back home; without `TEST_DATE` it is today.

For browser checks, cover desktop (at least 1100px), tablet, and phone (below
768px), with Lite mode both on and off. Check the boot handoff, navigation,
hardware tabs/rack, music dialog, photos, and legal language toggle.

`node tools/devices.mjs [url] [device]` (after `npm ci && npx playwright install webkit`)
shoots the page in WebKit at the viewports and pixel ratios of the iPad mini (upright,
sideways, Split View) and the iPhone Duo (folded, sideways, open), lists anything wider
than the screen, and writes a contact sheet per device to `tools/devices/` (ignored).
`SHOTS=device` keeps the device's own pixels instead of one per CSS pixel.

Worker preview and deployment commands are documented in `worker/wrangler.toml`.
