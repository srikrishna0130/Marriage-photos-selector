import React, {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
  useRef,
} from 'react';
import { sessionAPI, photoAPI } from '../services/api';

const SessionContext = createContext(null);

const STORAGE_PREFIX = 'wedding_photo_selector_';

export const useSession = () => {
  const context = useContext(SessionContext);
  if (!context) {
    throw new Error('useSession must be used within a SessionProvider');
  }
  return context;
};

export const SessionProvider = ({ children }) => {
  const [currentSession, setCurrentSession] = useState(null);
  const [folders, setFolders] = useState([]);
  const [currentFolder, setCurrentFolder] = useState(null);
  const [photos, setPhotos] = useState([]);
  const [currentPhotoIndex, setCurrentPhotoIndex] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const saveTimeoutRef = useRef(null);

  const savePosition = useCallback(async (sessionId, photoIndex) => {
    if (!sessionId || photoIndex === undefined) return;
    try {
      const storageKey = `${STORAGE_PREFIX}session_${sessionId}_position`;
      localStorage.setItem(
        storageKey,
        JSON.stringify({ photoIndex, timestamp: new Date().toISOString() })
      );

      if (saveTimeoutRef.current) clearTimeout(saveTimeoutRef.current);
      saveTimeoutRef.current = setTimeout(async () => {
        try {
          await sessionAPI.updatePosition(sessionId, photoIndex);
        } catch (err) {
          console.error('Failed to save position to backend:', err);
        }
      }, 1000);
    } catch (err) {
      console.error('Failed to save position:', err);
    }
  }, []);

  const loadFolders = useCallback(async (sessionId) => {
    const data = await sessionAPI.listFolders(sessionId);
    setFolders(data.folders || []);
    return data;
  }, []);

  const loadSession = useCallback(async (sessionId) => {
    try {
      setLoading(true);
      setError(null);
      const session = await sessionAPI.getSession(sessionId);
      setCurrentSession(session);
      setCurrentFolder(null);
      setPhotos([]);
      setCurrentPhotoIndex(0);
      await loadFolders(sessionId);
      return session;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  }, [loadFolders]);

  const openFolder = useCallback(async (folder) => {
    if (!currentSession) return;
    try {
      setLoading(true);
      setError(null);

      const photosData = await photoAPI.listPhotos(currentSession.id, {
        folder: folder.key,
        per_page: 5000,
      });

      // Merge any locally-cached categories
      const storageKey = `${STORAGE_PREFIX}session_${currentSession.id}_categories`;
      const savedCategories = JSON.parse(localStorage.getItem(storageKey) || '{}');
      const merged = (photosData.photos || []).map((photo) => {
        const local = savedCategories[photo.id];
        if (local) {
          return {
            ...photo,
            selection: {
              ...photo.selection,
              category: local.category,
              is_reviewed: true,
            },
          };
        }
        return photo;
      });

      setPhotos(merged);
      setCurrentFolder(folder);
      setCurrentPhotoIndex(0);
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  }, [currentSession]);

  const closeFolder = useCallback(async () => {
    setPhotos([]);
    setCurrentPhotoIndex(0);
    setCurrentFolder(null);
    if (currentSession) {
      // Refresh folder progress so any tagging done is reflected.
      try {
        await loadFolders(currentSession.id);
      } catch (err) {
        console.error('Failed to refresh folder progress:', err);
      }
    }
  }, [currentSession, loadFolders]);

  const nextPhoto = useCallback(() => {
    setCurrentPhotoIndex((prev) => {
      const next = prev < photos.length - 1 ? prev + 1 : prev;
      if (currentSession && next !== prev) savePosition(currentSession.id, next);
      return next;
    });
  }, [photos.length, currentSession, savePosition]);

  const prevPhoto = useCallback(() => {
    setCurrentPhotoIndex((prev) => {
      const next = prev > 0 ? prev - 1 : 0;
      if (currentSession && next !== prev) savePosition(currentSession.id, next);
      return next;
    });
  }, [currentSession, savePosition]);

  const goToPhoto = useCallback((index) => {
    if (index >= 0 && index < photos.length) {
      setCurrentPhotoIndex(index);
      if (currentSession) savePosition(currentSession.id, index);
    }
  }, [photos.length, currentSession, savePosition]);

  const updatePhotoCategory = useCallback(async (photoId, category) => {
    try {
      if (currentSession) {
        const storageKey = `${STORAGE_PREFIX}session_${currentSession.id}_categories`;
        const existing = JSON.parse(localStorage.getItem(storageKey) || '{}');
        existing[photoId] = { category, timestamp: new Date().toISOString() };
        localStorage.setItem(storageKey, JSON.stringify(existing));
      }

      await photoAPI.updateCategory(photoId, category);

      setPhotos((prev) =>
        prev.map((p) =>
          p.id === photoId
            ? {
                ...p,
                selection: {
                  ...p.selection,
                  category,
                  is_reviewed: true,
                },
              }
            : p
        )
      );

      // Optimistically bump the current folder's progress so the home page
      // reflects the change when the user returns.
      if (currentFolder) {
        setFolders((prev) =>
          prev.map((f) =>
            f.key === currentFolder.key
              ? {
                  ...f,
                  reviewed: Math.min(f.total, (f.reviewed || 0) + (category ? 1 : 0)),
                }
              : f
          )
        );
      }

      return true;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  }, [currentSession, currentFolder]);

  const clearSession = useCallback(() => {
    if (saveTimeoutRef.current) clearTimeout(saveTimeoutRef.current);
    setCurrentSession(null);
    setFolders([]);
    setCurrentFolder(null);
    setPhotos([]);
    setCurrentPhotoIndex(0);
    setError(null);
  }, []);

  useEffect(() => {
    return () => {
      if (saveTimeoutRef.current) clearTimeout(saveTimeoutRef.current);
    };
  }, []);

  const currentPhoto = photos[currentPhotoIndex] || null;

  const value = {
    // State
    currentSession,
    folders,
    currentFolder,
    photos,
    currentPhotoIndex,
    currentPhoto,
    loading,
    error,

    // Actions
    loadSession,
    loadFolders,
    openFolder,
    closeFolder,
    clearSession,
    nextPhoto,
    prevPhoto,
    goToPhoto,
    updatePhotoCategory,
    savePosition,
    setError,
  };

  return (
    <SessionContext.Provider value={value}>
      {children}
    </SessionContext.Provider>
  );
};

export default SessionContext;
