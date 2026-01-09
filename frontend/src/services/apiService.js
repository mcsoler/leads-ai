import axios from 'axios';

// Configuración base de axios
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000/api';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Interceptor para requests - agregar token automáticamente
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    console.log('[apiService] Request interceptor - Token:', token ? `${token.substring(0, 20)}...` : 'NO TOKEN');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
      console.log('[apiService] Authorization header set');
    } else {
      console.log('[apiService] NO TOKEN - Request will fail');
    }
    
    // Log para desarrollo
    console.log(`[apiService] ${config.method?.toUpperCase()} ${config.url}`);
    
    return config;
  },
  (error) => {
    console.error('[apiService] Request interceptor error:', error);
    return Promise.reject(error);
  }
);

// Interceptor para responses - manejo de errores
apiClient.interceptors.response.use(
  (response) => {
    // Log para desarrollo
    if (import.meta.env.MODE === 'development') {
      console.log(`API Response: ${response.config.method?.toUpperCase()} ${response.config.url}`, response.data);
    }
    
    return response;
  },
  (error) => {
    // Log para desarrollo
    console.error('[apiService] Response error:', {
      status: error.response?.status,
      url: error.config?.url,
      data: error.response?.data,
      message: error.message
    });
    
    // Si el token es inválido, limpiar localStorage
    if (error.response?.status === 401) {
      console.error('[apiService] 401 UNAUTHORIZED - Borrando token y redirigiendo al login');
      console.error('[apiService] Current path:', window.location.pathname);
      localStorage.removeItem('token');
      // Redirigir al login si no estamos ya ahí
      if (window.location.pathname !== '/login') {
        console.error('[apiService] Redirigiendo a /login...');
        window.location.href = '/login';
      }
    }
    
    return Promise.reject(error);
  }
);

// Servicio principal de API
export const apiService = {
  // Métodos básicos HTTP
  get: (url, config) => apiClient.get(url, config),
  post: (url, data, config) => apiClient.post(url, data, config),
  put: (url, data, config) => apiClient.put(url, data, config),
  delete: (url, config) => apiClient.delete(url, config),
  patch: (url, data, config) => apiClient.patch(url, data, config),

  // Métodos de autenticación de token
  setAuthToken: (token) => {
    if (token) {
      apiClient.defaults.headers.common['Authorization'] = `Bearer ${token}`;
      localStorage.setItem('token', token);
    }
  },

  removeAuthToken: () => {
    delete apiClient.defaults.headers.common['Authorization'];
    localStorage.removeItem('token');
  },

  // Métodos específicos para leads
  leads: {
    getAll: (params = {}) => {
      return apiClient.get('/leads', { params });
    },

    getById: (id) => {
      return apiClient.get(`/leads/${id}`);
    },

    create: (leadData) => {
      return apiClient.post('/leads', leadData);
    },

    update: (id, leadData) => {
      return apiClient.put(`/leads/${id}`, leadData);
    },

    delete: (id) => {
      return apiClient.delete(`/leads/${id}`);
    },

    addConversation: (id, conversationData) => {
      return apiClient.post(`/leads/${id}/conversations`, conversationData);
    },

    getDashboardStats: () => {
      return apiClient.get('/leads/dashboard');
    },
  },

  // Métodos específicos para usuarios
  users: {
    getAll: (params = {}) => {
      return apiClient.get('/users', { params });
    },

    getProfile: () => {
      return apiClient.get('/users/profile');
    },

    updateProfile: (profileData) => {
      return apiClient.put('/users/profile', profileData);
    },

    changePassword: (passwordData) => {
      return apiClient.put('/users/change-password', passwordData);
    },

    updateUser: (id, userData) => {
      return apiClient.put(`/users/${id}`, userData);
    },

    login: (credentials) => {
      return apiClient.post('/users/login', credentials);
    },

    register: (userData) => {
      return apiClient.post('/users/register', userData);
    },
  },

  // Métodos específicos para IA
  ai: {
    classifyLead: (data) => {
      return apiClient.post('/ai/classify-lead', data);
    },

    generateResponse: (data) => {
      return apiClient.post('/ai/generate-response', data);
    },

    analyzeSentiment: (data) => {
      return apiClient.post('/ai/analyze-sentiment', data);
    },

    bulkClassify: (data) => {
      return apiClient.post('/ai/bulk-classify', data);
    },

    getConfig: () => {
      return apiClient.get('/ai/config');
    },

    updateConfig: (configData) => {
      return apiClient.put('/ai/config', configData);
    },

    testConnection: (data) => {
      return apiClient.post('/ai/test-connection', data);
    },

    getStats: () => {
      return apiClient.get('/ai/stats');
    },
  },

  // Métodos de utilidad
  utils: {
    // Upload de archivos
    uploadFile: (file, onProgress) => {
      const formData = new FormData();
      formData.append('file', file);

      return apiClient.post('/upload', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        onUploadProgress: (progressEvent) => {
          if (onProgress) {
            const progress = Math.round((progressEvent.loaded / progressEvent.total) * 100);
            onProgress(progress);
          }
        },
      });
    },

    // Health check
    healthCheck: () => {
      return apiClient.get('/health');
    },

    // Exportar datos
    exportData: (type, params = {}) => {
      return apiClient.get(`/export/${type}`, {
        params,
        responseType: 'blob',
      });
    },
  },

  // Manejo de errores personalizado
  handleError: (error) => {
    let message = 'Ha ocurrido un error inesperado';
    let code = 'UNKNOWN_ERROR';

    if (error.response) {
      // Error del servidor
      code = error.response.status;
      message = error.response.data?.error || 
               error.response.data?.message || 
               `Error del servidor: ${error.response.status}`;
    } else if (error.request) {
      // Error de red
      code = 'NETWORK_ERROR';
      message = 'Error de conexión. Verifica tu conexión a internet.';
    } else {
      // Error de configuración
      code = 'CONFIG_ERROR';
      message = error.message || 'Error de configuración';
    }

    return {
      code,
      message,
      originalError: error,
    };
  },

  // Formatear parámetros de URL
  formatParams: (params) => {
    const filteredParams = {};
    
    Object.keys(params).forEach(key => {
      const value = params[key];
      if (value !== null && value !== undefined && value !== '') {
        filteredParams[key] = value;
      }
    });

    return filteredParams;
  },

  // Formatear fechas para la API
  formatDate: (date) => {
    if (!date) return null;
    
    if (date instanceof Date) {
      return date.toISOString();
    }
    
    if (typeof date === 'string') {
      return new Date(date).toISOString();
    }
    
    return null;
  },

  // Parsear respuestas paginadas
  parsePaginatedResponse: (response) => {
    return {
      data: response.data.items || response.data.data || response.data,
      pagination: response.data.pagination || {
        page: 1,
        pages: 1,
        per_page: response.data.length || 0,
        total: response.data.length || 0,
      },
      meta: response.data.meta || {},
    };
  },
};

export default apiService;