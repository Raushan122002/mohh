const API_BASE_URL = "http://127.0.0.1:8000";

const getToken = () => localStorage.getItem('token');
const getUser = () => {
  const user = localStorage.getItem('user');
  return user ? JSON.parse(user) : null;
};

const api = {
  async request(endpoint: string, options: RequestInit = {}) {
    const token = getToken();
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
      ...(token && { Authorization: `Bearer ${token}` }),
      ...options.headers,
    };

    try {
      const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        ...options,
        headers,
      });

      if (response.status === 401) {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        window.location.href = '/login';
        throw new Error('Unauthorized');
      }

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({ detail: 'An error occurred' }));
        throw new Error(errorData.detail || `Request failed with status ${response.status}`);
      }

      if (response.status === 204) return null;
      return response.json();
    } catch (error: any) {
      console.error(`API Error: ${endpoint}`, error);
      throw error;
    }
  },

  auth: {
    login: async (email: string, password: string) => {
      const response = await api.request('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      });
      localStorage.setItem('token', response.access_token);
      localStorage.setItem('user', JSON.stringify(response.user));
      return response;
    },
    register: async (name: string, email: string, password: string) => {
      const response = await api.request('/auth/register', {
        method: 'POST',
        body: JSON.stringify({ name, email, password }),
      });
      localStorage.setItem('token', response.access_token);
      localStorage.setItem('user', JSON.stringify(response.user));
      return response;
    },
    logout: () => {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
    },
    me: () => getUser(),
    isLoggedIn: () => !!getToken(),
  },

  admin: {
    getUsers: async () => {
      return api.request('/admin/users');
    },
    getUser: async (id: number) => {
      return api.request(`/admin/users/${id}`);
    },
    createUser: async (userData: { name: string; email: string; password: string; role?: string }) => {
      return api.request('/admin/users', {
        method: 'POST',
        body: JSON.stringify(userData),
      });
    },
    updateUser: async (id: number, userData: { name?: string; role?: string; is_active?: boolean; password?: string }) => {
      return api.request(`/admin/users/${id}`, {
        method: 'PUT',
        body: JSON.stringify(userData),
      });
    },
    deleteUser: async (id: number) => {
      return api.request(`/admin/users/${id}`, { method: 'DELETE' });
    },
  },

  drawings: {
    getAll: async () => api.request('/drawings/'),
    getById: async (id: number) => api.request(`/drawings/${id}`),
    create: async (data: { file_name: string; file_url?: string }) => {
      return api.request('/drawings/', {
        method: 'POST',
        body: JSON.stringify(data),
      });
    },
    update: async (id: number, data: { status?: string; validation_result?: string }) => {
      return api.request(`/drawings/${id}`, {
        method: 'PUT',
        body: JSON.stringify(data),
      });
    },
    delete: async (id: number) => {
      return api.request(`/drawings/${id}`, { method: 'DELETE' });
    },
  },

  boms: {
    getAll: async () => api.request('/boms/'),
    getByDrawing: async (drawingId: number) => api.request(`/boms/drawing/${drawingId}`),
    getById: async (id: number) => api.request(`/boms/${id}`),
    create: async (data: { drawing_id: number; part_number: string; part_name: string; quantity: number; material?: string; unit?: string; notes?: string }) => {
      return api.request('/boms/', {
        method: 'POST',
        body: JSON.stringify(data),
      });
    },
    update: async (id: number, data: { part_number?: string; part_name?: string; quantity?: number; material?: string; unit?: string; notes?: string; is_validated?: boolean }) => {
      return api.request(`/boms/${id}`, {
        method: 'PUT',
        body: JSON.stringify(data),
      });
    },
    delete: async (id: number) => {
      return api.request(`/boms/${id}`, { method: 'DELETE' });
    },
  },

  upload: {
    uploadFile: async (file: File) => {
      const formData = new FormData();
      formData.append('file', file);
      
      const token = getToken();
      console.log('Uploading to:', `${API_BASE_URL}/upload/`);
      console.log('Token exists:', !!token);
      
      try {
        const response = await fetch(`${API_BASE_URL}/upload`, {
          method: 'POST',
          headers: {
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
          },
          body: formData,
        });

        console.log('Response status:', response.status);

        if (!response.ok) {
          const errorText = await response.text();
          console.error('Error response:', errorText);
          let error;
          try {
            error = JSON.parse(errorText);
          } catch {
            error = { detail: errorText || 'Upload failed' };
          }
          throw new Error(error.detail || `Upload failed with status ${response.status}`);
        }

        return response.json();
      } catch (err: any) {
        console.error('Upload error:', err);
        throw err;
      }
    },
    
    processOCR: async (file: File) => {
      const formData = new FormData();
      formData.append('file', file);
      
      const token = getToken();
      const response = await fetch(`${API_BASE_URL}/upload/ocr`, {
        method: 'POST',
        headers: {
          ...(token && { Authorization: `Bearer ${token}` }),
        },
        body: formData,
      });

      if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: 'OCR processing failed' }));
        throw new Error(error.detail || 'OCR processing failed');
      }

      return response.json();
    },
    
    deleteFile: async (filename: string) => {
      return api.request(`/upload/${filename}`, { method: 'DELETE' });
    },
  },

  process: {
    analyzeText: async (text: string) => {
      return api.request('/process/ocr', {
        method: 'POST',
        body: JSON.stringify({ text }),
      });
    },
    
    analyzeFile: async (file: File) => {
      const formData = new FormData();
      formData.append('file', file);
      
      const token = getToken();
      const response = await fetch(`${API_BASE_URL}/process/file`, {
        method: 'POST',
        headers: {
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: formData,
      });

      if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: 'AI processing failed' }));
        throw new Error(error.detail || 'AI processing failed');
      }

      return response.json();
    },
    
    exportExcel: async (success: boolean, bom: object, errors: object, message: string = '') => {
      const formData = new FormData();
      formData.append('success', String(success));
      formData.append('bom', JSON.stringify(bom));
      formData.append('errors', JSON.stringify(errors));
      formData.append('message', message);
      
      const token = getToken();
      const response = await fetch(`${API_BASE_URL}/process/export/excel`, {
        method: 'POST',
        headers: {
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: formData,
      });

      if (!response.ok) {
        throw new Error('Excel export failed');
      }

      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'analysis_report.xlsx';
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      a.remove();
    },
  },
};

export default api;
export { getToken, getUser };
export const drawingAPI = api.drawings;
export const bomAPI = api.boms;
export const authAPI = api.auth;
export const adminAPI = api.admin;
export const uploadAPI = api.upload;
export const processAPI = api.process;