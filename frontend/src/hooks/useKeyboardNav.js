import { useEffect, useCallback } from 'react';

/**
 * useKeyboardNav - Handle keyboard navigation
 * 
 * Provides keyboard event handling for photo navigation
 * and category selection.
 * 
 * @param {Object} options - Configuration options
 * @param {Function} options.onLeft - Handler for ← key
 * @param {Function} options.onRight - Handler for → key
 * @param {Function} options.onUp - Handler for ↑ key
 * @param {Function} options.onDown - Handler for ↓ key
 * @param {Function} options.onPageUp - Handler for PageUp key
 * @param {Function} options.onPageDown - Handler for PageDown key
 * @param {Function} options.onNumber - Handler for 1-9 keys, receives number as argument
 * @param {Function} options.onSpace - Handler for spacebar
 * @param {Function} options.onEscape - Handler for escape key
 * @param {Function} options.onG - Handler for 'g' key (grid toggle)
 * @param {Function} options.onC - Handler for 'c' key (cluster panel toggle)
 * @param {Function} options.onQuestionMark - Handler for '?' key (help)
 * @param {boolean} options.enabled - Enable/disable keyboard handling (default true)
 * 
 * @example
 * useKeyboardNav({
 *   onLeft: () => navigateToPrevious(),
 *   onRight: () => navigateToNext(),
 *   onUp: () => navigateToPreviousCluster(),
 *   onDown: () => navigateToNextCluster(),
 *   onNumber: (num) => setCategory(num),
 *   onSpace: () => toggleFullscreen(),
 *   onEscape: () => exitFullscreen(),
 * });
 */
export function useKeyboardNav({
  onLeft,
  onRight,
  onUp,
  onDown,
  onPageUp,
  onPageDown,
  onNumber,
  onSpace,
  onEscape,
  onG,
  onC,
  onQuestionMark,
  enabled = true,
}) {
  const handleKeyDown = useCallback(
    (event) => {
      // Ignore if typing in input/textarea or if modifier keys are pressed
      // (except Shift for '?')
      const isInputField =
        event.target?.tagName === 'INPUT' ||
        event.target?.tagName === 'TEXTAREA' ||
        event.target?.isContentEditable;

      if (isInputField) {
        return;
      }

      // Don't interfere with browser shortcuts (Ctrl, Alt, Meta)
      // But allow Shift for '?' key
      if (event.ctrlKey || event.altKey || event.metaKey) {
        return;
      }

      switch (event.key) {
        case 'ArrowLeft':
          event.preventDefault();
          onLeft?.();
          break;

        case 'ArrowRight':
          event.preventDefault();
          onRight?.();
          break;

        case 'ArrowUp':
          event.preventDefault();
          onUp?.();
          break;

        case 'ArrowDown':
          event.preventDefault();
          onDown?.();
          break;

        case 'PageUp':
          event.preventDefault();
          onPageUp?.();
          break;

        case 'PageDown':
          event.preventDefault();
          onPageDown?.();
          break;

        case ' ':
          event.preventDefault();
          onSpace?.();
          break;

        case 'Escape':
          event.preventDefault();
          onEscape?.();
          break;

        case 'g':
        case 'G':
          event.preventDefault();
          onG?.();
          break;

        case 'c':
        case 'C':
          event.preventDefault();
          onC?.();
          break;

        case '?':
          event.preventDefault();
          onQuestionMark?.();
          break;

        default:
          // Check for number keys
          const num = parseInt(event.key, 10);
          if (!isNaN(num) && num >= 1 && num <= 9) {
            event.preventDefault();
            onNumber?.(num);
          }
          break;
      }
    },
    [onLeft, onRight, onUp, onDown, onPageUp, onPageDown, onNumber, onSpace, onEscape, onG, onC, onQuestionMark]
  );

  useEffect(() => {
    if (!enabled) return;

    window.addEventListener('keydown', handleKeyDown);
    
    // Cleanup function to remove event listener
    return () => {
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [enabled, handleKeyDown]);
}
