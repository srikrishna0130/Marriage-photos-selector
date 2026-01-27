import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { SessionProvider, useSession } from '../../context/SessionContext';
import { sessionAPI, photoAPI } from '../../services/api';

vi.mock('../../services/api', () => ({
  sessionAPI: {
    getSession: vi.fn(),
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

    const { result } = renderHook(() => useSession(), {
      wrapper: SessionProvider,
    });

    await act(async () => {
      await result.current.loadSession('session-1');
    });

    act(() => {
      result.current.nextPhoto();
    });

    expect(localStorage.getItem('session_session-1_index')).toBe('1');
  });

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
