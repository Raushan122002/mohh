import axios, { AxiosError } from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8001';

export type User = {
  id: number;
  name: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
};

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use(
  (config: any) => {
    const token = localStorage.getItem('token');
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    console.log('Axios error:', error.message);
    console.log('Axios error config:', error.config);
    console.log('Axios error response:', error.response);
    
    const originalRequest = error.config as any;

    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      const refreshToken = localStorage.getItem('refresh_token');
      if (refreshToken) {
        try {
          const response = await axios.post(`${API_BASE_URL}/auth/refresh`, {
            refresh_token: refreshToken,
          });

          const { access_token } = response.data;
          localStorage.setItem('token', access_token);

          if (originalRequest.headers) {
            originalRequest.headers.Authorization = `Bearer ${access_token}`;
          }
          return apiClient(originalRequest);
        } catch (refreshError) {
          localStorage.removeItem('token');
          localStorage.removeItem('refresh_token');
          localStorage.removeItem('user');
          window.location.href = '/login';
          return Promise.reject(refreshError);
        }
      }

      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }

    return Promise.reject(error);
  }
);

export const getToken = (): string | null => localStorage.getItem('token');

export const getUser = (): User | null => {
  try {
    const user = localStorage.getItem('user');
    return user ? JSON.parse(user) : null;
  } catch {
    localStorage.removeItem('user');
    return null;
  }
};

export const setAuth = (token: string, user: User): void => {
  localStorage.setItem('token', token);
  localStorage.setItem('user', JSON.stringify(user));
};

export const clearAuth = (): void => {
  localStorage.removeItem('token');
  localStorage.removeItem('refresh_token');
  localStorage.removeItem('user');
};

export const isAuthenticated = (): boolean => !!getToken();

export const authAPI = {
  login: async (email: string, password: string): Promise<AuthResponse> => {
    const response = await apiClient.post<AuthResponse>('/auth/login', { email, password });
    setAuth(response.data.access_token, response.data.user);
    return response.data;
  },

  logout: () => {
    clearAuth();
  },

  me: () => getUser(),

  isLoggedIn: () => isAuthenticated(),
};

export const adminAPI = {
  getUsers: async () => {
    const response = await apiClient.get('/admin/users/');
    return response.data;
  },

  getUser: async (id: number) => {
    const response = await apiClient.get(`/admin/users/${id}`);
    return response.data;
  },

  createUser: async (userData: { name: string; email: string; password: string; role?: string }) => {
    const response = await apiClient.post('/admin/users/', userData);
    return response.data;
  },

  updateUser: async (id: number, userData: { name?: string; role?: string; is_active?: boolean; password?: string }) => {
    const response = await apiClient.put(`/admin/users/${id}`, userData);
    return response.data;
  },

  deleteUser: async (id: number) => {
    const response = await apiClient.delete(`/admin/users/${id}/`);
    return response.data;
  },
};

export const drawingAPI = {
  getAll: async () => {
    const response = await apiClient.get('/drawings/');
    return response.data;
  },

  getSummary: async () => {
    const response = await apiClient.get('/drawings/summary');
    return response.data;
  },

  getDashboardSummary: async () => {
    const response = await apiClient.get('/drawings/dashboard-summary');
    return response.data;
  },

  getErrorStats: async () => {
    const response = await apiClient.get('/drawings/error-stats');
    return response.data;
  },

  getBomStats: async () => {
    const response = await apiClient.get('/drawings/bom-stats');
    return response.data;
  },

  getRecentDrawings: async (limit: number = 10) => {
    const response = await apiClient.get(`/drawings/recent-drawings?limit=${limit}`);
    return response.data;
  },

  getById: async (id: number) => {
    const response = await apiClient.get(`/drawings/${id}`);
    return response.data;
  },

  create: async (data: { file_name: string; file_url?: string }) => {
    const response = await apiClient.post('/drawings/', data);
    return response.data;
  },

  update: async (id: number, data: { status?: string; validation_result?: string }) => {
    const response = await apiClient.put(`/drawings/${id}`, data);
    return response.data;
  },

  delete: async (id: number) => {
    const response = await apiClient.delete(`/drawings/${id}`);
    return response.data;
  },
};

