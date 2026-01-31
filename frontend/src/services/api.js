import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000/api';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Response interceptor for error handling
apiClient.interceptors.response.use(
  (response) => response.data,
  (error) => {
    if (error.response) {
      const errorData = error.response.data;
      throw new Error(errorData.error?.message || 'An error occurred');
    } else if (error.request) {
      throw new Error('No response from server. Please check if the backend is running.');
    } else {
      throw new Error(error.message || 'An error occurred');
    }
  }
);

// Session API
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

  analyzeSession: async (sessionId) => {
    const response = await apiClient.post(`/sessions/${sessionId}/analyze`);
    return response.data;
  },

  sampleSession: async (sessionId, targetCount = 500, minPerCluster = 5) => {
    const response = await apiClient.post(`/sessions/${sessionId}/sample`, {
      target_count: targetCount,
      min_per_cluster: minPerCluster,
    });
    return response.data;
  },

  updatePosition: async (sessionId, position) => {
    const response = await apiClient.put(`/sessions/${sessionId}/position`, {
      last_position: position,
    });
    return response.data;
  },

  getAnalysisProgress: async (sessionId) => {
    const response = await apiClient.get(`/sessions/${sessionId}/analysis-progress`);
    return response.data;
  },
};

// Photo API
export const photoAPI = {
  listPhotos: async (sessionId, params = {}) => {
    const response = await apiClient.get(`/sessions/${sessionId}/photos`, { params });
    return response.data;
  },

  getPhoto: async (photoId) => {
    const response = await apiClient.get(`/photos/${photoId}`);
    return response.data;
  },

  getThumbnailUrl: (photoId) => {
    return `${API_BASE_URL}/photos/${photoId}/thumbnail`;
  },

  getFullImageUrl: (photoId) => {
    return `${API_BASE_URL}/photos/${photoId}/full`;
  },

  updateCategory: async (photoId, category, notes = '') => {
    const response = await apiClient.put(`/photos/${photoId}/category`, {
      category,
      notes,
    });
    return response.data;
  },
};

// Cluster API
export const clusterAPI = {
  listClusters: async (sessionId) => {
    const response = await apiClient.get(`/sessions/${sessionId}/clusters`);
    return response.data;
  },

  updateClusterName: async (clusterId, name) => {
    const response = await apiClient.put(`/clusters/${clusterId}`, { name });
    return response.data;
  },

  getClusterPhotos: async (clusterId, params = {}) => {
    const response = await apiClient.get(`/clusters/${clusterId}/photos`, { params });
    return response.data;
  },
};

// Export API
export const exportAPI = {
  exportSession: async (sessionId, categories, outputDir) => {
    const response = await apiClient.post(`/sessions/${sessionId}/export`, {
      categories,
      output_dir: outputDir,
    });
    return response.data;
  },

  previewExport: async (sessionId, categories) => {
    const response = await apiClient.post(`/sessions/${sessionId}/export/preview`, {
      categories,
    });
    return response.data;
  },
};

export default {
  session: sessionAPI,
  photo: photoAPI,
  cluster: clusterAPI,
  export: exportAPI,
};
