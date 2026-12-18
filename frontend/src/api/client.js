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

// Codes that a single refresh attempt can fix. Everything else (token_revoked,
// invalid_token, user_not_found, account_inactive, authorization_required, plus
// any non-401) must NOT trigger a refresh: it can only fail again and loop.
const REFRESHABLE_CODES = new Set(['token_expired']);

// Codes that mean "session is gone" — clear storage and notify AuthContext.
// These are the backend's known fatal auth codes. A successful refresh does not
// produce any of these; a failed refresh produces them ONLY when the backend
// actually rejects the refresh token. Network errors, timeouts and 5xx are
// deliberately not in this set: they must not destroy a potentially valid
// session.
const FATAL_AUTH_CODES = new Set([
  'token_expired',
  'token_revoked',
  'invalid_token',
  'user_not_found',
  'account_inactive',
  'authorization_required',
]);

let isRefreshing = false;
let pendingQueue = [];

// Drain the queue atomically. Each waiter is settled exactly once. Iterating a
// local copy (pendingQueue is replaced before the loop) means new pushes during
// the loop are not lost and no waiter is skipped.
function flushQueue(error, accessToken) {
  const queue = pendingQueue;
  pendingQueue = [];
  for (const { resolve, reject } of queue) {
    if (error) reject(error);
    else resolve(accessToken);
  }
}

function isRefreshable(error) {
  const resp = error?.response;
  if (!resp || resp.status !== 401) return false;
  const code = resp.data?.error?.code;
  return REFRESHABLE_CODES.has(code);
}

function isFatalAuthError(error) {
  const resp = error?.response;
  if (!resp) return false;
  const code = resp.data?.error?.code;
  return FATAL_AUTH_CODES.has(code);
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
      if (isFatalAuthError(error) && !isAuthEndpoint(original?.url)) {
        tokenStore.clear();
        onAuthExpired();
      }
      return Promise.reject(error);
    }

    const refreshToken = tokenStore.getRefresh();
    if (!refreshToken) {
      tokenStore.clear();
      onAuthExpired();
      return Promise.reject(error);
    }

    // Another request is already refreshing: queue behind it. The retried
    // request is wrapped so that if IT fails while the refresh is finishing
    // (e.g. the refresh succeeds but the replay returns 401 again, or the
    // replay throws for another reason), the waiter still settles — it does
    // not hang on the shared refresh promise.
    if (isRefreshing) {
      return new Promise((resolve, reject) => {
        pendingQueue.push({ resolve, reject });
      }).then(
        (newAccess) => {
          original.headers = {
            ...(original.headers || {}),
            Authorization: `Bearer ${newAccess}`,
          };
          original._retried = true;
          return api(original);
        },
        (replayError) => Promise.reject(replayError),
      );
    }

    isRefreshing = true;
    try {
      const { data } = await refreshClient.post('/auth/refresh', null, {
        headers: { Authorization: `Bearer ${refreshToken}` },
      });
      const newAccess = data?.access_token;
      if (!newAccess) throw new Error('Refresh response missing access_token');
      tokenStore.set(newAccess, refreshToken);
      // Flush after setting storage so queued waiters replay with the new token.
      // The flush is done before the current request's replay so the queue is
      // not blocked on this request's network roundtrip.
      flushQueue(null, newAccess);

      original.headers = {
        ...(original.headers || {}),
        Authorization: `Bearer ${newAccess}`,
      };
      original._retried = true;
      return api(original);
    } catch (refreshError) {
      // Always settle the queue, whatever the failure mode.
      flushQueue(refreshError, null);

      // Only destroy the session when the backend actually confirmed it is
      // invalid. Network errors, timeouts, 5xx, and unexpected errors leave
      // both tokens in place so the next request / reload can still try.
      if (isFatalAuthError(refreshError)) {
        tokenStore.clear();
        onAuthExpired();
      }
      return Promise.reject(refreshError);
    } finally {
      isRefreshing = false;
    }
  },
);

export default api;