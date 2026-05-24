import { useEffect, useCallback } from 'react';

/**
 * useKeyboardNav - global keyboard shortcuts for the photo viewer.
 *
 * Robustness notes:
 *  - The listener is attached in the **capture** phase on ``window`` so we
 *    fire before any browser-level features that intercept letter keys.
 *    Firefox's Type-Ahead Find (``accessibility.typeaheadfind``), when
 *    enabled, swallows printable characters and was eating R / B / G in
 *    user reports.
 *  - We match on both ``event.key`` and ``event.code``. ``code`` reflects
 *    the physical key position (``KeyR``, ``KeyB``, etc.) and is layout-
 *    independent — useful when ``key`` returns the wrong character or a
 *    dead key on non-QWERTY layouts.
 *  - On match we call both ``preventDefault()`` and ``stopPropagation()``.
 */

// Map both event.key (lowercase) and event.code → canonical key id.
const KEY_TO_CANONICAL = {
  arrowleft: 'arrowleft',
  arrowright: 'arrowright',
  arrowup: 'arrowup',
  arrowdown: 'arrowdown',
  pageup: 'pageup',
  pagedown: 'pagedown',
  ' ': 'space',
  spacebar: 'space',
  escape: 'escape',
  esc: 'escape',
  '?': 'question',
  y: 'y', n: 'n', m: 'm',
  b: 'b', g: 'g', c: 'c',
  x: 'x', r: 'r', t: 't', p: 'p',
  delete: 'x',
};

const CODE_TO_CANONICAL = {
  ArrowLeft: 'arrowleft',
  ArrowRight: 'arrowright',
  ArrowUp: 'arrowup',
  ArrowDown: 'arrowdown',
  PageUp: 'pageup',
  PageDown: 'pagedown',
  Space: 'space',
  Escape: 'escape',
  Slash: 'question', // Shift+/ produces '?' on most layouts
  KeyY: 'y', KeyN: 'n', KeyM: 'm',
  KeyB: 'b', KeyG: 'g', KeyC: 'c',
  KeyX: 'x', KeyR: 'r', KeyT: 't', KeyP: 'p',
  Delete: 'x',
  Backspace: 'x',
};

export function useKeyboardNav({
  onLeft,
  onRight,
  onUp,
  onDown,
  onPageUp,
  onPageDown,
  onSpace,
  onEscape,
  onY,
  onN,
  onM,
  onB,
  onG,
  onC,
  onX,
  onR,
  onT,
  onP,
  onQuestionMark,
  enabled = true,
}) {
  const handleKeyDown = useCallback(
    (event) => {
      const target = event.target;
      const isInputField =
        target?.tagName === 'INPUT' ||
        target?.tagName === 'TEXTAREA' ||
        target?.tagName === 'SELECT' ||
        target?.isContentEditable;
      if (isInputField) return;

      // Don't interfere with browser shortcuts (Ctrl, Alt, Meta).
      if (event.ctrlKey || event.altKey || event.metaKey) return;

      // ``?`` requires Shift on most layouts and ``event.key`` already
      // carries that, so check key first; otherwise prefer ``code`` (it
      // is layout-independent and isn't intercepted by Type-Ahead Find).
      const keyLower = (event.key || '').toLowerCase();
      const canonical =
        KEY_TO_CANONICAL[keyLower] ?? CODE_TO_CANONICAL[event.code] ?? null;

      const handlers = {
        arrowleft: onLeft,
        arrowright: onRight,
        arrowup: onUp,
        arrowdown: onDown,
        pageup: onPageUp,
        pagedown: onPageDown,
        space: onSpace,
        escape: onEscape,
        question: onQuestionMark,
        y: onY, n: onN, m: onM,
        b: onB, g: onG, c: onC,
        x: onX, r: onR, t: onT, p: onP,
      };

      const handler = handlers[canonical];
      if (!handler) return;

      // Cancel default + immediately stop any other listeners on this
      // target so Type-Ahead Find, Vimium-style extensions, in-page
      // accesskeys, etc. don't also react to the same keystroke.
      event.preventDefault();
      event.stopPropagation();
      if (typeof event.stopImmediatePropagation === 'function') {
        event.stopImmediatePropagation();
      }
      handler();
    },
    [onLeft, onRight, onUp, onDown, onPageUp, onPageDown,
     onSpace, onEscape, onY, onN, onM, onB, onG, onC,
     onX, onR, onT, onP, onQuestionMark]
  );

  useEffect(() => {
    if (!enabled) return;
    // Bind in the capture phase on **both** window and document. Some
    // browser extensions (Vimium, SurfingKeys) and built-in features
    // (Firefox Type-Ahead Find) attach their own capture-phase listeners
    // — binding to both targets gives us two chances to fire first, and
    // ``stopImmediatePropagation`` in the handler prevents the other
    // listener on the same target from firing.
    const options = { capture: true };
    window.addEventListener('keydown', handleKeyDown, options);
    document.addEventListener('keydown', handleKeyDown, options);
    return () => {
      window.removeEventListener('keydown', handleKeyDown, options);
      document.removeEventListener('keydown', handleKeyDown, options);
    };
  }, [enabled, handleKeyDown]);
}

export default useKeyboardNav;
