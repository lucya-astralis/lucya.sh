/* Decides, before first paint, whether the laptop intro runs. Must stay a
   render-blocking script right after lite.js: it holds the page and the boot
   splash back, which has to happen before either can flash.

   Sets window.LUCYA_INTRO. concept.js starts its boot on 'lucya:intro-done', which
   window.lucyaIntroDone() fires when the intro ends, is skipped or fails.

   window.lucyaIntroNote(text) keeps a timed trail of why the intro ran, ended or
   bailed (window.LUCYA_INTRO_WHY). ?intro=why runs the intro as usual and shows that
   trail on top, for browsers no devtools reach, such as the ones inside apps. */
(function () {
  var trail = window.LUCYA_INTRO_WHY = [];
  var note = window.lucyaIntroNote = function (text) {
    trail.push(Math.round(performance.now()) + ' ' + text);
    if (window.lucyaIntroShowWhy) window.lucyaIntroShowWhy();
  };

  // A reload starts over: only a link that was followed keeps its #section.
  var nav = performance.getEntriesByType('navigation')[0];
  if (nav && nav.type === 'reload' && location.href.indexOf('#') !== -1) {
    history.scrollRestoration = 'manual';
    history.replaceState(null, '', location.pathname + location.search);
    // the browser has taken the fragment by now and keeps to it until the page has loaded
    window.addEventListener('load', function () {
      scrollTo({ top: 0, behavior: 'instant' });
    });
  }

  var ENABLE_LAPTOP_INTRO = true;

  // ?intro=on forces it past the flag, Lite and deep links; ?intro=off disables it.
  var override = new URLSearchParams(location.search).get('intro');

  function hasWebGL2() {
    var gl = document.createElement('canvas').getContext('webgl2');
    if (gl && gl.getExtension('WEBGL_lose_context')) gl.getExtension('WEBGL_lose_context').loseContext();
    return !!gl;
  }

  function wanted() {
    if (override === 'off') return 'off: ?intro=off';
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return 'off: reduced motion';
    if (!hasWebGL2()) return 'off: no WebGL 2';
    if (override === 'on') return 'on: ?intro=on';
    if (!ENABLE_LAPTOP_INTRO) return 'off: flag';
    if (window.LUCYA_LITE) return 'off: lite';
    if (location.hash) return 'off: deep link ' + location.hash;
    return 'on';
  }

  if (override === 'why') showWhy();
  note(navigator.userAgent);
  note('viewport ' + innerWidth + 'x' + innerHeight + ' dpr ' + devicePixelRatio + ', ' + document.visibilityState +
    ', cores ' + navigator.hardwareConcurrency + ', mem ' + navigator.deviceMemory + ', nav ' + (nav ? nav.type : '?'));
  var verdict = wanted();
  note('gate ' + verdict);
  window.LUCYA_INTRO = verdict.indexOf('on') === 0;
  if (!window.LUCYA_INTRO) return;

  // The intro always hands over to the top of the page. Left to itself, a reload puts
  // the page back where it was, out of sight behind the intro, so it would come up scrolled.
  history.scrollRestoration = 'manual';

  var root = document.documentElement;
  var hold = document.createElement('style');
  hold.textContent =
    'html.lintro-hold body{background:#000}' +
    'html.lintro-hold body>*:not(.lintro){opacity:0}' +
    'html.lintro-hold .splash{display:none}';
  document.head.appendChild(hold);
  root.classList.add('lintro-hold');

  var done = false;
  window.lucyaIntroDone = function () {
    if (done) return;
    done = true;
    note('done' + (window.LUCYA_INTRO ? ' (zoomed in)' : ' (cut short)'));
    scrollTo({ top: 0, behavior: 'instant' });
    root.classList.remove('lintro-hold');
    hold.remove();
    window.dispatchEvent(new CustomEvent('lucya:intro-done'));
  };

  // loader.js never ran (blocked, 404): the page must not stay held back
  window.addEventListener('load', function () {
    if (!window.LUCYA_INTRO_LOADING) {
      note('loader.js never ran');
      window.lucyaIntroDone();
    }
  });

  function showWhy() {
    ['visibilitychange', 'pagehide', 'pageshow', 'blur', 'focus'].forEach(function (type) {
      addEventListener(type, function () { note(type + ' ' + document.visibilityState); }, true);
    });
    addEventListener('resize', function () { note('resize ' + innerWidth + 'x' + innerHeight); });
    addEventListener('error', function (e) { note('error ' + e.message); });
    addEventListener('unhandledrejection', function (e) { note('rejection ' + e.reason); });
    var box;
    window.lucyaIntroShowWhy = function () {
      if (!document.body) return;
      if (!box) {
        box = document.createElement('pre');
        box.style.cssText = 'position:fixed;inset:0 0 auto 0;z-index:2147483647;margin:0;padding:8px;' +
          'max-height:45vh;overflow:auto;font:11px/1.35 ui-monospace,monospace;white-space:pre-wrap;' +
          'color:#fff;background:rgba(0,0,0,.78);pointer-events:none';
        // beside the body: lintro-hold fades out everything in it but the intro
        document.documentElement.appendChild(box);
      }
      box.textContent = trail.join('\n');
      box.scrollTop = box.scrollHeight;  // it takes no touches, so the newest lines stay in view
    };
    document.addEventListener('DOMContentLoaded', window.lucyaIntroShowWhy);
  }
})();
