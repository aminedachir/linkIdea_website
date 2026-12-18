import axios from 'axios';

export const ACCESS_TOKEN_KEY = 'li_access_token';
export const REFRESH_TOKEN_KEY = 'li_refresh_token';

export const tokenStore = {
  getAccess: () => localStorage.getItem(ACCESS_TOKEN_KEY),
  getRefresh: () => localStorage.getItem(REFRESH_TOKEN_KEY),
  set: (access, refresh) => {
    if (access) localStorage.setItem(ACCESS_TOKEN_KEY, access);
    else localStorage.removeItem(ACCESS_TOKEN_KEY);
    if (refresh) localStorage.setItem(REFRESH_TOKEN_KEY, refresh);
    else localStorage.removeItem(REFRESH_TOKEN_KEY);
  },
  clear: () => {
    localStorage.removeItem(ACCESS_TOKEN_KEY);
    localStorage.removeItem(REFRESH_TOKEN_KEY);
  },
};

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api/v1',
  headers: { 'Content-Type': 'application/json' },
});

const refreshClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api/v1',
  headers: { 'Content-Type': 'application/json' },
});

let onAuthExpired = () => {};
export function setOnAuthExpired(fn) {
  onAuthExpired = typeof fn === 'function' ? fn : () => {};
}

api.interceptors.request.use((config) => {
  const token = tokenStore.getAccess();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

const REFRESHABLE_CODES = new Set(['token_expired']);

let isRefreshing = false;
let pendingQueue = [];

function flushQueue(error, accessToken) {
  for (const { resolve, reject } of pendingQueue) {
    if (error) reject(error);
    else resolve(accessToken);
  }
  pendingQueue = [];
}

function isRefreshable(error) {
  const resp = error?.response;
  if (!resp || resp.status !== 401) return false;
  const code = resp.data?.error?.code;
  return REFRESHABLE_CODES.has(code);
}

function isAuthEndpoint(url = '') {
  return (
    url.includes('/auth/login') ||
    url.includes('/auth/refresh') ||
    url.includes('/auth/register')
  );
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;

    if (!original || original._retried || !isRefreshable(error) || isAuthEndpoint(original.url)) {
      return Promise.reject(error);
    }

    const refreshToken = tokenStore.getRefresh();
    if (!refreshToken) {
      tokenStore.clear();
      onAuthExpired();
      return Promise.reject(error);
    }

    if (isRefreshing) {
      return new Promise((resolve, reject) => {
        pendingQueue.push({ resolve, reject });
      }).then((newAccess) => {
        original.headers = {
          ...(original.headers || {}),
          Authorization: `Bearer ${newAccess}`,
        };
        original._retried = true;
        return api(original);
      });
    }

    isRefreshing = true;
    try {
      const { data } = await refreshClient.post('/auth/refresh', null, {
        headers: { Authorization: `Bearer ${refreshToken}` },
      });
      const newAccess = data.access_token;
      if (!newAccess) throw new Error('Refresh response missing access_token');
      tokenStore.set(newAccess, refreshToken);
      flushQueue(null, newAccess);

      original.headers = {
        ...(original.headers || {}),
        Authorization: `Bearer ${newAccess}`,
      };
      original._retried = true;
      return api(original);
    } catch (refreshError) {
      tokenStore.clear();
      flushQueue(refreshError, null);
      onAuthExpired();
      return Promise.reject(refreshError);
    } finally {
      isRefreshing = false;
    }
  },
);

export default api;