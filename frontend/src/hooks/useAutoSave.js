import { useState, useEffect, useRef, useCallback } from 'react';

/**
 * useAutoSave - Hook for auto-saving data with debouncing
 * 
 * @param {Function} saveFn - Async function to call for saving
 * @param {any} data - Data to save
 * @param {Object} options - Configuration options
 * @param {number} options.debounceMs - Debounce delay in milliseconds (default: 1500)
 * @param {boolean} options.enabled - Whether auto-save is enabled (default: true)
 * 
 * @returns {Object} { saveStatus, manualSave, error }
 */
export const useAutoSave = (saveFn, data, options = {}) => {
  const {
    debounceMs = 2000,
    enabled = true,
  } = options;

  const [saveStatus, setSaveStatus] = useState('idle'); // idle, saving, saved, error
  const [error, setError] = useState(null);
  
  const timeoutRef = useRef(null);
  const saveInProgressRef = useRef(false);
  const lastSavedDataRef = useRef(null);
  const isMountedRef = useRef(true);

  // Manual save function
  const manualSave = useCallback(async () => {
    if (!saveFn || saveInProgressRef.current) return;

    try {
      setSaveStatus('saving');
      setError(null);
      saveInProgressRef.current = true;

      await saveFn(data);

      if (isMountedRef.current) {
        lastSavedDataRef.current = data;
        setSaveStatus('saved');
        
        // Auto-hide "saved" status after 2 seconds
        setTimeout(() => {
          if (isMountedRef.current) {
            setSaveStatus('idle');
          }
        }, 2000);
      }
    } catch (err) {
      if (isMountedRef.current) {
        console.error('Auto-save error:', err);
        setError(err.message || 'Failed to save');
        setSaveStatus('error');
      }
    } finally {
      saveInProgressRef.current = false;
    }
  }, [saveFn, data]);

  // Auto-save with debouncing
  useEffect(() => {
    if (!enabled || !saveFn || !data) return;

    // Check if data has actually changed
    if (JSON.stringify(data) === JSON.stringify(lastSavedDataRef.current)) {
      return;
    }

    // Clear existing timeout
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }

    // Set new timeout for debounced save
    timeoutRef.current = setTimeout(() => {
      manualSave();
    }, debounceMs);

    // Cleanup
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, [data, enabled, saveFn, debounceMs, manualSave]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      isMountedRef.current = false;
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, []);

  return {
    saveStatus,
    manualSave,
    error,
  };
};

export default useAutoSave;
