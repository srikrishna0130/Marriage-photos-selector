import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { sessionAPI, photoAPI } from '../services/api';

const SessionContext = createContext(null);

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
      setPhotos(photosData.photos || []);
      
      // Restore last viewed photo index
      const savedIndex = localStorage.getItem(`session_${sessionId}_index`);
      setCurrentPhotoIndex(savedIndex ? parseInt(savedIndex, 10) : 0);

      return session;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  }, []);

  // Navigate to next photo
  const nextPhoto = useCallback(() => {
    setCurrentPhotoIndex((prevIndex) => {
      const newIndex = prevIndex < photos.length - 1 ? prevIndex + 1 : prevIndex;
      if (currentSession) {
        localStorage.setItem(`session_${currentSession.id}_index`, newIndex.toString());
      }
      return newIndex;
    });
  }, [photos.length, currentSession]);

  // Navigate to previous photo
  const prevPhoto = useCallback(() => {
    setCurrentPhotoIndex((prevIndex) => {
      const newIndex = prevIndex > 0 ? prevIndex - 1 : 0;
      if (currentSession) {
        localStorage.setItem(`session_${currentSession.id}_index`, newIndex.toString());
      }
      return newIndex;
    });
  }, [currentSession]);

  // Go to specific photo
  const goToPhoto = useCallback((index) => {
    if (index >= 0 && index < photos.length) {
      setCurrentPhotoIndex(index);
      if (currentSession) {
        localStorage.setItem(`session_${currentSession.id}_index`, index.toString());
      }
    }
  }, [photos.length, currentSession]);

  // Update photo category
  const updatePhotoCategory = useCallback(async (photoId, category) => {
    try {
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
  }, []);

  // Clear session
  const clearSession = useCallback(() => {
    setCurrentSession(null);
    setPhotos([]);
    setCurrentPhotoIndex(0);
    setError(null);
  }, []);

  // Get current photo
  const currentPhoto = photos[currentPhotoIndex] || null;

  const value = {
    // State
    currentSession,
    photos,
    currentPhotoIndex,
    currentPhoto,
    loading,
    error,

    // Actions
    loadSession,
    clearSession,
    nextPhoto,
    prevPhoto,
    goToPhoto,
    updatePhotoCategory,
    setError,
  };

  return (
    <SessionContext.Provider value={value}>
      {children}
    </SessionContext.Provider>
  );
};

export default SessionContext;
