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
  live host readings, and under it where a rack machine sits and what it is for. A rack
  unit with no sheet yet gets a short one from `rackData`. Each sheet's type is set by
  its widest line, and a terminal too narrow for logo and info sets the logo above.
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
- `tools/rack/`: the rack's hardware, modelled from scratch in Blender to the makers' own
  drawings and dimensions, one script per machine. `common.py` holds what they share:
  millimetres, the axes (fronts face -Y), the origin at the bottom of the lowest U on the
  rack flange (under the middle of the footprint for what stands on top of the cabinet),
  the palette with the lamps as their own materials; the surface each colour is on in the
  renders (`FINISHES`: powder coat, moulded plastic, zinc-plated sheet, blasted aluminium,
  the LACK's foil, glass and gloss under a clear coat, with rounded edges, handling marks,
  a little dust and dirt in the seams, all procedural), which `plain()` takes off again so
  a glTF keeps the plain values; the studio, its floor and the small photo studio the
  glossy parts reflect; the finishing parts (sheet steel bent round its edges, service
  labels with the maker's mark, model, ratings and the CE, FCC and WEEE signs, screw
  heads, rail pins); `logo()`, which lays a maker's mark from `logos/` on a face as print
  (the makers' own drawings as SVG from Wikimedia Commons, public domain as drawings,
  trademarks of their owners); and the command line. So far `r720.py`, the Dell PowerEdge
  R720 with eight 3.5-inch bays (esxi-01), `macmini.py` (the Late 2012 Mac mini, lynx),
  `es48lite.py` (the EdgeSwitch 48 Lite, sw-01), `sys5018d.py` (the Supermicro SuperServer
  5018D-FN4T, chimera), `x3650m5.py` (the IBM System x3650 M5 with eight 2.5-inch bays,
  esxi-02), `c20x.py` (the Lenovo ThinkStation C20x, backup-01, built upright; the rack
  lays it on its side), `ds918.py` (the Synology DS918+, vega), `x3650m3.py` (the IBM
  System x3650 M3 with 2.5-inch bays, eight of its sixteen filled), `rx1330m1.py` (the
  Fujitsu PRIMERGY RX1330 M1 with ten 2.5-inch bays, its control panel on the right rack
  ear) and `case3u.py` (reserve-02: a plain 3U ATX case with a honeycomb mesh front, bar
  handles on its ears, a board's I/O, five slots and an ATX supply behind). Around them: `lack.py`, the white IKEA LACK side table the rack is built from (450
  mm between the legs, eight units under the top, the ears screwed to the front legs),
  `surfacepro5.py`, the Surface Pro standing on its kickstand, `rpi4.py`, a Raspberry Pi 4
  in its red and white case lying on the R720, and the two HP towers standing beside the
  rack, `z230.py` and `z440.py`, both built by `hpz.py` from the face the Z towers of
  their day share (the fins, the bays, the strip with the name on end and the front
  ports; the supply, the I/O on end, the fan and the slots behind), each with its own
  sizes and ports. Off the rack, `a2141.py` is aoi, the 16-inch MacBook Pro of 2019, open
  on the desk: the German keys with Apple's print, the Touch Bar, Touch ID, the trackpad,
  the grilles and the ports (`--finish silver` for the other colour, `--hinge` for how far
  the lid stands open; its node `lid` turns about x to open it). The other machines off
  the rack follow it, their keyboards and lids from `clamshell.py`: `a1534.py` is ceres,
  the 12-inch MacBook of 2017 in Space Grey (`--finish` for silver, gold, rose gold), its
  base a wedge; `a1502.py` is rubicon, the 13-inch MacBook Pro of 2014 with MagSafe 2 and
  the glowing apple; `elitebook2570p.py` is delta, HP's EliteBook 2570p with the optical
  drive, the pointing stick and its ports all round; `yogabook.py` is motte, Lenovo's
  Yoga Book in Carbon Black, the Halo keyboard drawn in light, the watchband hinge;
  `surfacepro7.py` is kolibri, the Surface Pro 7 in Platinum on its kickstand (the
  Pro 5's body from `surfacepro5.py` with the Pro 7's ports), the Type Cover lying before
  it (`--cover platinum` for the other one); `a1311.py` is orcus, the 21.5-inch iMac of
  2011 on its stand, the ports in a bay at the back, SD and the SuperDrive at the side.
  What their makers do not state is estimated from photos, each script's docstring says
  what. `stack.py` puts it all
  together as a test: two tables, one on the other, the towers to their right, each
  machine built by its own script and moved into place (the order is in its docstring); with `--decor`, `decor.py` dresses
  it as on the photo in #inventory (`concept/projects/rack.webp`): the patch cables in the
  switch and the Supermicro, the stickers, the keychains, the figures standing in front of
  the ThinkStation, each a die-cut shape in its colours rather than the character itself.
  Its `photo` shot looks at the upper table from where the photo was taken, to hold the
  two side by side. Each runs the same way: `blender -b --factory-startup -P
  tools/rack/r720.py -- --render hero --save` renders to `tools/rack/renders/` and writes
  `r720.blend`; `--gltf <dir>` exports .gltf + .bin, `--off` draws the machine powered
  down. `export_web.py` takes `stack.blend` to the page: `blender -b
  tools/rack/stack.blend -P tools/rack/export_web.py` writes `concept/rack/stack.gltf` +
  `.bin`, one node per machine (and one each for the cables and the trinkets with
  `--decor`), quantized to about 6.5 MB, and prints the version for `MODEL_URL`; beside
  it `stack.ports.json`, where every port a model names sits (see `connectors.py` below).
  The glTF is the same with the ports or without, so a new port list needs no new model. For
  aoi, `blender -b tools/rack/a2141.blend -P tools/rack/export_web.py -- --name a2141
  --apart lid` writes `concept/rack/a2141.gltf` + `.bin` (under 1 MB) with the lid a node
  of its own, and the version for its line in `ASIDE`; the same for each machine off the
  rack, by its own name (`--apart lid` where a lid opens; not for kolibri and orcus).