export const bomAPI = {
  getAll: async () => {
    const response = await apiClient.get('/boms/');
    return response.data;
  },

  getByDrawing: async (drawingId: number) => {
    const response = await apiClient.get(`/boms/drawing/${drawingId}`);
    return response.data;
  },

  getById: async (id: number) => {
    const response = await apiClient.get(`/boms/${id}`);
    return response.data;
  },

  create: async (data: { drawing_id: number; part_number: string; part_name: string; quantity: number; material?: string; unit?: string; notes?: string }) => {
    const response = await apiClient.post('/boms/', data);
    return response.data;
  },

  update: async (id: number, data: { part_number?: string; part_name?: string; quantity?: number; material?: string; unit?: string; notes?: string; is_validated?: boolean }) => {
    const response = await apiClient.put(`/boms/${id}`, data);
    return response.data;
  },

  delete: async (id: number) => {
    const response = await apiClient.delete(`/boms/${id}`);
    return response.data;
  },
};

export const uploadAPI = {
  upload: async (formData: FormData) => {
    const response = await apiClient.post('/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },

  uploadFile: async (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await apiClient.post('/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },

  processOCR: async (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await apiClient.post('/upload/ocr', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },

  deleteFile: async (filename: string) => {
    const response = await apiClient.delete(`/upload/${filename}`);
    return response.data;
  },
};

export const processAPI = {
  /**
   * Process by File (legacy - uploads and processes in one step)
   */
  analyze: async (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    console.log('API: Sending analyze request for', file.name);
    try {
      const response = await apiClient.post('/process/file', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 180000,
      });
      console.log('API: Got response', response.status, response.data);
      return response.data;
    } catch (error: any) {
      console.error('API Error:', error);
      console.error('API Error name:', error.name);
      console.error('API Error message:', error.message);
      console.error('API Error response:', error.response);
      if (error.name === 'ECONNABORTED') {
        throw new Error('Request timeout. The file might be too large or server is taking too long.');
      }
      if (error.response?.data?.detail) {
        throw new Error(error.response.data.detail);
      }
      if (error.message) {
        throw new Error(error.message);
      }
      throw error;
    }
  },

  /**
   * Process by drawing_id (file_id)
   * Flow: Upload first → Get drawing_id → Call process with drawing_id
   * 
   * Response:
   * - status: "error" → Show errors, disable BOM button
   * - status: "success" → Show BOM, enable download
   */
  analyzeById: async (drawingId: number) => {
    console.log('API: Sending process request for drawing_id:', drawingId);
    try {
      const response = await apiClient.post('/process', { drawing_id: drawingId });
      console.log('API: Got response', response.status, response.data);
      return response.data;
    } catch (error: any) {
      console.error('API Error:', error);
      if (error.response?.data?.detail) {
        throw new Error(error.response.data.detail);
      }
      throw error;
    }
  },

  analyzeWithFormData: async (formData: FormData) => {
    try {
      const response = await apiClient.post('/process/file', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      return response.data;
    } catch (error: any) {
      if (error.response?.data?.detail) {
        throw new Error(error.response.data.detail);
      }
      throw error;
    }
  },

  analyzeText: async (text: string) => {
    const response = await apiClient.post('/process/ocr', { text });
    return response.data;
  },

  analyzeFile: async (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    try {
      const response = await apiClient.post('/process/file', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      return response.data;
    } catch (error: any) {
      if (error.response?.data?.detail) {
        throw new Error(error.response.data.detail);
      }
      throw error;
    }
  },

  exportReviewReport: async (result: object) => {
    try {
      const response = await apiClient.post('/process/export/review-report', 
        { result_json: JSON.stringify(result) },
        { responseType: 'blob' }
      );

      const blob = new Blob([response.data], {
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `Drawing_Review_Report_${new Date().toISOString().split('T')[0]}.xlsx`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      a.remove();
    } catch (error: any) {
      if (error.response?.data?.detail) {
        throw new Error(error.response.data.detail);
      }
      throw error;
    }
  },

  exportExcel: async (status: string, bom: object, errors: object, message: string = '') => {
    const formData = new FormData();
    formData.append('success', status === 'success' ? 'true' : 'false');
    formData.append('bom_items', JSON.stringify(bom));
    formData.append('errors_list', JSON.stringify(errors));
    formData.append('message', message);

    const response = await apiClient.post('/process/export/excel', formData, {
      responseType: 'blob',
    });

    const blob = new Blob([response.data], {
      type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `analysis_report_${new Date().toISOString().split('T')[0]}.xlsx`;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    a.remove();
  },

  /**
   * Download BOM Excel by drawing_id
   * GET /process/download/{drawing_id}
   */
  downloadById: async (drawingId: number) => {
    try {
      const response = await apiClient.get(`/process/download/${drawingId}`, {
        responseType: 'blob',
      });
      
      const blob = new Blob([response.data], {
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `bom_${drawingId}_${new Date().toISOString().split('T')[0]}.xlsx`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      a.remove();
    } catch (error: any) {
      if (error.response?.data?.detail) {
        throw new Error(error.response.data.detail);
      }
      throw error;
    }
  },
};

export default apiClient;