/* The footer's street corner: a Japanese utility pole (電柱) in 3D, under the sky of the
   visitor's own hour. The pole and what is fixed to it are a glTF built in Blender by
   tools/mast/scene.py; the lines strung from it come as data (mast.lines.json) and are hung
   here, so they can move in the wind. The light follows the visitor's clock: day, dusk with the
   lamp coming on, night with stars. Nothing is fetched from anyone and nothing is measured: the
   hour is read from the visitor's own clock and goes nowhere.

   three.js is the page's one copy, the intro's bundle, imported by the same URL as intro.js,
   rack3d.js and the planet. This file asks it for nothing it does not already export, so the
   bundle stays as it is: the lines are tubes built here, the glow is a plane turned to the
   camera, the stars are the sky's CSS (stars.webp, the hero's), and the sky's light is a
   directional light dressed as a hemisphere light (skyLight()). The scene loads when the
   footer comes near, draws only while it is on screen and the tab is visible, and gives way
   to the Blender still (still.webp) in Lite, under reduced motion, without WebGL 2 or after a
   lost context. ?street-hour=18.5 shows another hour. */
import {
  AdditiveBlending, AgXToneMapping, BufferGeometry, CanvasTexture, Color, DirectionalLight,
  Float32BufferAttribute, GLTFLoader, Mesh, MeshBasicMaterial, MeshStandardMaterial,
  PerspectiveCamera, PlaneGeometry, SRGBColorSpace, Scene, SpotLight, Vector3, WebGLRenderer,
} from '../../intro/vendor/three.bundle.min.js?v=3500c89a37';

const asset = (path) => new URL(path, import.meta.url).href;
const DEG = Math.PI / 180;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

/* ---- the visitor's hour -------------------------------------------------------------------
   A sun for a mid-latitude town on the visitor's own clock: up at noon-ish, the day longer in
   summer, its height a smooth curve through sunrise and sunset. Not an ephemeris; a mood. */
function sunAt(d) {
  const doy = (Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) - Date.UTC(d.getFullYear(), 0, 0)) / 864e5;
  const season = Math.cos(2 * Math.PI * (doy - 172) / 365);       // 1 midsummer, -1 midwinter
  const dayLen = 12 + 3 * season;                                  // hours
  const noon = 12.6;
  const h = d.getHours() + d.getMinutes() / 60 + d.getSeconds() / 3600;
  const c0 = Math.cos(Math.PI * dayLen / 24);
  const emax = 50 + 20 * season;                                   // degrees at noon
  const elev = emax * (Math.cos(2 * Math.PI * (h - noon) / 24) - c0) / (1 - c0);
  const az = (h - noon) / 12 * Math.PI;                            // morning east (−), evening west (+)
  return { elev: Math.max(-60, elev), az };
}

/* the light by the sun's height: sky top and horizon, the ambient, the sun, the lamp, the stars */
const KEYS = [
  { e: -18, top: '#05040d', low: '#1d1638', sky: '#3a3470', amb: 0.7, sun: '#8ea2d6', sunI: 0.25, lamp: 1, stars: 1 },
  { e: -7, top: '#08071c', low: '#35285e', sky: '#4a4282', amb: 0.8, sun: '#8a90d0', sunI: 0.2, lamp: 1, stars: 0.55 },
  { e: -1, top: '#141236', low: '#7a4f78', sky: '#55447e', amb: 0.6, sun: '#ff9466', sunI: 0.5, lamp: 0.9, stars: 0.05 },
  { e: 5, top: '#201e48', low: '#b8785c', sky: '#6c5f90', amb: 0.8, sun: '#ffb27a', sunI: 1.6, lamp: 0.2, stars: 0 },
  { e: 20, top: '#1f2a4c', low: '#6a7c9c', sky: '#7f8db0', amb: 1.0, sun: '#ffe9cc', sunI: 2.4, lamp: 0, stars: 0 },
  { e: 60, top: '#1d2c52', low: '#5f7396', sky: '#8796b8', amb: 1.1, sun: '#fff4e4', sunI: 2.8, lamp: 0, stars: 0 },
];
const mix = (a, b, k) => new Color(a).lerp(new Color(b), k);
function lightAt(elev) {
  let i = 0;
  while (i < KEYS.length - 2 && elev > KEYS[i + 1].e) i++;
  const a = KEYS[i], b = KEYS[i + 1];
  let k = clamp((elev - a.e) / (b.e - a.e), 0, 1);
  k = k * k * (3 - 2 * k);
  const num = (n) => a[n] + (b[n] - a[n]) * k;
  return {
    top: mix(a.top, b.top, k), low: mix(a.low, b.low, k), sky: mix(a.sky, b.sky, k), sun: mix(a.sun, b.sun, k),
    amb: num('amb'), sunI: num('sunI'), lamp: num('lamp'), stars: num('stars'),
  };
}

