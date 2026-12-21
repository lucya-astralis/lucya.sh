/* ============================================================================
   LITE MODE — shared by index.html and legal.html.

   Decides lite vs. full BEFORE first paint, so this MUST stay a render-blocking
   <script src="lite.js"></script> in <head> (no defer / no async) — otherwise
   the heavy version flashes for a frame before html.lite is applied.

   Auto-on ONLY for genuinely weak hardware (<= 2 GB RAM or <= 2 cores) or
   data-saver. Exposes window.LUCYA_LITE and sets <html class="lite">.

   The classic site's lite switch kept its choice in localStorage('lucya-lite').
   That switch is gone, so a '1' left behind would hold the intro and the planet
   back for good with no way to undo it: it is cleared, not read.

   NOTE: prefers-reduced-motion does NOT force lite here — reduced motion is
   handled independently by a dedicated @media block in styles.css that kills
   animations/transitions. Lite stays reserved for weak hardware / data-saver.
   ============================================================================ */
(function () {
  try { localStorage.removeItem('lucya-lite'); } catch (e) {}
  var n = navigator;
  var mem = n.deviceMemory || 8;
  var cores = n.hardwareConcurrency || 8;
  var save = !!(n.connection && n.connection.saveData);
  var lite = mem <= 2 || cores <= 2 || save;
  window.LUCYA_LITE = lite;
  if (lite) document.documentElement.classList.add('lite');
})();
