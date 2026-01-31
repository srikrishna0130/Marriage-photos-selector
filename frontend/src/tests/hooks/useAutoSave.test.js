import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, waitFor, act } from '@testing-library/react';
import { useAutoSave } from '../../hooks/useAutoSave';

describe('useAutoSave', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.useRealTimers();
  });

  it('should initialize with idle status', () => {
    const saveFn = vi.fn();
    const { result } = renderHook(() => useAutoSave(saveFn, { data: 'test' }));

    expect(result.current.saveStatus).toBe('idle');
    expect(result.current.error).toBeNull();
    expect(typeof result.current.manualSave).toBe('function');
  });

  it('should debounce save operations', async () => {
    const saveFn = vi.fn().mockResolvedValue(undefined);
    const { result, rerender } = renderHook(
      ({ data }) => useAutoSave(saveFn, data, { debounceMs: 2000 }),
      { initialProps: { data: { value: 1 } } }
    );

    // Change data multiple times quickly
    rerender({ data: { value: 2 } });
    rerender({ data: { value: 3 } });
    rerender({ data: { value: 4 } });

    // Save should not be called yet
    expect(saveFn).not.toHaveBeenCalled();

    // Fast-forward past debounce time
    await act(async () => {
      vi.advanceTimersByTime(2000);
      await Promise.resolve();
    });

    // Should be called with the latest data
    expect(saveFn).toHaveBeenCalledTimes(1);
    expect(saveFn).toHaveBeenCalledWith({ value: 4 });
  });

  it('should update save status during save operation', async () => {
    const saveFn = vi.fn().mockResolvedValue(undefined);
    
    const { result, rerender } = renderHook(
      ({ data }) => useAutoSave(saveFn, data, { debounceMs: 500 }),
      { initialProps: { data: { value: 1 } } }
    );

    // Trigger save
    rerender({ data: { value: 2 } });

    // Fast-forward past debounce
    await act(async () => {
      vi.advanceTimersByTime(500);
      await Promise.resolve(); // Flush promises
    });

    // Should be in saved state
    expect(result.current.saveStatus).toBe('saved');

    // Should auto-return to idle after 2 seconds
    await act(async () => {
      vi.advanceTimersByTime(2000);
    });

    expect(result.current.saveStatus).toBe('idle');
  }, 10000);

  it('should handle save errors', async () => {
    const saveFn = vi.fn().mockRejectedValue(new Error('Save failed'));
    
    const { result, rerender } = renderHook(
      ({ data }) => useAutoSave(saveFn, data, { debounceMs: 500 }),
      { initialProps: { data: { value: 1 } } }
    );

    // Trigger save
    rerender({ data: { value: 2 } });

    // Fast-forward past debounce
    await act(async () => {
      vi.advanceTimersByTime(500);
      await Promise.resolve(); // Flush promises
    });

    // Should be in error state
    expect(result.current.saveStatus).toBe('error');
    expect(result.current.error).toBe('Save failed');
  }, 10000);

  it('should support manual save', async () => {
    const saveFn = vi.fn().mockResolvedValue(undefined);
    
    const { result } = renderHook(() =>
      useAutoSave(saveFn, { value: 1 }, { enabled: false })
    );

    // Manual save should work even when auto-save is disabled
    await act(async () => {
      await result.current.manualSave();
    });

    expect(saveFn).toHaveBeenCalledTimes(1);
    expect(saveFn).toHaveBeenCalledWith({ value: 1 });
  });

  it('should not save if data has not changed', async () => {
    const saveFn = vi.fn().mockResolvedValue(undefined);
    
    const { result, rerender } = renderHook(
      ({ data }) => useAutoSave(saveFn, data, { debounceMs: 500 }),
      { initialProps: { data: { value: 1 } } }
    );

    // Trigger initial save
    rerender({ data: { value: 2 } });
    
    await act(async () => {
      vi.advanceTimersByTime(500);
      await Promise.resolve(); // Flush promises
    });

    expect(saveFn).toHaveBeenCalledTimes(1);

    // Wait for status to return to idle
    await act(async () => {
      vi.advanceTimersByTime(2000);
    });

    // Re-render with same data
    rerender({ data: { value: 2 } });
    
    await act(async () => {
      vi.advanceTimersByTime(500);
      await Promise.resolve(); // Flush promises
    });

    // Should not trigger another save
    expect(saveFn).toHaveBeenCalledTimes(1);
  }, 10000);

  it('should not save when disabled', async () => {
    const saveFn = vi.fn().mockResolvedValue(undefined);
    
    const { rerender } = renderHook(
      ({ data, enabled }) => useAutoSave(saveFn, data, { enabled, debounceMs: 500 }),
      { initialProps: { data: { value: 1 }, enabled: false } }
    );

    // Trigger data change
    rerender({ data: { value: 2 }, enabled: false });
    
    act(() => {
      vi.advanceTimersByTime(500);
    });

    // Should not save when disabled
    expect(saveFn).not.toHaveBeenCalled();
  });

  it('should prevent concurrent saves', async () => {
    let resolveFirstSave;
    const saveFn = vi.fn().mockImplementation(
      () => new Promise((resolve) => {
        resolveFirstSave = resolve;
      })
    );
    
    const { result } = renderHook(() =>
      useAutoSave(saveFn, { value: 1 }, { enabled: false })
    );

    // Start first save
    const firstSave = act(async () => {
      await result.current.manualSave();
    });

    // Try second save while first is in progress
    await act(async () => {
      await result.current.manualSave();
    });

    // Should only call save once
    expect(saveFn).toHaveBeenCalledTimes(1);

    // Complete first save
    resolveFirstSave();
    await firstSave;
  });

  it('should cleanup timers on unmount', () => {
    const saveFn = vi.fn().mockResolvedValue(undefined);
    
    const { unmount, rerender } = renderHook(
      ({ data }) => useAutoSave(saveFn, data, { debounceMs: 1000 }),
      { initialProps: { data: { value: 1 } } }
    );

    // Trigger save
    rerender({ data: { value: 2 } });

    // Unmount before debounce completes
    unmount();

    // Fast-forward time
    act(() => {
      vi.advanceTimersByTime(1000);
    });

    // Should not have called save after unmount
    expect(saveFn).not.toHaveBeenCalled();
  });

  it('should handle custom debounce times', async () => {
    const saveFn = vi.fn().mockResolvedValue(undefined);
    
    const { rerender } = renderHook(
      ({ data }) => useAutoSave(saveFn, data, { debounceMs: 2000 }),
      { initialProps: { data: { value: 1 } } }
    );

    // Trigger save
    rerender({ data: { value: 2 } });

    // Should not save at 1 second
    await act(async () => {
      vi.advanceTimersByTime(1000);
    });
    expect(saveFn).not.toHaveBeenCalled();

    // Should save at 2 seconds
    await act(async () => {
      vi.advanceTimersByTime(1000);
      await Promise.resolve(); // Flush promises
    });

    expect(saveFn).toHaveBeenCalledTimes(1);
  }, 10000);
});
