import axios from 'axios';

// Single Axios instance used by every API module (Phase 2+ adds JWT handling here).
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  headers: { 'Content-Type': 'application/json' },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('li_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export default api;
