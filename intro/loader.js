/* Pulls the laptop intro in when gate.js decided it runs. three.js and GSAP are
   behind the dynamic import, so nothing heavy loads otherwise. */

if (window.LUCYA_INTRO) {
  window.LUCYA_INTRO_LOADING = true;
  const css = document.createElement('link');
  css.rel = 'stylesheet';
  css.href = 'intro/intro.css?v=92118557c3';
  const cover = document.createElement('div');
  cover.className = 'lintro lintro--cover';

  // Three.js, the model and its textures take a moment on a slow line, and a black
  // page reads as a dead one. The eagle's eight pieces fly in, lock and rise until the
  // scene is ready ("formation", from logo/motion in the branding repo). Each piece is an
  // <svg> of its own, not a path in one: the browser then moves them off the main thread,
  // and they keep flying while three.js and the shaders hold it up.
  const PIECES = {
    'head': 'M518,67L415,100L403,120L454,122L421,210.5L482,249L543,210.5L538,85Z',
    'wing-l': 'M112,148L260,217L409.69,379.66L467.26,264.53L400,222.08L400,204.02L0,0Z',
    'wing-r': 'M964,0L564,204.02L564,222.08L496.74,264.53L554.31,379.66L704,217L852,148Z',
    'mid-l': 'M172.93,266.68L315.8,308.65L247.36,234.28L59.81,146.84Z',
    'mid-r': 'M904.19,146.84L716.64,234.28L648.2,308.65L791.07,266.68Z',
    'small-l': 'M289.78,367.82L400.19,400.35L343.4,338.64L191.3,293.96Z',
    'small-r': 'M772.7,293.96L620.6,338.64L563.81,400.35L674.22,367.82Z',
    'tail': 'M482,282L544.5,407L482,543L419.5,407Z',
  };
  const load = document.createElement('div');
  load.className = 'lintro__load';
  load.hidden = true;   // until intro.css is there, whose display wins over this
  load.setAttribute('role', 'status');
  const mark = document.createElement('div');
  mark.className = 'lintro__eagle';
  mark.setAttribute('aria-hidden', 'true');
  mark.innerHTML = Object.entries(PIECES)
    .map(([name, d]) => `<svg class="is-${name}" viewBox="0 0 964 543"><path d="${d}"/></svg>`).join('');
  const label = document.createElement('span');
  label.textContent = 'Loading';
  load.append(mark, label);

  const skip = document.createElement('button');
  skip.type = 'button';
  skip.className = 'lintro__skip';
  skip.textContent = 'Skip intro';
  cover.append(load, skip);

  document.documentElement.classList.add('is-scrolllock');
  document.head.append(css);
  document.body.append(cover);

  const note = window.lucyaIntroNote || (() => {});
  const leave = () => {
    note('left while loading');
    cover.remove();
    css.remove();
    document.documentElement.classList.remove('is-scrolllock');
    // no scroll stop follows from here, so the boot has to lift its own lock
    window.LUCYA_INTRO = false;
    window.lucyaIntroDone();
  };
  skip.addEventListener('click', leave);

  let shown = 0;
  const report = (fraction) => {
    shown = Math.max(shown, fraction);
    label.textContent = `Loading ${Math.round(shown * 100)}%`;
  };

  import('./intro.js?v=39a2cea33e')   // (written out, so projects/planet's vendor script can keep it in step)
    .then(({ runIntro }) => runIntro(cover, { skip, leave, load, report }))
    .catch((err) => {
      console.warn('laptop intro skipped:', err);
      note(`intro failed: ${err && err.stack || err}`);
      leave();
    });
}
