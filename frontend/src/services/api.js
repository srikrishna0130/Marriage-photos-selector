import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000/api';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
});

apiClient.interceptors.response.use(
  (response) => response.data,
  (error) => {
    if (error.response) {
      throw new Error(error.response.data?.error?.message || 'An error occurred');
    }
    if (error.request) {
      throw new Error('No response from server. Please check if the backend is running.');
    }
    throw new Error(error.message || 'An error occurred');
  }
);

const compactParams = (params = {}) =>
  Object.fromEntries(
    Object.entries(params).filter(([, value]) => value !== null && value !== undefined)
  );

/**
 * Serialize a filter dimension value for a query string.
 *
 * The home-page filters are multi-select (OR within a dimension), so a
 * value may be an array like ``['YES', 'MAYBE']``. Arrays are flattened to
 * a comma-separated string (``"YES,MAYBE"``) that the backend splits back
 * apart; a single string passes through unchanged; empty/absent values
 * become ``undefined`` so ``compactParams`` drops them.
 */
export const serializeFilterValue = (value) => {
  if (Array.isArray(value)) {
    const joined = value.filter(Boolean).join(',');
    return joined || undefined;
  }
  return value || undefined;
};

export const sessionAPI = {
  listSessions: async (params = {}) => {
    const response = await apiClient.get('/sessions', { params });
    return response.data;
  },

  createSession: async (name, photoDir, settings = {}) => {
    const response = await apiClient.post('/sessions', {
      name,
      photo_dir: photoDir,
      settings,
    });
    return response.data;
  },

  getSession: async (sessionId) => {
    const response = await apiClient.get(`/sessions/${sessionId}`);
    return response.data;
  },

  deleteSession: async (sessionId) => {
    const response = await apiClient.delete(`/sessions/${sessionId}`);
    return response.data;
  },

  scanSession: async (sessionId) => {
    const response = await apiClient.post(`/sessions/${sessionId}/scan`);
    return response.data;
  },

  updatePosition: async (sessionId, position) => {
    const response = await apiClient.put(`/sessions/${sessionId}/position`, {
      last_position: position,
    });
    return response.data;
  },

  listFolders: async (sessionId, filter = {}, options = {}) => {
    const response = await apiClient.get(`/sessions/${sessionId}/folders`, {
      params: compactParams({
        decision: serializeFilterValue(filter.decision),
        side: serializeFilterValue(filter.side),
        sync: options.sync ? 1 : undefined,
      }),
    });
    return response.data;
  },
};

export const photoAPI = {
  listPhotos: async (sessionId, params = {}) => {
    const response = await apiClient.get(`/sessions/${sessionId}/photos`, {
      params: compactParams(params),
    });
    return response.data;
  },

  getThumbnailUrl: (photoId) => `${API_BASE_URL}/photos/${photoId}/thumbnail`,

  getFullImageUrl: (photoId) => `${API_BASE_URL}/photos/${photoId}/full`,

  updateCategory: async (photoId, patch) => {
    // ``patch`` may be a partial { category?, side? } object, or — for
    // backward compatibility — a raw category string.
    const body =
      patch && typeof patch === 'object'
        ? { ...patch }
        : { category: patch };
    const response = await apiClient.put(`/photos/${photoId}/category`, body);
    return response.data;
  },
};

// Tags import / export — lightweight JSON or CSV round-tripping.
export const tagsAPI = {
  getDownloadUrl: (sessionId, format = 'json') =>
    `${API_BASE_URL}/sessions/${sessionId}/tags?format=${encodeURIComponent(format)}`,

  importTags: async (sessionId, file) => {
    const form = new FormData();
    form.append('file', file);
    const response = await apiClient.post(
      `/sessions/${sessionId}/tags/import`,
      form,
      { headers: { 'Content-Type': 'multipart/form-data' } }
    );
    return response.data;
  },
};

export default {
  session: sessionAPI,
  photo: photoAPI,
  tags: tagsAPI,
};