- `concept/rack/rack3d.js`: the stack in 3D in place of the rack photo in #inventory. It
  loads when the section comes near, builds the stack from the bottom up (the towers
  beside it after the upper table's machines), powers it on
  and then sways; a sideways drag turns it, and one press brings the photo back. It shows
  what the index beside it says, wired in `concept/concept.js` through events on
  #rackView: a machine picked in the index is turned to and lit while the rest dim (one
  outside the rack turns it back to the whole), one clicked in the stack is picked in the
  index, a machine outside the rack with a model of its own takes the stack's place (kira:
  the intro's CF-QV9 from `intro/laptop`, lid open, a terminal with its sheet on the
  display; the others their models from `tools/rack`, each display the desktop of the
  system its sheet names with the whole sheet in a terminal in its own colours: macOS
  for aoi, ceres and orcus (Terminal, or Ghostty where the sheet says so), KDE Plasma in
  Breeze Dark with Konsole for rubicon and delta, Windows 11 with Windows Terminal for
  motte and kolibri, in the accent colour the sheet gives and the shell it names; each
  loaded the first time it is picked, by the sheet's `model` in `js/systems-data.js`),
  the legend's filter under it dims both, a
  tag names
  the machine in question, and each machine's lamps show its power state (on, on demand
  with its power light breathing, reserve dark), live from /status.json where the probe
  reports the host. The Surface on top is the rack's status screen: the machines with
  their lights and states, the load the probe reports, the rack's time, the one in
  question marked, drawn on a canvas its display shows. `RACK_3D` in `concept/concept.js`
  or `?rack=photo` turns it off, `?rack=3d` forces it past Lite; `?rackt=4.5` holds the
  build at that second while tuning. Its timing, lamps, light, camera and screen are in
  `STEPS`, `POWER`, `LAMPS`, `VIEW` and `SCREEN`. Reduced motion gets the finished stack
  without the build, and cuts where it would move.
- `tools/connectors.py`: the ports every model takes, built once to the standards' sizes
  (USB-A and -C, HDMI and micro-HDMI, DisplayPort and Mini DisplayPort, RJ45 single or ganged with their
  lights, SFP cages, VGA and serial, audio, barrel and DIN power, C14 and C8 inlets,
  FireWire, eSATA, card and lock slots). Each socket is built facing the viewer and placed with
  `place(socket, at, facing, spin)`; its faces carry roles (metal, contacts, the
  insulator, the lights), which each model puts on its own materials, and it says which
  rectangles the panel in front of it must leave open. It also keeps where each opening is
  (`s.ports`: kind, centre, frame, size, the lamps beside it), so a model can name its ports
  with `common.ports()`, as printed on the machine; so far the EdgeSwitch, the R720, the
  Supermicro and the DS918+ do. That list is what strata and Lucent will wire cables to,
  port to port. The rack models and the laptop's
  side ports (`tools/laptop/ports.py`, kept shallow for its 3.4 mm cuts) both use it.
  A solid part behind a panel gets a pocket cut for the ports (`carve` in `common.py`),
  or it would hide their insides.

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
