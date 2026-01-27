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

  describe('Number key handling', () => {
    it('calls onNumber with correct number for 1-9', () => {
      const onNumber = vi.fn();
      renderHook(() => useKeyboardNav({ onNumber }));

      for (let i = 1; i <= 9; i++) {
        fireKeyDown(i.toString());
      }

      expect(onNumber).toHaveBeenCalledTimes(9);
      expect(onNumber).toHaveBeenNthCalledWith(1, 1);
      expect(onNumber).toHaveBeenNthCalledWith(2, 2);
      expect(onNumber).toHaveBeenNthCalledWith(3, 3);
      expect(onNumber).toHaveBeenNthCalledWith(9, 9);
    });

    it('does not call onNumber for 0', () => {
      const onNumber = vi.fn();
      renderHook(() => useKeyboardNav({ onNumber }));

      fireKeyDown('0');
      expect(onNumber).not.toHaveBeenCalled();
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
      const onNumber = vi.fn();
      renderHook(() => useKeyboardNav({ onLeft, onNumber }));

      const input = document.createElement('input');
      fireKeyDown('ArrowLeft', { target: input });
      fireKeyDown('1', { target: input });

      expect(onLeft).not.toHaveBeenCalled();
      expect(onNumber).not.toHaveBeenCalled();
    });

    it('ignores keys when typing in textarea', () => {
      const onLeft = vi.fn();
      const onNumber = vi.fn();
      renderHook(() => useKeyboardNav({ onLeft, onNumber }));

      const textarea = document.createElement('textarea');
      fireKeyDown('ArrowLeft', { target: textarea });
      fireKeyDown('1', { target: textarea });

      expect(onLeft).not.toHaveBeenCalled();
      expect(onNumber).not.toHaveBeenCalled();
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

      expect(window.addEventListener).toHaveBeenCalledWith('keydown', expect.any(Function));
    });

    it('removes event listener on unmount', () => {
      const onLeft = vi.fn();
      const { unmount } = renderHook(() => useKeyboardNav({ onLeft }));

      unmount();
      expect(window.removeEventListener).toHaveBeenCalledWith('keydown', expect.any(Function));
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
        onNumber: vi.fn(),
        onSpace: vi.fn(),
        onEscape: vi.fn(),
        onG: vi.fn(),
        onQuestionMark: vi.fn(),
      };

      renderHook(() => useKeyboardNav(handlers));

      fireKeyDown('ArrowLeft');
      fireKeyDown('ArrowRight');
      fireKeyDown('ArrowUp');
      fireKeyDown('ArrowDown');
      fireKeyDown('1');
      fireKeyDown(' ');
      fireKeyDown('Escape');
      fireKeyDown('g');
      fireKeyDown('?');

      expect(handlers.onLeft).toHaveBeenCalledTimes(1);
      expect(handlers.onRight).toHaveBeenCalledTimes(1);
      expect(handlers.onUp).toHaveBeenCalledTimes(1);
      expect(handlers.onDown).toHaveBeenCalledTimes(1);
      expect(handlers.onNumber).toHaveBeenCalledTimes(1);
      expect(handlers.onSpace).toHaveBeenCalledTimes(1);
      expect(handlers.onEscape).toHaveBeenCalledTimes(1);
      expect(handlers.onG).toHaveBeenCalledTimes(1);
      expect(handlers.onQuestionMark).toHaveBeenCalledTimes(1);
    });
  });

  describe('preventDefault behavior', () => {
    it('prevents default for navigation keys', () => {
      renderHook(() => useKeyboardNav({ onLeft: vi.fn() }));

      const event = fireKeyDown('ArrowLeft');
      expect(event.preventDefault).toHaveBeenCalled();
    });

    it('prevents default for number keys', () => {
      renderHook(() => useKeyboardNav({ onNumber: vi.fn() }));

      const event = fireKeyDown('1');
      expect(event.preventDefault).toHaveBeenCalled();
    });

    it('prevents default for special keys', () => {
      renderHook(() => useKeyboardNav({ onSpace: vi.fn() }));

      const event = fireKeyDown(' ');
      expect(event.preventDefault).toHaveBeenCalled();
    });
  });
});
