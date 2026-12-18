import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import api, { setOnAuthExpired, tokenStore } from '../api/client';

const AuthContext = createContext(null);

export const ROLE = Object.freeze({
  INVESTOR: 'investor',
  OWNER: 'owner',
  ADMIN: 'admin',
});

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

  // Register-only (no auto-login). Kept for compatibility.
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

  // Register + immediately login. Returns the authenticated user.
  const registerAndLogin = useCallback(async ({ role, email, password, full_name, phone, ...rest }) => {
    if (role !== ROLE.INVESTOR && role !== ROLE.OWNER) {
      throw new Error(`Cannot register role "${role}" publicly.`);
    }
    setError(null);
    const body = { email, password, full_name };
    if (phone) body.phone = phone;
    Object.assign(body, rest);
    await api.post(`/auth/register/${role}`, body);
    const { data } = await api.post('/auth/login', {
      email: email.toLowerCase(),
      password,
    });
    tokenStore.set(data.access_token, data.refresh_token);
    const me = normalizeUser(data.user);
    if (mounted.current) setUser(me);
    return me;
  }, []);

  const logout = useCallback(async () => {
    try {
      await api.delete('/auth/logout');
    } catch {
      /* ignore */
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
      registerAndLogin,
      logout,
      refreshUser,
    }),
    [user, loading, error, hasRole, login, register, registerAndLogin, logout, refreshUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>.');
  return ctx;
}