const FAKE = Number.parseFloat(new URLSearchParams(location.search).get('street-hour'));
function now() {
  const d = new Date();
  if (FAKE >= 0 && FAKE < 24) d.setHours(Math.floor(FAKE), Math.round(FAKE % 1 * 60), 0, 0);
  return d;
}

/* The sky's light from above and the ground's from below, as three's HemisphereLight gives it.
   The shared bundle has no HemisphereLight, and the renderer tells lights apart by their is*
   flags alone (it reads color, groundColor, intensity and the position), so a directional
   light that says it is a hemisphere light is lit as one. Check it when three is bumped. */
function skyLight() {
  const l = new DirectionalLight(0xffffff, 1);
  l.isDirectionalLight = false;
  l.isHemisphereLight = true;
  l.type = 'HemisphereLight';
  l.groundColor = new Color(0x16141c);
  l.position.set(0, 1, 0);
  return l;
}

/* The lines as tubes: each sampled along its sag, a ring of vertices at every step, all of
   them in one geometry. Each vertex also carries how far along its line it is (aU), its line's
   swing and phase (aSway) and its tube's real radius (aR), for the vertex shader. */
const RADIAL = 5, STEPS = 48;
const PHASE = { hv: 0.0, lv: 0.9, msg: 2.1, tel: 2.15, drop: 3.4 };
const SWING = { hv: 0.32, lv: 0.38, msg: 0.18, tel: 0.2, drop: 0.5 };
function tubes(lines, v3) {
  const pos = [], nor = [], u = [], sway = [], rad = [], idx = [];
  const up = new Vector3(0, 1, 0), t = new Vector3(), s = new Vector3(), w = new Vector3(), n = new Vector3();
  lines.forEach((l, i) => {
    const a = v3(l.a), b = v3(l.b);
    const at = (k) => { const f = k / STEPS; const p = a.clone().lerp(b, f); p.y -= l.sag * 4 * f * (1 - f); return p; };
    const phase = PHASE[l.kind] + i * 0.07, amp = SWING[l.kind];
    const first = pos.length / 3;
    for (let k = 0; k <= STEPS; k++) {
      const p = at(k);
      t.subVectors(at(Math.min(STEPS, k + 1)), at(Math.max(0, k - 1))).normalize();
      s.crossVectors(t, up);
      if (s.lengthSq() < 1e-6) s.set(1, 0, 0);                  // a line straight down
      s.normalize();
      w.crossVectors(s, t).normalize();
      for (let j = 0; j < RADIAL; j++) {
        const th = j / RADIAL * Math.PI * 2;
        n.copy(s).multiplyScalar(Math.cos(th)).addScaledVector(w, Math.sin(th));
        pos.push(p.x + n.x * l.r, p.y + n.y * l.r, p.z + n.z * l.r);
        nor.push(n.x, n.y, n.z);
        u.push(k / STEPS);
        sway.push(amp, phase);
        rad.push(l.r);
      }
      if (k === STEPS) continue;
      const r0 = first + k * RADIAL, r1 = r0 + RADIAL;
      for (let j = 0; j < RADIAL; j++) {
        const j1 = (j + 1) % RADIAL;
        idx.push(r0 + j, r1 + j, r0 + j1, r0 + j1, r1 + j, r1 + j1);
      }
    }
  });
  const g = new BufferGeometry();
  g.setAttribute('position', new Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new Float32BufferAttribute(nor, 3));
  g.setAttribute('aU', new Float32BufferAttribute(u, 1));
  g.setAttribute('aSway', new Float32BufferAttribute(sway, 2));
  g.setAttribute('aR', new Float32BufferAttribute(rad, 1));
  g.setIndex(idx);
  return g;
}

