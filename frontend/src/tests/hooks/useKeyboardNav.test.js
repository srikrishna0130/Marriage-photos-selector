import { renderHook } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { useKeyboardNav } from '../../hooks/useKeyboardNav';

describe('useKeyboardNav', () => {
  let eventListeners = {};

  beforeEach(() => {
    // Mock addEventListener and removeEventListener
    eventListeners = {};
    window.addEventListener = vi.fn((event, callback) => {
      eventListeners[event] = callback;
    });
    window.removeEventListener = vi.fn((event) => {
      delete eventListeners[event];
    });
  });

  afterEach(() => {
    vi.clearAllMocks();
  });

  const fireKeyDown = (key, options = {}) => {
    const event = new KeyboardEvent('keydown', {
      key,
      bubbles: true,
      ...options,
    });
    Object.defineProperty(event, 'preventDefault', {
      value: vi.fn(),
    });
    if (options.target) {
      Object.defineProperty(event, 'target', {
        value: options.target,
      });
    }
    if (eventListeners.keydown) {
      eventListeners.keydown(event);
    }
    return event;
  };

  describe('Arrow key navigation', () => {
    it('calls onLeft when left arrow pressed', () => {
      const onLeft = vi.fn();
      renderHook(() => useKeyboardNav({ onLeft }));

      const event = fireKeyDown('ArrowLeft');
      expect(onLeft).toHaveBeenCalledTimes(1);
      expect(event.preventDefault).toHaveBeenCalled();
    });

    it('calls onRight when right arrow pressed', () => {
      const onRight = vi.fn();
      renderHook(() => useKeyboardNav({ onRight }));

      const event = fireKeyDown('ArrowRight');
      expect(onRight).toHaveBeenCalledTimes(1);
      expect(event.preventDefault).toHaveBeenCalled();
    });

    it('calls onUp when up arrow pressed', () => {
      const onUp = vi.fn();
      renderHook(() => useKeyboardNav({ onUp }));

      const event = fireKeyDown('ArrowUp');
      expect(onUp).toHaveBeenCalledTimes(1);
      expect(event.preventDefault).toHaveBeenCalled();
    });

    it('calls onDown when down arrow pressed', () => {
      const onDown = vi.fn();
      renderHook(() => useKeyboardNav({ onDown }));

      const event = fireKeyDown('ArrowDown');
      expect(onDown).toHaveBeenCalledTimes(1);
      expect(event.preventDefault).toHaveBeenCalled();
    });
  });

  describe('Category key handling', () => {
    it('calls onY when y or Y pressed', () => {
      const onY = vi.fn();
      renderHook(() => useKeyboardNav({ onY }));

      fireKeyDown('y');
      fireKeyDown('Y');

      expect(onY).toHaveBeenCalledTimes(2);
    });

    it('calls onN when n or N pressed', () => {
      const onN = vi.fn();
      renderHook(() => useKeyboardNav({ onN }));

      fireKeyDown('n');
      fireKeyDown('N');

      expect(onN).toHaveBeenCalledTimes(2);
    });

    it('calls onM when m or M pressed', () => {
      const onM = vi.fn();
      renderHook(() => useKeyboardNav({ onM }));

      fireKeyDown('m');
      fireKeyDown('M');

      expect(onM).toHaveBeenCalledTimes(2);
    });

    it('calls onB when b or B pressed', () => {
      const onB = vi.fn();
      renderHook(() => useKeyboardNav({ onB }));

      fireKeyDown('b');
      fireKeyDown('B');

      expect(onB).toHaveBeenCalledTimes(2);
    });

    it('calls onG when g or G pressed', () => {
      const onG = vi.fn();
      renderHook(() => useKeyboardNav({ onG }));

      fireKeyDown('g');
      fireKeyDown('G');

      expect(onG).toHaveBeenCalledTimes(2);
    });

    it('calls onC when c or C pressed', () => {
      const onC = vi.fn();
      renderHook(() => useKeyboardNav({ onC }));

      fireKeyDown('c');
      fireKeyDown('C');

      expect(onC).toHaveBeenCalledTimes(2);
    });

    it('calls onX when x or X pressed', () => {
      const onX = vi.fn();
      renderHook(() => useKeyboardNav({ onX }));

      fireKeyDown('x');
      fireKeyDown('X');

      expect(onX).toHaveBeenCalledTimes(2);
    });

    it('calls onX when Delete pressed', () => {
      const onX = vi.fn();
      renderHook(() => useKeyboardNav({ onX }));

      fireKeyDown('Delete');

      expect(onX).toHaveBeenCalledTimes(1);
    });

    it('calls onR when r or R pressed', () => {
      const onR = vi.fn();
      renderHook(() => useKeyboardNav({ onR }));

      fireKeyDown('r');
      fireKeyDown('R');

      expect(onR).toHaveBeenCalledTimes(2);
    });
  });

  describe('Special keys', () => {
    it('calls onSpace when spacebar pressed', () => {
      const onSpace = vi.fn();
      renderHook(() => useKeyboardNav({ onSpace }));

      const event = fireKeyDown(' ');
      expect(onSpace).toHaveBeenCalledTimes(1);
      expect(event.preventDefault).toHaveBeenCalled();
    });

    it('calls onEscape when escape pressed', () => {
      const onEscape = vi.fn();
      renderHook(() => useKeyboardNav({ onEscape }));

      const event = fireKeyDown('Escape');
      expect(onEscape).toHaveBeenCalledTimes(1);
      expect(event.preventDefault).toHaveBeenCalled();
    });

    it('calls onG when g or G pressed', () => {
      const onG = vi.fn();
      renderHook(() => useKeyboardNav({ onG }));

      fireKeyDown('g');
      fireKeyDown('G');

      expect(onG).toHaveBeenCalledTimes(2);
    });

    it('calls onQuestionMark when ? pressed', () => {
      const onQuestionMark = vi.fn();
      renderHook(() => useKeyboardNav({ onQuestionMark }));

      const event = fireKeyDown('?');
      expect(onQuestionMark).toHaveBeenCalledTimes(1);
      expect(event.preventDefault).toHaveBeenCalled();
    });
  });

  describe('Input field handling', () => {
    it('ignores keys when typing in input field', () => {
      const onLeft = vi.fn();
      const onY = vi.fn();
      renderHook(() => useKeyboardNav({ onLeft, onY }));

      const input = document.createElement('input');
      fireKeyDown('ArrowLeft', { target: input });
      fireKeyDown('y', { target: input });

      expect(onLeft).not.toHaveBeenCalled();
      expect(onY).not.toHaveBeenCalled();
    });

    it('ignores keys when typing in textarea', () => {
      const onLeft = vi.fn();
      const onY = vi.fn();
      renderHook(() => useKeyboardNav({ onLeft, onY }));

      const textarea = document.createElement('textarea');
      fireKeyDown('ArrowLeft', { target: textarea });
      fireKeyDown('y', { target: textarea });

      expect(onLeft).not.toHaveBeenCalled();
      expect(onY).not.toHaveBeenCalled();
    });

    it('ignores keys in contentEditable elements', () => {
      const onLeft = vi.fn();
      renderHook(() => useKeyboardNav({ onLeft }));

      const div = document.createElement('div');
      div.isContentEditable = true;
      fireKeyDown('ArrowLeft', { target: div });

      expect(onLeft).not.toHaveBeenCalled();
    });
  });

  describe('Modifier keys', () => {
    it('ignores keys when Ctrl is pressed', () => {
      const onLeft = vi.fn();
      renderHook(() => useKeyboardNav({ onLeft }));

      fireKeyDown('ArrowLeft', { ctrlKey: true });
      expect(onLeft).not.toHaveBeenCalled();
    });

    it('ignores keys when Alt is pressed', () => {
      const onLeft = vi.fn();
      renderHook(() => useKeyboardNav({ onLeft }));

      fireKeyDown('ArrowLeft', { altKey: true });
      expect(onLeft).not.toHaveBeenCalled();
    });

    it('ignores keys when Meta is pressed', () => {
      const onLeft = vi.fn();
      renderHook(() => useKeyboardNav({ onLeft }));

      fireKeyDown('ArrowLeft', { metaKey: true });
      expect(onLeft).not.toHaveBeenCalled();
    });

    it('allows Shift modifier for question mark', () => {
      const onQuestionMark = vi.fn();
      renderHook(() => useKeyboardNav({ onQuestionMark }));

      fireKeyDown('?', { shiftKey: true });
      expect(onQuestionMark).toHaveBeenCalledTimes(1);
    });
  });

  describe('Enabled/disabled state', () => {
    it('does not register handlers when disabled', () => {
      const onLeft = vi.fn();
      renderHook(() => useKeyboardNav({ onLeft, enabled: false }));

      expect(window.addEventListener).not.toHaveBeenCalled();
    });

    it('registers handlers when enabled', () => {
      const onLeft = vi.fn();
      renderHook(() => useKeyboardNav({ onLeft, enabled: true }));

      expect(window.addEventListener).toHaveBeenCalledWith('keydown', expect.any(Function), { capture: true });
    });

    it('removes event listener on unmount', () => {
      const onLeft = vi.fn();
      const { unmount } = renderHook(() => useKeyboardNav({ onLeft }));

      unmount();
      expect(window.removeEventListener).toHaveBeenCalledWith('keydown', expect.any(Function), { capture: true });
    });
  });

  describe('Edge cases', () => {
    it('handles missing handlers gracefully', () => {
      renderHook(() => useKeyboardNav({}));

      // Should not throw errors
      expect(() => {
        fireKeyDown('ArrowLeft');
        fireKeyDown('1');
        fireKeyDown(' ');
      }).not.toThrow();
    });

    it('handles all handlers at once', () => {
      const handlers = {
        onLeft: vi.fn(),
        onRight: vi.fn(),
        onUp: vi.fn(),
        onDown: vi.fn(),
        onY: vi.fn(),
        onN: vi.fn(),
        onM: vi.fn(),
        onB: vi.fn(),
        onG: vi.fn(),
        onC: vi.fn(),
        onX: vi.fn(),
        onR: vi.fn(),
        onSpace: vi.fn(),
        onEscape: vi.fn(),
        onQuestionMark: vi.fn(),
      };

      renderHook(() => useKeyboardNav(handlers));

      fireKeyDown('ArrowLeft');
      fireKeyDown('ArrowRight');
      fireKeyDown('ArrowUp');
      fireKeyDown('ArrowDown');
      fireKeyDown('y');
      fireKeyDown('n');
      fireKeyDown('m');
      fireKeyDown('b');
      fireKeyDown('g');
      fireKeyDown('c');
      fireKeyDown('x');
      fireKeyDown('r');
      fireKeyDown(' ');
      fireKeyDown('Escape');
      fireKeyDown('?');

      expect(handlers.onLeft).toHaveBeenCalledTimes(1);
      expect(handlers.onRight).toHaveBeenCalledTimes(1);
      expect(handlers.onUp).toHaveBeenCalledTimes(1);
      expect(handlers.onDown).toHaveBeenCalledTimes(1);
      expect(handlers.onY).toHaveBeenCalledTimes(1);
      expect(handlers.onN).toHaveBeenCalledTimes(1);
      expect(handlers.onM).toHaveBeenCalledTimes(1);
      expect(handlers.onB).toHaveBeenCalledTimes(1);
      expect(handlers.onG).toHaveBeenCalledTimes(1);
      expect(handlers.onC).toHaveBeenCalledTimes(1);
      expect(handlers.onX).toHaveBeenCalledTimes(1);
      expect(handlers.onR).toHaveBeenCalledTimes(1);
      expect(handlers.onSpace).toHaveBeenCalledTimes(1);
      expect(handlers.onEscape).toHaveBeenCalledTimes(1);
      expect(handlers.onQuestionMark).toHaveBeenCalledTimes(1);
    });
  });

  describe('preventDefault behavior', () => {
    it('prevents default for navigation keys', () => {
      renderHook(() => useKeyboardNav({ onLeft: vi.fn() }));

      const event = fireKeyDown('ArrowLeft');
      expect(event.preventDefault).toHaveBeenCalled();
    });

    it('prevents default for category keys', () => {
      renderHook(() => useKeyboardNav({ onY: vi.fn() }));

      const event = fireKeyDown('y');
      expect(event.preventDefault).toHaveBeenCalled();
    });

    it('prevents default for special keys', () => {
      renderHook(() => useKeyboardNav({ onSpace: vi.fn() }));

      const event = fireKeyDown(' ');
      expect(event.preventDefault).toHaveBeenCalled();
    });
  });
});
