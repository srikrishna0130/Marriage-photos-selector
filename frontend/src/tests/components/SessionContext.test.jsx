import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { SessionProvider, useSession } from '../../context/SessionContext';
import { sessionAPI, photoAPI } from '../../services/api';

vi.mock('../../services/api', () => ({
  sessionAPI: {
    getSession: vi.fn(),
    updatePosition: vi.fn(),
  },
  photoAPI: {
    listPhotos: vi.fn(),
    updateCategory: vi.fn(),
  },
}));

describe('SessionContext', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('initializes with null session', () => {
    const { result } = renderHook(() => useSession(), {
      wrapper: SessionProvider,
    });

    expect(result.current.currentSession).toBeNull();
    expect(result.current.photos).toEqual([]);
    expect(result.current.currentPhotoIndex).toBe(0);
  });

  it('loads session and photos', async () => {
    const mockSession = { id: '1', name: 'Test Session' };
    const mockPhotos = [
      { id: 'p1', filename: 'IMG_001.JPG' },
      { id: 'p2', filename: 'IMG_002.JPG' },
    ];

    sessionAPI.getSession.mockResolvedValue(mockSession);
    photoAPI.listPhotos.mockResolvedValue({ photos: mockPhotos });

    const { result } = renderHook(() => useSession(), {
      wrapper: SessionProvider,
    });

    await act(async () => {
      await result.current.loadSession('1');
    });

    expect(result.current.currentSession).toEqual(mockSession);
    expect(result.current.photos).toEqual(mockPhotos);
  });

  it('navigates to next photo', async () => {
    const mockPhotos = [
      { id: 'p1', filename: 'IMG_001.JPG' },
      { id: 'p2', filename: 'IMG_002.JPG' },
    ];

    sessionAPI.getSession.mockResolvedValue({ id: '1' });
    photoAPI.listPhotos.mockResolvedValue({ photos: mockPhotos });

    const { result } = renderHook(() => useSession(), {
      wrapper: SessionProvider,
    });

    await act(async () => {
      await result.current.loadSession('1');
    });

    act(() => {
      result.current.nextPhoto();
    });

    expect(result.current.currentPhotoIndex).toBe(1);
  });

  it('navigates to previous photo', async () => {
    const mockPhotos = [
      { id: 'p1', filename: 'IMG_001.JPG' },
      { id: 'p2', filename: 'IMG_002.JPG' },
    ];

    sessionAPI.getSession.mockResolvedValue({ id: '1' });
    photoAPI.listPhotos.mockResolvedValue({ photos: mockPhotos });

    const { result } = renderHook(() => useSession(), {
      wrapper: SessionProvider,
    });

    await act(async () => {
      await result.current.loadSession('1');
    });

    act(() => {
      result.current.nextPhoto();
      result.current.prevPhoto();
    });

    expect(result.current.currentPhotoIndex).toBe(0);
  });

  it('updates photo category', async () => {
    const mockPhotos = [
      { id: 'p1', filename: 'IMG_001.JPG', selection: { category: null } },
    ];

    sessionAPI.getSession.mockResolvedValue({ id: '1' });
    photoAPI.listPhotos.mockResolvedValue({ photos: mockPhotos });
    photoAPI.updateCategory.mockResolvedValue({ success: true });

    const { result } = renderHook(() => useSession(), {
      wrapper: SessionProvider,
    });

    await act(async () => {
      await result.current.loadSession('1');
    });

    await act(async () => {
      await result.current.updatePhotoCategory('p1', 'KEEP');
    });

    expect(result.current.photos[0].selection.category).toBe('KEEP');
    expect(result.current.photos[0].selection.is_reviewed).toBe(true);
  });

  it('saves photo index to localStorage', async () => {
    const mockPhotos = [
      { id: 'p1', filename: 'IMG_001.JPG' },
      { id: 'p2', filename: 'IMG_002.JPG' },
    ];

    sessionAPI.getSession.mockResolvedValue({ id: 'session-1' });
    photoAPI.listPhotos.mockResolvedValue({ photos: mockPhotos });
    sessionAPI.updatePosition.mockResolvedValue({ success: true });

    const { result } = renderHook(() => useSession(), {
      wrapper: SessionProvider,
    });

    await act(async () => {
      await result.current.loadSession('session-1');
    });

    act(() => {
      result.current.nextPhoto();
    });

    // Check localStorage was updated with new format
    const savedPosition = JSON.parse(
      localStorage.getItem('wedding_photo_selector_session_session-1_position')
    );
    expect(savedPosition.photoIndex).toBe(1);
    expect(savedPosition.timestamp).toBeDefined();
  });

  it('restores position from localStorage on load', async () => {
    const mockPhotos = [
      { id: 'p1', filename: 'IMG_001.JPG' },
      { id: 'p2', filename: 'IMG_002.JPG' },
      { id: 'p3', filename: 'IMG_003.JPG' },
    ];

    // Pre-populate localStorage
    localStorage.setItem(
      'wedding_photo_selector_session_session-1_position',
      JSON.stringify({
        photoIndex: 2,
        timestamp: new Date().toISOString(),
      })
    );

    sessionAPI.getSession.mockResolvedValue({ id: 'session-1', last_position: 1 });
    photoAPI.listPhotos.mockResolvedValue({ photos: mockPhotos });

    const { result } = renderHook(() => useSession(), {
      wrapper: SessionProvider,
    });

    await act(async () => {
      await result.current.loadSession('session-1');
    });

    // Should restore from localStorage (takes precedence over backend)
    expect(result.current.currentPhotoIndex).toBe(2);
  });

  it('debounces position updates to backend', async () => {
    const mockPhotos = [
      { id: 'p1', filename: 'IMG_001.JPG' },
      { id: 'p2', filename: 'IMG_002.JPG' },
      { id: 'p3', filename: 'IMG_003.JPG' },
    ];

    sessionAPI.getSession.mockResolvedValue({ id: 'session-1' });
    photoAPI.listPhotos.mockResolvedValue({ photos: mockPhotos });
    sessionAPI.updatePosition.mockResolvedValue({ success: true });

    const { result } = renderHook(() => useSession(), {
      wrapper: SessionProvider,
    });

    await act(async () => {
      await result.current.loadSession('session-1');
    });

    // Navigate multiple times quickly
    act(() => {
      result.current.nextPhoto();
      result.current.nextPhoto();
    });

    // API should not be called yet
    expect(sessionAPI.updatePosition).not.toHaveBeenCalled();

    // Fast-forward past debounce time
    await act(async () => {
      vi.advanceTimersByTime(1000);
      await Promise.resolve();
    });

    // Now API should be called once with latest position
    expect(sessionAPI.updatePosition).toHaveBeenCalledTimes(1);
    expect(sessionAPI.updatePosition).toHaveBeenCalledWith('session-1', 2);
  }, 10000);

  it('clears localStorage on session clear', async () => {
    const mockPhotos = [
      { id: 'p1', filename: 'IMG_001.JPG' },
      { id: 'p2', filename: 'IMG_002.JPG' },
    ];

    sessionAPI.getSession.mockResolvedValue({ id: 'session-1' });
    photoAPI.listPhotos.mockResolvedValue({ photos: mockPhotos });
    sessionAPI.updatePosition.mockResolvedValue({ success: true });

    const { result } = renderHook(() => useSession(), {
      wrapper: SessionProvider,
    });

    await act(async () => {
      await result.current.loadSession('session-1');
    });

    act(() => {
      result.current.nextPhoto();
    });

    // Wait a tick for localStorage to be updated synchronously
    await act(async () => {
      await Promise.resolve();
    });

    // Verify localStorage has data
    expect(
      localStorage.getItem('wedding_photo_selector_session_session-1_position')
    ).toBeTruthy();

    // Clear session
    act(() => {
      result.current.clearSession();
    });

    // Verify localStorage was cleared
    expect(
      localStorage.getItem('wedding_photo_selector_session_session-1_position')
    ).toBeNull();
  });

  it('handles position save errors gracefully', async () => {
    const mockPhotos = [
      { id: 'p1', filename: 'IMG_001.JPG' },
      { id: 'p2', filename: 'IMG_002.JPG' },
    ];

    sessionAPI.getSession.mockResolvedValue({ id: 'session-1' });
    photoAPI.listPhotos.mockResolvedValue({ photos: mockPhotos });
    sessionAPI.updatePosition.mockRejectedValue(new Error('Network error'));

    const consoleErrorSpy = vi.spyOn(console, 'error').mockImplementation(() => {});

    const { result } = renderHook(() => useSession(), {
      wrapper: SessionProvider,
    });

    await act(async () => {
      await result.current.loadSession('session-1');
    });

    act(() => {
      result.current.nextPhoto();
    });

    // Wait for localStorage to be updated (synchronous)
    await act(async () => {
      await Promise.resolve();
    });

    // Fast-forward past debounce for backend save
    await act(async () => {
      vi.advanceTimersByTime(1000);
      await Promise.resolve();
    });

    // Should have logged error but not thrown
    expect(consoleErrorSpy).toHaveBeenCalled();

    // localStorage should still be updated despite backend error
    const savedPosition = JSON.parse(
      localStorage.getItem('wedding_photo_selector_session_session-1_position')
    );
    expect(savedPosition.photoIndex).toBe(1);

    consoleErrorSpy.mockRestore();
  }, 10000);

  it('exposes lastPosition state', async () => {
    const mockPhotos = [
      { id: 'p1', filename: 'IMG_001.JPG' },
      { id: 'p2', filename: 'IMG_002.JPG' },
    ];

    sessionAPI.getSession.mockResolvedValue({ id: 'session-1', last_position: 0 });
    photoAPI.listPhotos.mockResolvedValue({ photos: mockPhotos });
    sessionAPI.updatePosition.mockResolvedValue({ success: true });

    const { result } = renderHook(() => useSession(), {
      wrapper: SessionProvider,
    });

    await act(async () => {
      await result.current.loadSession('session-1');
    });

    expect(result.current.lastPosition).toBe(0);

    act(() => {
      result.current.nextPhoto();
    });

    // Fast-forward past debounce
    await act(async () => {
      vi.advanceTimersByTime(1000);
      await Promise.resolve();
    });

    expect(result.current.lastPosition).toBe(1);
  }, 10000);

  it('clears session', async () => {
    sessionAPI.getSession.mockResolvedValue({ id: '1' });
    photoAPI.listPhotos.mockResolvedValue({ photos: [] });

    const { result } = renderHook(() => useSession(), {
      wrapper: SessionProvider,
    });

    await act(async () => {
      await result.current.loadSession('1');
    });

    act(() => {
      result.current.clearSession();
    });

    expect(result.current.currentSession).toBeNull();
    expect(result.current.photos).toEqual([]);
    expect(result.current.currentPhotoIndex).toBe(0);
  });
});
