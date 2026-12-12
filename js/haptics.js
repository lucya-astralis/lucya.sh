// A light tap under the finger where the page answers one: a machine picked, a filter
// flipped, a tab, a track, the library opened or closed, a jump down the page.
//
// Where the Vibration API is (Android), it buzzes briefly. iOS has none, but Safari
// (18, the control itself since 17.4) plays the system's switch haptic when an
// <input type="checkbox" switch> is toggled, and a click on its label toggles it; so a
// label with a switch, out of sight in <head>, is clicked and taken away again. WebKit
// plays that only inside the visitor's own gesture (bug 285120), which is why this runs
// from their taps and never on a timer or a scroll. It rests on undocumented behaviour:
// ios-haptics reports Apple closed it in iOS 26.5, and where it is closed it does nothing.
// Desktops have neither and feel nothing.

const VIBRATE = typeof navigator.vibrate === 'function';
const IOS = !VIBRATE && navigator.maxTouchPoints > 0 && /AppleWebKit/.test(navigator.userAgent);

const TAPS = { tick: 1, confirm: 2 };
const BUZZ = 14;    // ms of each tap where the Vibration API is
const GAP = 110;    // ms between two taps; short enough that Safari still counts the second as the gesture's

// what counts as answering a tap: the page's controls and its jumps within itself, not
// links away from it. data-haptic names a pattern from TAPS, or "off".
const TAPPABLE = 'button, [role="button"], [role="tab"], a[href^="#"], [data-manifest-close], [data-peek], [data-haptic]';

function flip() {
  const label = document.createElement('label');
  label.setAttribute('aria-hidden', 'true');
  label.style.display = 'none';
  const input = document.createElement('input');
  input.type = 'checkbox';
  input.setAttribute('switch', '');
  label.append(input);
  // the clicks it sets off (the label's, then the switch's) go no further than the label
  label.addEventListener('click', (e) => e.stopPropagation());
  document.head.append(label);
  label.click();
  label.remove();
}

/** One of TAPS; call it from the handler of the visitor's own tap or click. */
export function haptic(kind = 'tick') {
  const taps = TAPS[kind] || 1;
  try {
    if (VIBRATE) {
      navigator.vibrate(Array.from({ length: taps * 2 - 1 }, (_, i) => (i % 2 ? GAP : BUZZ)));
    } else if (IOS) {
      flip();
      for (let i = 1; i < taps; i++) setTimeout(flip, GAP * i);
    }
  } catch { /* a browser that refuses is a browser without haptics */ }
}

/** Gives every control on the page its tap. Capture, so a handler's stopPropagation
 *  (the track steps, the dots) does not keep it from them. */
export function initHaptics() {
  if (!VIBRATE && !IOS) return;
  window.addEventListener('click', (e) => {
    // only the visitor's own: not this file's label, not a click one control passes to
    // another (a peek opening the card)
    if (!e.isTrusted) return;
    const el = e.target.closest?.(TAPPABLE);
    if (el && el.dataset.haptic !== 'off') haptic(el.dataset.haptic);
  }, true);
}
