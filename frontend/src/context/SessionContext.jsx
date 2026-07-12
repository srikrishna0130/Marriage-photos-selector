import React, {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
  useRef,
} from 'react';
import { sessionAPI, photoAPI, serializeFilterValue } from '../services/api';

const SessionContext = createContext(null);

const STORAGE_PREFIX = 'wedding_photo_selector_';
// Filters are multi-select: each dimension holds a list of values combined
// with OR (e.g. decision ['YES','MAYBE'] means "Yes OR Maybe"). An empty
// list means "no filter on this dimension".
const DEFAULT_FILTER = { decision: [], side: [] };
const VALID_DECISIONS = new Set(['YES', 'NO', 'MAYBE', 'UNTAGGED']);
const VALID_SIDES = new Set(['BRIDE', 'GROOM', 'COMMON', 'UNSIDED']);

// Coerce a stored/legacy filter value (scalar, null, or array) into a
// de-duplicated array, keeping only values valid for that dimension.
const toFilterList = (value, valid) => {
  const raw = Array.isArray(value) ? value : value == null || value === '' ? [] : [value];
  const out = [];
  for (const item of raw) {
    if (valid.has(item) && !out.includes(item)) out.push(item);
  }
  return out;
};

const normalizeFilter = (value = {}) => ({
  decision: toFilterList(value.decision, VALID_DECISIONS),
  side: toFilterList(value.side, VALID_SIDES),
});

const getFilterStorageKey = (sessionId) =>
  `${STORAGE_PREFIX}session_${sessionId}_filter`;

const readStoredFilter = (sessionId) => {
  if (!sessionId || typeof localStorage === 'undefined') return DEFAULT_FILTER;
  try {
    const raw = localStorage.getItem(getFilterStorageKey(sessionId));
    return raw ? normalizeFilter(JSON.parse(raw)) : DEFAULT_FILTER;
  } catch (err) {
    console.error('Failed to restore filter:', err);
    return DEFAULT_FILTER;
  }
};

