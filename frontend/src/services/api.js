import axios from 'axios';

const rawBaseUrl = import.meta.env.VITE_API_BASE_URL || '';
const normalizedBaseUrl = rawBaseUrl.trim().replace(/\/+$/, '').replace(/\/api$/i, '');

const api = axios.create({
  baseURL: normalizedBaseUrl,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('lf_access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error?.response?.status === 401) {
      const url = error?.config?.url || '';
      if (!url.includes('/api/auth/login') && !url.includes('/api/auth/register')) {
        localStorage.removeItem('lf_access_token');
        window.dispatchEvent(new Event('lf-auth-expired'));
      }
    }
    return Promise.reject(error);
  }
);

export default api;
