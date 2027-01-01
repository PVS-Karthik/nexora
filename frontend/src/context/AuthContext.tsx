import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { api } from '../lib/api';

export interface User {
  id: number;
  name: string;
  email: string;
  role: 'analyst' | 'demo';
}

interface AuthCtx {
  user: User | null;
  token: string | null;
  authMode: string;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (name: string, email: string, password: string) => Promise<void>;
  demoLogin: () => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthCtx | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('nexora_token'));
  const [user, setUser] = useState<User | null>(() => {
    try {
      const s = localStorage.getItem('nexora_user');
      return s ? JSON.parse(s) : null;
    } catch {
      return null;
    }
  });
  const [authMode, setAuthMode] = useState<string>('local-demo');
  const [loading, setLoading] = useState<boolean>(Boolean(token));

  const persist = (nextToken: string, nextUser: User, mode = 'local-demo') => {
    setToken(nextToken);
    setUser(nextUser);
    setAuthMode(mode);
    localStorage.setItem('nexora_token', nextToken);
    localStorage.setItem('nexora_user', JSON.stringify(nextUser));
  };

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
    localStorage.removeItem('nexora_token');
    localStorage.removeItem('nexora_user');
    localStorage.removeItem('nexora_active_biz');
  }, []);

  useEffect(() => {
    if (!token) {
      setLoading(false);
      return;
    }
    api
      .get('/api/auth/me')
      .then((res) => {
        setUser(res.data.user);
        setAuthMode(res.data.auth_mode || 'local-demo');
        localStorage.setItem('nexora_user', JSON.stringify(res.data.user));
      })
      .catch(() => logout())
      .finally(() => setLoading(false));
  }, [token, logout]);

  const login = async (email: string, password: string) => {
    const res = await api.post('/api/auth/login', { email, password });
    persist(res.data.token, res.data.user, res.data.auth_mode);
  };

  const register = async (name: string, email: string, password: string) => {
    const res = await api.post('/api/auth/register', { name, email, password });
    persist(res.data.token, res.data.user, res.data.auth_mode);
  };

  const demoLogin = async () => {
    const res = await api.post('/api/auth/demo');
    persist(res.data.token, res.data.user, res.data.auth_mode);
  };

  return (
    <AuthContext.Provider value={{ user, token, authMode, loading, login, register, demoLogin, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthCtx {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
