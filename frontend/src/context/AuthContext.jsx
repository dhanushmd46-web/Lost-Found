import { createContext, useCallback, useEffect, useState } from 'react';
import api from '../services/api';

export const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const logout = useCallback(() => {
    localStorage.removeItem('lf_access_token');
    setUser(null);
  }, []);

  const refreshUser = useCallback(async () => {
    const token = localStorage.getItem('lf_access_token');
    if (!token) {
      setUser(null);
      setLoading(false);
      return null;
    }
    try {
      const { data } = await api.get('/api/auth/me');
      setUser(data);
      return data;
    } catch {
      localStorage.removeItem('lf_access_token');
      setUser(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
    const onExpired = () => setUser(null);
    window.addEventListener('lf-auth-expired', onExpired);
    return () => window.removeEventListener('lf-auth-expired', onExpired);
  }, [refreshUser]);

  const login = async (usernameOrEmail, password) => {
    const { data } = await api.post('/api/auth/login', {
      username_or_email: usernameOrEmail,
      password,
    });
    localStorage.setItem('lf_access_token', data.access_token);
    setUser(data.user);
    return data.user;
  };

  const register = async (payload) => {
    const { data } = await api.post('/api/auth/register', payload);
    localStorage.setItem('lf_access_token', data.access_token);
    setUser(data.user);
    return data.user;
  };

  const value = {
    user,
    loading,
    isAuthenticated: Boolean(user),
    isAdmin: user?.role === 'admin',
    login,
    register,
    logout,
    refreshUser,
    setUser,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