const addFilterParams = (params, activeFilter) => {
  const normalized = normalizeFilter(activeFilter);
  const decision = serializeFilterValue(normalized.decision);
  const side = serializeFilterValue(normalized.side);
  return {
    ...params,
    ...(decision ? { decision } : {}),
    ...(side ? { side } : {}),
  };
};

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
  const [folderSummary, setFolderSummary] = useState(null);
  const [currentFolder, setCurrentFolder] = useState(null);
  const [photos, setPhotos] = useState([]);
  const [currentPhotoIndex, setCurrentPhotoIndex] = useState(0);
  const [filter, setFilterState] = useState(DEFAULT_FILTER);
  const [loading, setLoading] = useState(false);
  // ``refreshing`` is for in-place updates (filter chip click, post-tag folder
  // refresh) that should NOT swap the screen for a full-page spinner the way
  // ``loading`` does. The FolderBrowser stays mounted; we just refetch.
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState(null);

  const saveTimeoutRef = useRef(null);
  const filterRef = useRef(DEFAULT_FILTER);
  // Last photo viewed per (session, folder) — used to restore the user's
  // position when they reopen a folder. Stored as photoId rather than
  // index so it survives filter changes / list reorderings.
  const folderPositionsRef = useRef({});
  // Mirror state into refs so savePosition (a useCallback with no deps on
  // photos / currentFolder) can read the current values without going
  // stale on every navigation.
  const photosRef = useRef([]);
  const currentFolderRef = useRef(null);
  const currentSessionRef = useRef(null);

  const applyFilterState = useCallback((nextFilter) => {
    const normalized = normalizeFilter(nextFilter);
    filterRef.current = normalized;
    setFilterState(normalized);
    return normalized;
  }, []);

  // ----- Per-folder position persistence -----------------------------------
  // The user's spec: "when I open the folder it should open from the last
  // seen photo". Backend's sessions.last_position is per-session only; we
  // need per-folder, so we cache a {folderKey -> photoId} map in
  // localStorage. photoId beats index because indexes are unstable under
  // filter changes.

  const positionsStorageKey = useCallback(
    (sessionId) => `${STORAGE_PREFIX}session_${sessionId}_folder_positions`,
    [],
  );

  const readFolderPositions = useCallback((sessionId) => {
    if (!sessionId) return {};
    try {
      const raw = localStorage.getItem(positionsStorageKey(sessionId));
      const parsed = raw ? JSON.parse(raw) : {};
      return parsed && typeof parsed === 'object' ? parsed : {};
    } catch (err) {
      console.error('Failed to read folder positions:', err);
      return {};
    }
  }, [positionsStorageKey]);

  const writeFolderPosition = useCallback((sessionId, folderKey, photoId) => {
    if (!sessionId || !folderKey) return;
    const map = { ...folderPositionsRef.current };
    if (photoId == null) {
      delete map[folderKey];
    } else {
      map[folderKey] = photoId;
    }
    folderPositionsRef.current = map;
    try {
      localStorage.setItem(positionsStorageKey(sessionId), JSON.stringify(map));
    } catch (err) {
      console.error('Failed to persist folder position:', err);
    }
  }, [positionsStorageKey]);

  const savePosition = useCallback(async (sessionId, photoIndex) => {
    if (!sessionId || photoIndex === undefined) return;
    try {
      // Per-folder map by photo ID (the bit the user actually feels).
      const folder = currentFolderRef.current;
      const list = photosRef.current;
      const photo = list?.[photoIndex];
      if (folder?.key && photo?.id) {
        writeFolderPosition(sessionId, folder.key, photo.id);
      }

      // Legacy per-session index, kept so the backend's last_position still
      // reflects something sensible (and existing tests/integrations work).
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
  }, [writeFolderPosition]);

  // Keep refs in sync with state so callbacks defined once can read the
  // latest values without rebuilding their dependency list every render.
  useEffect(() => { photosRef.current = photos; }, [photos]);
  useEffect(() => { currentFolderRef.current = currentFolder; }, [currentFolder]);
  useEffect(() => { currentSessionRef.current = currentSession; }, [currentSession]);

  const loadFolders = useCallback(async (
    sessionId,
    activeFilter = filterRef.current,
    options = {}
  ) => {
    const data = await sessionAPI.listFolders(sessionId, activeFilter, options);
    setFolders(data.folders || []);
    setFolderSummary(data.summary || data.filter_summary || null);
    return data;
  }, []);

  const loadPhotosForFolder = useCallback(async (
    sessionId,
    folder,
    activeFilter = filterRef.current
  ) => {
    const params = addFilterParams({ per_page: 5000 }, activeFilter);

    if (!folder?.isAllPhotos) {
      if (folder?.virtual) {
        if (folder.category) params.category = folder.category;
      } else if (folder?.key !== undefined && folder?.key !== null) {
        params.folder = folder.key;
      }
    }

    const photosData = await photoAPI.listPhotos(sessionId, params);

    // Merge any locally-cached categories
    const storageKey = `${STORAGE_PREFIX}session_${sessionId}_categories`;
    let savedCategories = {};
    try {
      savedCategories = JSON.parse(localStorage.getItem(storageKey) || '{}');
    } catch (err) {
      console.error('Failed to read cached categories:', err);
    }

    return (photosData.photos || []).map((photo) => {
      const local = savedCategories[photo.id];
      if (local) {
        // Support both old shape (just a string) and new shape ({category, side}).
        const localCat = typeof local === 'object' ? local.category : local;
        const localSide = typeof local === 'object' ? local.side : null;
        return {
          ...photo,
          selection: {
            ...photo.selection,
            category: localCat ?? photo.selection?.category ?? null,
            side: localSide ?? photo.selection?.side ?? null,
            is_reviewed:
              (localCat ?? photo.selection?.category) != null ||
              (localSide ?? photo.selection?.side) != null,
          },
        };
      }
      return photo;
    });
  }, []);

  const loadSession = useCallback(async (sessionId) => {
    try {
      setLoading(true);
      setError(null);
      const session = await sessionAPI.getSession(sessionId);
      const restoredFilter = readStoredFilter(sessionId);
      applyFilterState(restoredFilter);
      folderPositionsRef.current = readFolderPositions(sessionId);
      setCurrentSession(session);
      setCurrentFolder(null);
      setPhotos([]);
      setCurrentPhotoIndex(0);
      await loadFolders(sessionId, restoredFilter, { sync: true });
      return session;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  }, [applyFilterState, loadFolders, readFolderPositions]);

  // Find the index of a previously-seen photo ID in a freshly-loaded list.
  // Returns 0 when the photo isn't present anymore (e.g. filter changed,
  // photo deleted).
  const resolveRestoreIndex = (photos, savedPhotoId) => {
    if (!savedPhotoId || !photos?.length) return 0;
    const idx = photos.findIndex((p) => p.id === savedPhotoId);
    return idx >= 0 ? idx : 0;
  };

  const openFolder = useCallback(async (folder) => {
    if (!currentSession) return;
    try {
      setLoading(true);
      setError(null);

      const merged = await loadPhotosForFolder(
        currentSession.id,
        folder,
        filterRef.current
      );

      setPhotos(merged);
      setCurrentFolder(folder);
      const savedPhotoId = folderPositionsRef.current[folder?.key];
      setCurrentPhotoIndex(resolveRestoreIndex(merged, savedPhotoId));
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  }, [currentSession, loadPhotosForFolder]);

  const openAllPhotos = useCallback(async () => {
    if (!currentSession) return;
    const allPhotosFolder = {
      key: '__ALL__',
      name: 'All photos',
      isAllPhotos: true,
    };

    try {
      setLoading(true);
      setError(null);

      const merged = await loadPhotosForFolder(
        currentSession.id,
        allPhotosFolder,
        filterRef.current
      );

      setPhotos(merged);
      setCurrentFolder(allPhotosFolder);
      const savedPhotoId = folderPositionsRef.current['__ALL__'];
      setCurrentPhotoIndex(resolveRestoreIndex(merged, savedPhotoId));
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  }, [currentSession, loadPhotosForFolder]);

  const closeFolder = useCallback(async () => {
    setPhotos([]);
    setCurrentPhotoIndex(0);
    setCurrentFolder(null);
    if (currentSession) {
      // Refresh folder progress so any tagging done is reflected.
      try {
        await loadFolders(currentSession.id, filterRef.current, { sync: true });
      } catch (err) {
        console.error('Failed to refresh folder progress:', err);
      }
    }
  }, [currentSession, loadFolders]);

  const setFilter = useCallback(async (partial) => {
    const nextFilter = applyFilterState({ ...filterRef.current, ...partial });
    if (!currentSession) return nextFilter;

    try {
      // NOTE: use ``refreshing`` instead of ``loading`` so App.jsx does not
      // unmount the FolderBrowser and flash a full-page spinner on every
      // chip click. Chips visually stay in place; only the per-folder
      // numbers update when the fetch returns.
      setRefreshing(true);
      setError(null);
      await loadFolders(currentSession.id, nextFilter);

      if (currentFolder) {
        const merged = await loadPhotosForFolder(
          currentSession.id,
          currentFolder,
          nextFilter
        );
        setPhotos(merged);
        setCurrentPhotoIndex(0);
      }

      return nextFilter;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setRefreshing(false);
    }
  }, [applyFilterState, currentSession, currentFolder, loadFolders, loadPhotosForFolder]);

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

  const updatePhotoCategory = useCallback(async (photoId, patch) => {
    // ``patch`` is either a single category string (legacy callers) or
    // a partial { category?, side? } update. Both fields may be set to
    // null to clear them.
    const normalized =
      patch === null || patch === undefined || typeof patch === 'string'
        ? { category: patch ?? null }
        : { ...patch };

    // Resolve previous + next (category, side) tuple from refs so we do
    // NOT depend on photos / currentFolder in the closure — otherwise
    // this callback rebinds every render and React.memo on PhotoGrid
    // items can't kick in.
    const list = photosRef.current;
    const target = list.find((p) => p.id === photoId);
    if (!target) return false;

    const prevCategory = target.selection?.category ?? null;
    const prevSide = target.selection?.side ?? null;

    const nextCategory =
      normalized.category === undefined ? prevCategory : normalized.category || null;
    const nextSide =
      normalized.side === undefined ? prevSide : normalized.side || null;

    // No-op? skip the network round trip.
    if (nextCategory === prevCategory && nextSide === prevSide) return true;

    const session = currentSessionRef.current;
    const folder = currentFolderRef.current;

    // -------- Optimistic UI update (runs synchronously) -----------------
    setPhotos((arr) =>
      arr.map((p) =>
        p.id === photoId
          ? {
              ...p,
              selection: {
                ...p.selection,
                category: nextCategory,
                side: nextSide,
                is_reviewed: nextCategory !== null || nextSide !== null,
              },
            }
          : p
      )
    );

    // Mirror to localStorage so a refresh restores the same view.
    if (session) {
      try {
        const storageKey = `${STORAGE_PREFIX}session_${session.id}_categories`;
        const existing = JSON.parse(localStorage.getItem(storageKey) || '{}');
        if (nextCategory === null && nextSide === null) {
          delete existing[photoId];
        } else {
          existing[photoId] = {
            category: nextCategory,
            side: nextSide,
            timestamp: new Date().toISOString(),
          };
        }
        localStorage.setItem(storageKey, JSON.stringify(existing));
      } catch (err) {
        console.error('Failed to cache category:', err);
      }
    }

    // Adjust the folder progress counter when the row's "tagged" state flips.
    if (folder) {
      const wasTagged = prevCategory !== null || prevSide !== null;
      const isTagged = nextCategory !== null || nextSide !== null;
      if (wasTagged !== isTagged) {
        setFolders((prev) =>
          prev.map((f) =>
            f.key === folder.key
              ? {
                  ...f,
                  reviewed: Math.max(
                    0,
                    Math.min(f.total, (f.reviewed || 0) + (isTagged ? 1 : -1))
                  ),
                }
              : f
          )
        );
      }
    }

    // -------- Fire-and-forget backend call ------------------------------
    // Note: we deliberately don't ``await`` this. The UI already reflects
    // the new state from the optimistic update above. Tagging is just
    // typing — making the user wait for an HTTP round trip per key press
    // makes the app feel sluggish (which is exactly what the user
    // reported). On failure we surface the error and roll back.
    const body = {};
    if (normalized.category !== undefined) body.category = normalized.category;
    if (normalized.side !== undefined) body.side = normalized.side;

    photoAPI.updateCategory(photoId, body).catch((err) => {
      console.error('Failed to persist category, reverting:', err);
      // Roll the UI back to the previous values.
      setPhotos((arr) =>
        arr.map((p) =>
          p.id === photoId
            ? {
                ...p,
                selection: {
                  ...p.selection,
                  category: prevCategory,
                  side: prevSide,
                  is_reviewed: prevCategory !== null || prevSide !== null,
                },
              }
            : p
        )
      );
      if (folder) {
        const wasTagged = prevCategory !== null || prevSide !== null;
        const isTagged = nextCategory !== null || nextSide !== null;
        if (wasTagged !== isTagged) {
          setFolders((prev) =>
            prev.map((f) =>
              f.key === folder.key
                ? {
                    ...f,
                    reviewed: Math.max(
                      0,
                      Math.min(f.total, (f.reviewed || 0) - (isTagged ? 1 : -1))
                    ),
                  }
                : f
            )
          );
        }
      }
      setError(err.message);
    });

    return true;
  }, []);

  const clearSession = useCallback(() => {
    if (saveTimeoutRef.current) clearTimeout(saveTimeoutRef.current);
    setCurrentSession(null);
    setFolders([]);
    setFolderSummary(null);
    setCurrentFolder(null);
    setPhotos([]);
    setCurrentPhotoIndex(0);
    applyFilterState(DEFAULT_FILTER);
    setError(null);
  }, [applyFilterState]);

  useEffect(() => {
    if (!currentSession) return;
    try {
      localStorage.setItem(
        getFilterStorageKey(currentSession.id),
        JSON.stringify(filter)
      );
    } catch (err) {
      console.error('Failed to save filter:', err);
    }
  }, [currentSession?.id, filter]);

  useEffect(() => {
    if (!currentSession || currentFolder) return undefined;
    const onWindowFocus = () => {
      loadFolders(currentSession.id, filterRef.current, { sync: true }).catch((err) => {
        console.error('Failed to refresh folders on focus:', err);
      });
    };
    window.addEventListener('focus', onWindowFocus);
    return () => window.removeEventListener('focus', onWindowFocus);
  }, [currentSession, currentFolder, loadFolders]);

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
    folderSummary,
    currentFolder,
    photos,
    currentPhotoIndex,
    currentPhoto,
    filter,
    loading,
    refreshing,
    error,

    // Actions
    loadSession,
    loadFolders,
    openFolder,
    openAllPhotos,
    closeFolder,
    clearSession,
    setFilter,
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
