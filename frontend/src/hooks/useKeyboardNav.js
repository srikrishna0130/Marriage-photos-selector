import { useEffect, useCallback } from 'react';

/**
 * useKeyboardNav - Handle keyboard navigation
 * 
 * Provides keyboard event handling for photo navigation,
 * category selection, rotation, and other actions.
 * 
 * @param {Object} options - Configuration options
 * @param {Function} options.onLeft - Handler for ← key
 * @param {Function} options.onRight - Handler for → key
 * @param {Function} options.onUp - Handler for ↑ key
 * @param {Function} options.onDown - Handler for ↓ key
 * @param {Function} options.onPageUp - Handler for PageUp key
 * @param {Function} options.onPageDown - Handler for PageDown key
 * @param {Function} options.onSpace - Handler for spacebar
 * @param {Function} options.onEscape - Handler for escape key
 * @param {Function} options.onY - Handler for 'y/Y' key (Yes)
 * @param {Function} options.onN - Handler for 'n/N' key (No)
 * @param {Function} options.onM - Handler for 'm/M' key (Maybe)
 * @param {Function} options.onB - Handler for 'b/B' key (Bride)
 * @param {Function} options.onG - Handler for 'g/G' key (Groom)
 * @param {Function} options.onC - Handler for 'c/C' key (Common)
 * @param {Function} options.onX - Handler for 'x/X' key (Clear)
 * @param {Function} options.onR - Handler for 'r/R' key (Rotate)
 * @param {Function} options.onT - Handler for 't/T' key (Toggle grid)
 * @param {Function} options.onP - Handler for 'p/P' key (Toggle panel)
 * @param {Function} options.onQuestionMark - Handler for '?' key (help)
 * @param {boolean} options.enabled - Enable/disable keyboard handling (default true)
 */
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
      const isInputField =
        event.target?.tagName === 'INPUT' ||
        event.target?.tagName === 'TEXTAREA' ||
        event.target?.isContentEditable;

      if (isInputField) {
        return;
      }

      // Don't interfere with browser shortcuts (Ctrl, Alt, Meta)
      if (event.ctrlKey || event.altKey || event.metaKey) {
        return;
      }

      const key = event.key.toLowerCase();

      switch (key) {
        case 'arrowleft':
          event.preventDefault();
          onLeft?.();
          break;

        case 'arrowright':
          event.preventDefault();
          onRight?.();
          break;

        case 'arrowup':
          event.preventDefault();
          onUp?.();
          break;

        case 'arrowdown':
          event.preventDefault();
          onDown?.();
          break;

        case 'pageup':
          event.preventDefault();
          onPageUp?.();
          break;

        case 'pagedown':
          event.preventDefault();
          onPageDown?.();
          break;

        case ' ':
          event.preventDefault();
          onSpace?.();
          break;

        case 'escape':
          event.preventDefault();
          onEscape?.();
          break;

        case 'y':
          event.preventDefault();
          onY?.();
          break;

        case 'n':
          event.preventDefault();
          onN?.();
          break;

        case 'm':
          event.preventDefault();
          onM?.();
          break;

        case 'b':
          event.preventDefault();
          onB?.();
          break;

        case 'g':
          event.preventDefault();
          onG?.();
          break;

        case 'c':
          event.preventDefault();
          onC?.();
          break;

        case 'x':
        case 'delete':
          event.preventDefault();
          onX?.();
          break;

        case 'r':
          event.preventDefault();
          onR?.();
          break;

        case 't':
          event.preventDefault();
          onT?.();
          break;

        case 'p':
          event.preventDefault();
          onP?.();
          break;

        case '?':
          event.preventDefault();
          onQuestionMark?.();
          break;

        default:
          break;
      }
    },
    [onLeft, onRight, onUp, onDown, onPageUp, onPageDown,
     onSpace, onEscape, onY, onN, onM, onB, onG, onC,
     onX, onR, onT, onP, onQuestionMark]
  );

  useEffect(() => {
    if (!enabled) return;

    window.addEventListener('keydown', handleKeyDown);
    
    return () => {
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [enabled, handleKeyDown]);
}