/* the lamp's soft glow round its head, drawn once */
function glowTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const x = c.getContext('2d'), gr = x.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, 'rgba(255,232,196,1)');
  gr.addColorStop(0.08, 'rgba(255,218,168,0.5)');
  gr.addColorStop(0.3, 'rgba(255,206,150,0.08)');
  gr.addColorStop(1, 'rgba(255,200,140,0)');
  x.fillStyle = gr;
  x.fillRect(0, 0, 128, 128);
  const tex = new CanvasTexture(c);
  tex.colorSpace = SRGBColorSpace;
  return tex;
}

export function startStreet(foot, { reduced = false, lite = false } = {}) {
  const box = foot.querySelector('.street__scene');
  const canvas = foot.querySelector('.street__stage');
  const still = foot.querySelector('.street__still');
  const clock = foot.querySelector('[data-street-clock]');
  if (!box) return;

  let running = false;
  const tickClock = (d) => { if (clock) clock.textContent = d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }); };
  // the sky is CSS behind a transparent canvas, so the still and the live scene share it
  const paintSky = (L) => {
    foot.style.setProperty('--street-top', '#' + L.top.getHexString());
    foot.style.setProperty('--street-low', '#' + L.low.getHexString());
    foot.style.setProperty('--street-stars', L.stars.toFixed(3));
  };
  const showStill = () => {
    if (still && still.dataset.src) { still.src = still.dataset.src; still.removeAttribute('data-src'); }
    foot.classList.add('is-still');
  };

  const d0 = now();
  tickClock(d0);
  paintSky(lightAt(sunAt(d0).elev));
  setInterval(() => { const d = now(); tickClock(d); if (!running) paintSky(lightAt(sunAt(d).elev)); }, 20000);

  let gl2 = false;
  try { gl2 = !!document.createElement('canvas').getContext('webgl2'); } catch { /* none */ }
  if (reduced || lite || !gl2 || !canvas) { showStill(); return; }

  let renderer;
  try {
    renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'low-power' });
  } catch { showStill(); return; }
  renderer.setClearColor(0x000000, 0);
  renderer.outputColorSpace = SRGBColorSpace;
  renderer.toneMapping = AgXToneMapping;

  const scene = new Scene();
  const camera = new PerspectiveCamera(46, 1, 0.3, 400);
  const hemi = skyLight();
  const sun = new DirectionalLight(0xffffff, 1);
  scene.add(hemi, sun, sun.target);
  // three's Fog is three numbers and a flag, so the bundle needs no class for it
  scene.fog = { isFog: true, name: '', color: new Color(), near: 18, far: 95 };

  // Blender's Z-up metres to three's Y-up
  const v3 = (p) => new Vector3(p[0], p[2], -p[1]);

  let lampMat = null, lampLight = null, glow = null, lineMat = null, wire = null;
  const base = { pos: new Vector3(), target: new Vector3(), fov: 46 };
  const camPos = new Vector3();   // base.pos, drawn back on narrow screens so the whole pole fits
  const pole = new Vector3(0, 7, 0);

  // the ground: asphalt for the lamp's pool of light
  const ground = new Mesh(new PlaneGeometry(220, 160), new MeshStandardMaterial({ color: 0x1c1c20, roughness: 0.94 }));
  ground.rotation.x = -Math.PI / 2;
  ground.position.set(0, 0, -6);
  scene.add(ground);

  /* the lines swing across the street in the vertex shader, strongest mid-span, and are never
     drawn thinner than about a pixel: far off, a 6 mm wire would break into dots */
  function hangLines(spec) {
    lineMat = new MeshStandardMaterial({ color: 0x0d0d0f, roughness: 0.55, metalness: 0 });
    lineMat.onBeforeCompile = (sh) => {
      sh.uniforms.uTime = { value: 0 };
      sh.uniforms.uWind = { value: 1 };
      sh.uniforms.uPix = { value: pixAngle() };
      lineMat.userData.shader = sh;
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nattribute float aU;\nattribute vec2 aSway;\nattribute float aR;\nuniform float uTime, uWind, uPix;')
        .replace('#include <begin_vertex>', [
          'vec3 axis = position - normal * aR;',
          'float dist = length( ( modelViewMatrix * vec4( axis, 1.0 ) ).xyz );',
          'vec3 transformed = axis + normal * max( aR, dist * uPix );',
          'float bell = 4.0 * aU * ( 1.0 - aU );',
          'float s = sin( uTime * 1.15 + aSway.y ) * 0.7 + sin( uTime * 0.43 + aSway.y * 1.7 ) * 0.3;',
          'transformed += vec3( 0.0, abs( s ) * 0.18, s ) * bell * aSway.x * uWind;',
        ].join('\n'));
    };
    wire = new Mesh(tubes(spec.lines, v3), lineMat);
    wire.frustumCulled = false;
    scene.add(wire);
  }

  // the lamp: a spot out over the street (a street light lights the road, not its own post)
  // and a glow round the head, a plane that always faces the camera
  function lightLamp(at) {
    const p = v3(at);
    lampLight = new SpotLight(0xffd9a0, 0, 30, 48 * DEG, 0.6, 1.6);
    lampLight.position.copy(p);
    lampLight.target.position.set(p.x * 3.2, 0, p.z * 3.2);
    scene.add(lampLight, lampLight.target);
    glow = new Mesh(new PlaneGeometry(1.6, 1.6), new MeshBasicMaterial({
      map: glowTexture(), blending: AdditiveBlending, depthWrite: false, transparent: true, fog: false,
    }));
    glow.position.copy(p).add(new Vector3(0, -0.04, 0));
    glow.renderOrder = 2;
    scene.add(glow);
  }

  function applyLight(d) {
    const s = sunAt(d), L = lightAt(s.elev);
    paintSky(L);
    hemi.color.copy(L.sky);
    hemi.intensity = L.amb;
    sun.color.copy(L.sun);
    sun.intensity = L.sunI;
    const e = Math.max(s.elev, 8) * DEG;   // below the horizon it is the moon's or the sky's light
    sun.position.set(Math.sin(s.az) * Math.cos(e) * 50, Math.sin(e) * 50, Math.cos(s.az) * Math.cos(e) * 30 - 10);
    scene.fog.color.copy(L.low).multiplyScalar(0.85);
    if (lampMat) { lampMat.emissive.set(0xffd9a0); lampMat.emissiveIntensity = 6 * L.lamp; }
    if (lampLight) lampLight.intensity = 60 * L.lamp;
    if (glow) { glow.material.opacity = 0.8 * L.lamp; glow.visible = L.lamp > 0.02; }
  }

  // framing: the pole stays to the right of the copy at any window shape
  let W = 0, H = 0;
  const pixAngle = () => 0.75 * 2 * Math.tan(camera.fov * DEG / 2) / Math.max(1, H);
  function frame() {
    const r = box.getBoundingClientRect();
    const w = Math.max(1, Math.round(r.width)), h = Math.max(1, Math.round(r.height));
    if (w === W && h === H) return;
    W = w; H = h;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
    renderer.setSize(w, h, false);
    const aspect = w / h;
    camera.aspect = aspect;
    camera.fov = base.fov * (aspect < 0.9 ? 1.2 : aspect < 1.3 ? 1.08 : 1);
    camera.clearViewOffset();
    camera.updateProjectionMatrix();
    camPos.copy(base.pos).sub(base.target).multiplyScalar(aspect < 0.9 ? 1.5 : aspect < 1.3 ? 1.18 : 1).add(base.target);
    camera.position.copy(camPos);
    camera.lookAt(base.target);
    camera.updateMatrixWorld();
    // where the pole lands, and where it should: right of the copy on wide screens, a little
    // right of the middle on a phone, where the copy sits above the scene
    const want = aspect < 0.9 ? 0.62 : aspect < 1.3 ? 0.7 : 0.74;
    const ndc = pole.clone().project(camera).x;
    camera.setViewOffset(w, h, (ndc - (want * 2 - 1)) / 2 * w, 0, w, h);
    camera.updateProjectionMatrix();
    if (lineMat && lineMat.userData.shader) lineMat.userData.shader.uniforms.uPix.value = pixAngle();
  }

  // a light hand on the camera: the pointer leans it a little, nothing else
  const lean = { x: 0, y: 0, tx: 0, ty: 0 };
  if (matchMedia('(pointer: fine)').matches) {
    foot.addEventListener('pointermove', (e) => {
      const r = foot.getBoundingClientRect();
      lean.tx = (e.clientX - r.left) / r.width * 2 - 1;
      lean.ty = (e.clientY - r.top) / r.height * 2 - 1;
    });
    foot.addEventListener('pointerleave', () => { lean.tx = lean.ty = 0; });
  }

  // the loop: only while the footer is on screen and the tab is visible
  let visible = false, raf = 0, lastLight = -Infinity, ready = false;
  const t0 = performance.now();
  function loop(ms) {
    raf = requestAnimationFrame(loop);
    frame();
    const t = (ms - t0) / 1000;
    if (ms - lastLight > 30000) { applyLight(now()); lastLight = ms; }
    lean.x += (lean.tx - lean.x) * 0.04;
    lean.y += (lean.ty - lean.y) * 0.04;
    camera.position.set(camPos.x + lean.x * 0.45, camPos.y - lean.y * 0.25, camPos.z);
    camera.lookAt(base.target);
    if (glow) glow.quaternion.copy(camera.quaternion);
    if (lineMat && lineMat.userData.shader) {
      const u = lineMat.userData.shader.uniforms;
      u.uTime.value = t;
      // the wind: a steady breath with slow gusts
      u.uWind.value = 0.55 + 0.3 * Math.sin(t * 0.11) + 0.25 * Math.max(0, Math.sin(t * 0.37 + 1.3)) * Math.sin(t * 0.07);
    }
    renderer.render(scene, camera);
    if (!ready) { ready = true; foot.classList.add('is-live'); }
  }
  // a page loaded in a background tab may never hear the observer, so the footer's place on
  // screen is read directly too
  const onScreen = () => { const r = foot.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight; };
  function start() {
    if (!visible) visible = onScreen();
    if (!running && visible && !document.hidden && wire) { running = true; lastLight = -Infinity; raf = requestAnimationFrame(loop); }
  }
  function stop() { running = false; cancelAnimationFrame(raf); }
  document.addEventListener('visibilitychange', () => (document.hidden ? stop() : start()));
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); stop(); showStill(); });
  new IntersectionObserver((es) => {
    visible = es.some((e) => e.isIntersecting);
    if (visible) start(); else stop();
  }, { threshold: 0 }).observe(foot);

  // load: the pole, then its lines
  Promise.all([
    fetch(asset('mast.lines.json?v=4ec1255853')).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }),
    new GLTFLoader().loadAsync(asset('mast.gltf?v=acf90613c9')),
  ]).then(([spec, gltf]) => {
    base.pos.copy(v3(spec.camera.pos));
    base.target.copy(v3(spec.camera.target));
    base.fov = spec.camera.fov;
    gltf.scene.traverse((o) => { if (o.isMesh && o.material && o.material.name === 'lamp') lampMat = o.material; });
    scene.add(gltf.scene);
    hangLines(spec);
    lightLamp(spec.lamp);
    applyLight(now());
    W = H = 0;
    frame();
    start();
  }).catch(() => showStill());
}
