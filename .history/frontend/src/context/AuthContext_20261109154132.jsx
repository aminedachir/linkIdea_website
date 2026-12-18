import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import api, { setOnAuthExpired, tokenStore } from '../api/client';

const AuthContext = createContext(null);

export const ROLE = Object.freeze({
  INVESTOR: 'investor',
  OWNER: 'owner',
  ADMIN: 'admin',
});

// Only these codes mean "the stored session is unrecoverable". Everything else
// (network errors, timeouts, 5xx, malformed responses) is transient and must
// not wipe local state: the user is still who they were until the backend
// actually says otherwise.
const SESSION_INVALID_CODES = new Set([
  'token_expired',
  'token_revoked',
  'invalid_token',
  'user_not_found',
  'account_inactive',
  'authorization_required',
]);

function errorCode(err) {
  return err?.response?.data?.error?.code ?? null;
}

function isSessionInvalid(err) {
  const code = errorCode(err);
  return code !== null && SESSION_INVALID_CODES.has(code);
}

function normalizeUser(raw) {
  if (!raw) return null;
  return {
    id: raw.id,
    email: raw.email,
    full_name: raw.full_name,
    phone: raw.phone ?? null,
    role: raw.role,
    is_active: raw.is_active,
    avatar_path: raw.avatar_path ?? null,
    created_at: raw.created_at ?? null,
    profile: raw.profile ?? null,
  };
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const mounted = useRef(true);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const clearSession = useCallback(() => {
    tokenStore.clear();
    if (mounted.current) {
      setUser(null);
      setError(null);
    }
  }, []);

  useEffect(() => {
    setOnAuthExpired(clearSession);
    return () => setOnAuthExpired(null);
  }, [clearSession]);

  const fetchMe = useCallback(async () => {
    const { data } = await api.get('/users/me');
    return normalizeUser(data.user);
  }, []);

  // Boot restore. StrictMode runs this effect twice in dev: the cleanup flips
  // `cancelled`, so the first run's setState calls are ignored. `mounted` is
  // separate and remains true across both runs (only unmount flips it).
  //
  // Only clears tokens when the backend confirms the session is dead. A network
  // failure or 5xx leaves the refresh token in place — the next reload / retry
  // can still succeed — but sets `user` to null so the UI shows the guest view.
  useEffect(() => {
    let cancelled = false;
    (async () => {
      const hasRefresh = Boolean(tokenStore.getRefresh());
      if (!hasRefresh) {
        if (!cancelled) setLoading(false);
        return;
      }
      try {
        const me = await fetchMe();
        if (!cancelled) setUser(me);
      } catch (err) {
        if (isSessionInvalid(err)) {
          tokenStore.clear();
          if (!cancelled) setUser(null);
        } else {
          // Transient error: keep tokens, do not populate user.
          if (!cancelled) setUser(null);
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [fetchMe]);

  const login = useCallback(async ({ email, password }) => {
    setError(null);
    const { data } = await api.post('/auth/login', { email, password });
    tokenStore.set(data.access_token, data.refresh_token);
    const me = normalizeUser(data.user);
    if (mounted.current) setUser(me);
    return me;
  }, []);

  // Registration does NOT authenticate: the backend returns {user} with no
  // tokens (see services/registration.py). We surface the user so the caller
  // can redirect to /login.
  const register = useCallback(async ({ role, email, password, full_name, phone, ...rest }) => {
    if (role !== ROLE.INVESTOR && role !== ROLE.OWNER) {
      throw new Error(`Cannot register role "${role}" publicly.`);
    }
    setError(null);
    const body = { email, password, full_name };
    if (phone) body.phone = phone;
    Object.assign(body, rest);
    const { data } = await api.post(`/auth/register/${role}`, body);
    return normalizeUser(data.user);
  }, []);

  // Logout clears local state even if the server call fails.
  const logout = useCallback(async () => {
    try {
      await api.delete('/auth/logout');
    } catch {
      /* ignore: token clearing below is the actual logout */
    } finally {
      clearSession();
    }
  }, [clearSession]);

  const refreshUser = useCallback(async () => {
    const me = await fetchMe();
    if (mounted.current) setUser(me);
    return me;
  }, [fetchMe]);

  const hasRole = useCallback(
    (...roles) => Boolean(user && roles.flat().includes(user.role)),
    [user],
  );

  const value = useMemo(
    () => ({
      user,
      loading,
      error,
      isAuthenticated: Boolean(user),
      hasRole,
      login,
      register,
      logout,
      refreshUser,
    }),
    [user, loading, error, hasRole, login, register, logout, refreshUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>.');
  return ctx;
}