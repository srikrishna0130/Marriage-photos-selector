import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from 'react';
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
  const [photos, setPhotos] = useState([]);
  const [currentPhotoIndex, setCurrentPhotoIndex] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [lastPosition, setLastPosition] = useState(null);
  
  const saveTimeoutRef = useRef(null);

  // Save position to backend and localStorage
  const savePosition = useCallback(async (sessionId, photoIndex) => {
    if (!sessionId || photoIndex === undefined) return;

    try {
      // Save to localStorage for offline persistence
      const storageKey = `${STORAGE_PREFIX}session_${sessionId}_position`;
      const positionData = {
        photoIndex,
        timestamp: new Date().toISOString(),
      };
      localStorage.setItem(storageKey, JSON.stringify(positionData));

      // Debounce backend API call to avoid excessive requests
      if (saveTimeoutRef.current) {
        clearTimeout(saveTimeoutRef.current);
      }

      saveTimeoutRef.current = setTimeout(async () => {
        try {
          await sessionAPI.updatePosition(sessionId, photoIndex);
          setLastPosition(photoIndex);
        } catch (err) {
          console.error('Failed to save position to backend:', err);
          // Don't throw - localStorage is already updated
        }
      }, 1000); // 1 second debounce
    } catch (err) {
      console.error('Failed to save position:', err);
    }
  }, []);

  // Load position from localStorage and backend
  const loadPosition = useCallback(async (sessionId) => {
    try {
      // First, check localStorage for immediate restoration
      const storageKey = `${STORAGE_PREFIX}session_${sessionId}_position`;
      const savedPosition = localStorage.getItem(storageKey);
      
      if (savedPosition) {
        const positionData = JSON.parse(savedPosition);
        return positionData.photoIndex;
      }

      // Fallback to backend if localStorage is empty
      const session = await sessionAPI.getSession(sessionId);
      return session.last_position || 0;
    } catch (err) {
      console.error('Failed to load position:', err);
      return 0;
    }
  }, []);

  // Load session and its photos
  const loadSession = useCallback(async (sessionId) => {
    try {
      setLoading(true);
      setError(null);

      // Load session details
      const session = await sessionAPI.getSession(sessionId);
      setCurrentSession(session);

      // Load photos for the session
      const photosData = await photoAPI.listPhotos(sessionId, {
        sampled_only: false,
        per_page: 1000,
      });
      
      // Restore categories from localStorage if available
      const storageKey = `${STORAGE_PREFIX}session_${sessionId}_categories`;
      const savedCategories = JSON.parse(localStorage.getItem(storageKey) || '{}');
      
      // Merge localStorage categories with backend data
      const photos = (photosData.photos || []).map(photo => {
        const localCategory = savedCategories[photo.id];
        if (localCategory) {
          return {
            ...photo,
            selection: {
              ...photo.selection,
              category: localCategory.category,
              is_reviewed: true,
            }
          };
        }
        return photo;
      });
      
      setPhotos(photos);
      
      // Restore last position
      const savedPosition = await loadPosition(sessionId);
      setCurrentPhotoIndex(savedPosition);
      setLastPosition(savedPosition);

      return session;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  }, [loadPosition]);

  // Navigate to next photo
  const nextPhoto = useCallback(() => {
    setCurrentPhotoIndex((prevIndex) => {
      const newIndex = prevIndex < photos.length - 1 ? prevIndex + 1 : prevIndex;
      if (currentSession && newIndex !== prevIndex) {
        savePosition(currentSession.id, newIndex);
      }
      return newIndex;
    });
  }, [photos.length, currentSession, savePosition]);

  // Navigate to previous photo
  const prevPhoto = useCallback(() => {
    setCurrentPhotoIndex((prevIndex) => {
      const newIndex = prevIndex > 0 ? prevIndex - 1 : 0;
      if (currentSession && newIndex !== prevIndex) {
        savePosition(currentSession.id, newIndex);
      }
      return newIndex;
    });
  }, [currentSession, savePosition]);

  // Go to specific photo
  const goToPhoto = useCallback((index) => {
    if (index >= 0 && index < photos.length) {
      setCurrentPhotoIndex(index);
      if (currentSession) {
        savePosition(currentSession.id, index);
      }
    }
  }, [photos.length, currentSession, savePosition]);

  // Update photo category
  const updatePhotoCategory = useCallback(async (photoId, category) => {
    try {
      // Save to localStorage first for offline backup
      if (currentSession) {
        const storageKey = `${STORAGE_PREFIX}session_${currentSession.id}_categories`;
        const existingCategories = JSON.parse(localStorage.getItem(storageKey) || '{}');
        existingCategories[photoId] = {
          category,
          timestamp: new Date().toISOString(),
        };
        localStorage.setItem(storageKey, JSON.stringify(existingCategories));
      }

      // Update backend
      await photoAPI.updateCategory(photoId, category);

      // Update local state
      setPhotos((prevPhotos) =>
        prevPhotos.map((photo) =>
          photo.id === photoId
            ? {
                ...photo,
                selection: {
                  ...photo.selection,
                  category,
                  is_reviewed: true,
                },
              }
            : photo
        )
      );

      return true;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  }, [currentSession]);

  // Clear session
  const clearSession = useCallback(() => {
    // Clear localStorage for completed session
    if (currentSession) {
      const positionKey = `${STORAGE_PREFIX}session_${currentSession.id}_position`;
      const categoriesKey = `${STORAGE_PREFIX}session_${currentSession.id}_categories`;
      localStorage.removeItem(positionKey);
      localStorage.removeItem(categoriesKey);
    }
    
    // Clear any pending save operations
    if (saveTimeoutRef.current) {
      clearTimeout(saveTimeoutRef.current);
    }

    setCurrentSession(null);
    setPhotos([]);
    setCurrentPhotoIndex(0);
    setLastPosition(null);
    setError(null);
  }, [currentSession]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (saveTimeoutRef.current) {
        clearTimeout(saveTimeoutRef.current);
      }
    };
  }, []);

  // Get current photo
  const currentPhoto = photos[currentPhotoIndex] || null;

  const value = {
    // State
    currentSession,
    photos,
    currentPhotoIndex,
    currentPhoto,
    lastPosition,
    loading,
    error,

    // Actions
    loadSession,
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
