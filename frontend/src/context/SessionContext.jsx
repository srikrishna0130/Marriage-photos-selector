import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from 'react';
import { sessionAPI, photoAPI, clusterAPI } from '../services/api';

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
  const [clusters, setClusters] = useState([]);
  const [currentPhotoIndex, setCurrentPhotoIndex] = useState(0);
  const [currentClusterId, setCurrentClusterId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [lastPosition, setLastPosition] = useState(null);
  const [sampledOnly, setSampledOnly] = useState(false);
  const [analysisProgress, setAnalysisProgress] = useState(null);
  
  const saveTimeoutRef = useRef(null);
  const pollIntervalRef = useRef(null);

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

  // Poll for analysis progress
  const pollAnalysisProgress = useCallback(async (sessionId) => {
    try {
      const progress = await sessionAPI.getAnalysisProgress(sessionId);
      setAnalysisProgress(progress);
      
      // If analysis is complete or error, stop polling and reload session
      if (progress.phase === 'complete' || progress.phase === 'error') {
        if (pollIntervalRef.current) {
          clearInterval(pollIntervalRef.current);
          pollIntervalRef.current = null;
        }
        
        // Reload session data if complete
        if (progress.phase === 'complete') {
          await loadSession(sessionId);
        }
      }
      
      return progress;
    } catch (err) {
      console.error('Failed to poll analysis progress:', err);
      return null;
    }
  }, []);

  // Start polling for analysis progress
  const startAnalysisPolling = useCallback((sessionId) => {
    // Clear any existing interval
    if (pollIntervalRef.current) {
      clearInterval(pollIntervalRef.current);
    }
    
    // Poll immediately
    pollAnalysisProgress(sessionId);
    
    // Then poll every 2 seconds
    pollIntervalRef.current = setInterval(() => {
      pollAnalysisProgress(sessionId);
    }, 2000);
  }, [pollAnalysisProgress]);

  // Stop polling
  const stopAnalysisPolling = useCallback(() => {
    if (pollIntervalRef.current) {
      clearInterval(pollIntervalRef.current);
      pollIntervalRef.current = null;
    }
    setAnalysisProgress(null);
  }, []);

  // Load session and its photos
  const loadSession = useCallback(async (sessionId) => {
    try {
      setLoading(true);
      setError(null);

      // Load session details
      const session = await sessionAPI.getSession(sessionId);
      setCurrentSession(session);

      // Check if session is analyzing - start polling if so
      if (session.status === 'analyzing') {
        startAnalysisPolling(sessionId);
        setLoading(false);
        return session;
      }

      // Stop any polling if it was running
      stopAnalysisPolling();

      // Load clusters for the session
      try {
        const clustersData = await clusterAPI.listClusters(sessionId);
        const clustersList = clustersData.clusters || [];
        setClusters(clustersList);
      } catch (err) {
        console.error('Failed to load clusters:', err);
        setClusters([]);
      }

      // Load photos for the session
      const photosData = await photoAPI.listPhotos(sessionId, {
        sampled_only: sampledOnly,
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

      // Update current cluster based on position
      if (photos.length > 0 && savedPosition < photos.length) {
        const currentPhoto = photos[savedPosition];
        if (currentPhoto?.cluster_id) {
          setCurrentClusterId(currentPhoto.cluster_id);
        }
      }

      return session;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  }, [loadPosition, sampledOnly, startAnalysisPolling, stopAnalysisPolling]);

  // Update current cluster when photo changes
  const updateCurrentCluster = useCallback((photoIndex) => {
    if (photos.length > 0 && photoIndex >= 0 && photoIndex < photos.length) {
      const photo = photos[photoIndex];
      if (photo?.cluster_id && photo.cluster_id !== currentClusterId) {
        setCurrentClusterId(photo.cluster_id);
      }
    }
  }, [photos, currentClusterId]);

  // Navigate to next photo
  const nextPhoto = useCallback(() => {
    setCurrentPhotoIndex((prevIndex) => {
      const newIndex = prevIndex < photos.length - 1 ? prevIndex + 1 : prevIndex;
      if (currentSession && newIndex !== prevIndex) {
        savePosition(currentSession.id, newIndex);
        updateCurrentCluster(newIndex);
      }
      return newIndex;
    });
  }, [photos.length, currentSession, savePosition, updateCurrentCluster]);

  // Navigate to previous photo
  const prevPhoto = useCallback(() => {
    setCurrentPhotoIndex((prevIndex) => {
      const newIndex = prevIndex > 0 ? prevIndex - 1 : 0;
      if (currentSession && newIndex !== prevIndex) {
        savePosition(currentSession.id, newIndex);
        updateCurrentCluster(newIndex);
      }
      return newIndex;
    });
  }, [currentSession, savePosition, updateCurrentCluster]);

  // Go to specific photo
  const goToPhoto = useCallback((index) => {
    if (index >= 0 && index < photos.length) {
      setCurrentPhotoIndex(index);
      if (currentSession) {
        savePosition(currentSession.id, index);
      }
      updateCurrentCluster(index);
    }
  }, [photos.length, currentSession, savePosition, updateCurrentCluster]);

  // Navigate to cluster
  const goToCluster = useCallback((clusterId) => {
    // Find the first photo in the cluster
    const clusterPhotoIndex = photos.findIndex(photo => photo.cluster_id === clusterId);
    if (clusterPhotoIndex !== -1) {
      goToPhoto(clusterPhotoIndex);
      setCurrentClusterId(clusterId);
    }
  }, [photos, goToPhoto]);

  // Navigate to next cluster
  const nextCluster = useCallback(() => {
    if (clusters.length === 0) return;
    
    const currentClusterIndex = clusters.findIndex(c => c.id === currentClusterId);
    if (currentClusterIndex === -1 || currentClusterIndex >= clusters.length - 1) return;
    
    const nextCluster = clusters[currentClusterIndex + 1];
    goToCluster(nextCluster.id);
  }, [clusters, currentClusterId, goToCluster]);

  // Navigate to previous cluster
  const prevCluster = useCallback(() => {
    if (clusters.length === 0) return;
    
    const currentClusterIndex = clusters.findIndex(c => c.id === currentClusterId);
    if (currentClusterIndex <= 0) return;
    
    const prevCluster = clusters[currentClusterIndex - 1];
    goToCluster(prevCluster.id);
  }, [clusters, currentClusterId, goToCluster]);

  // Update cluster name
  const updateClusterName = useCallback(async (clusterId, name) => {
    try {
      await clusterAPI.updateClusterName(clusterId, name);
      
      // Update local state
      setClusters((prevClusters) =>
        prevClusters.map((cluster) =>
          cluster.id === clusterId
            ? { ...cluster, name, display_name: name }
            : cluster
        )
      );

      return true;
    } catch (err) {
      setError(err.message);
      throw err;
    }
  }, []);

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

  // Toggle sampled filter
  const toggleSampledFilter = useCallback(async () => {
    if (!currentSession) return;
    
    const newSampledOnly = !sampledOnly;
    setSampledOnly(newSampledOnly);
    
    try {
      setLoading(true);
      
      // Reload photos with new filter
      const photosData = await photoAPI.listPhotos(currentSession.id, {
        sampled_only: newSampledOnly,
        per_page: 1000,
      });
      
      // Restore categories from localStorage if available
      const storageKey = `${STORAGE_PREFIX}session_${currentSession.id}_categories`;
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
      setCurrentPhotoIndex(0); // Reset to first photo when filter changes
      
      // Update current cluster
      if (photos.length > 0 && photos[0]?.cluster_id) {
        setCurrentClusterId(photos[0].cluster_id);
      }
    } catch (err) {
      setError(err.message);
      console.error('Failed to toggle sampled filter:', err);
    } finally {
      setLoading(false);
    }
  }, [currentSession, sampledOnly]);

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
    
    // Stop polling
    stopAnalysisPolling();

    setCurrentSession(null);
    setPhotos([]);
    setClusters([]);
    setCurrentPhotoIndex(0);
    setCurrentClusterId(null);
    setLastPosition(null);
    setError(null);
  }, [currentSession, stopAnalysisPolling]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (saveTimeoutRef.current) {
        clearTimeout(saveTimeoutRef.current);
      }
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
      }
    };
  }, []);

  // Get current photo
  const currentPhoto = photos[currentPhotoIndex] || null;

  // Get current cluster
  const currentCluster = clusters.find(c => c.id === currentClusterId) || null;

  const value = {
    // State
    currentSession,
    photos,
    clusters,
    currentPhotoIndex,
    currentPhoto,
    currentCluster,
    currentClusterId,
    lastPosition,
    loading,
    error,
    sampledOnly,
    analysisProgress,

    // Actions
    loadSession,
    clearSession,
    nextPhoto,
    prevPhoto,
    goToPhoto,
    goToCluster,
    nextCluster,
    prevCluster,
    updatePhotoCategory,
    updateClusterName,
    savePosition,
    toggleSampledFilter,
    setError,
    startAnalysisPolling,
    stopAnalysisPolling,
  };

  return (
    <SessionContext.Provider value={value}>
      {children}
    </SessionContext.Provider>
  );
};

export default SessionContext;
