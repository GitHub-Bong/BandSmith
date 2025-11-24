'use client';

// AuthContext: stores user, role, token; methods login(), logout(), isAdmin

import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { useRouter } from 'next/navigation';
import { useApi } from '@/api/provider';
import type { LoginCredentials, LoginResponse, RegisterRequest, RegisterResponse, UserRole } from '@/api/contracts';

interface AuthState {
  token: string | null;
  role: UserRole | null;
  user: { id: string; username: string } | null;
  isLoading: boolean;
}

interface AuthContextType extends AuthState {
  login: (creds: LoginCredentials) => Promise<void>;
  register: (payload: RegisterRequest) => Promise<void>;
  logout: () => void;
  isAdmin: () => boolean;
  isAuthenticated: () => boolean;
}

const AuthContext = createContext<AuthContextType | null>(null);

const AUTH_STORAGE_KEY = 'auth_data';

export function AuthProvider({ children }: { children: ReactNode }) {
  const api = useApi();
  const router = useRouter();
  const [state, setState] = useState<AuthState>({
    token: null,
    role: null,
    user: null,
    isLoading: true,
  });

  // Load auth state from localStorage on mount
  useEffect(() => {
    try {
      const stored = localStorage.getItem(AUTH_STORAGE_KEY);
      if (stored) {
        const parsed = JSON.parse(stored);
        setState({
          token: parsed.token,
          role: parsed.role,
          user: parsed.user,
          isLoading: false,
        });
      } else {
        setState(prev => ({ ...prev, isLoading: false }));
      }
    } catch (err) {
      console.error('Failed to load auth state:', err);
      setState(prev => ({ ...prev, isLoading: false }));
    }
  }, []);

  // Shared function to set auth state and redirect
  const setAuthStateAndRedirect = (response: LoginResponse | RegisterResponse) => {
    const authData = {
      token: response.token,
      role: response.role,
      user: response.user,
    };
    
    setState({
      token: authData.token,
      role: authData.role,
      user: authData.user,
      isLoading: false,
    });
    
    // Store in localStorage
    localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(authData));
    
    // Redirect based on role
    if (authData.role === 'ADMIN') {
      router.push('/admin/banks');
    } else {
      router.push('/runner/p1');
    }
  };

  const login = async (creds: LoginCredentials) => {
    try {
      const response: LoginResponse = await api.auth.login(creds);
      setAuthStateAndRedirect(response);
    } catch (err) {
      console.error('Login failed:', err);
      throw err;
    }
  };

  const register = async (payload: RegisterRequest) => {
    try {
      const response: RegisterResponse = await api.auth.register(payload);
      setAuthStateAndRedirect(response);
    } catch (err) {
      console.error('Registration failed:', err);
      throw err;
    }
  };

  const logout = () => {
    setState({
      token: null,
      role: null,
      user: null,
      isLoading: false,
    });
    localStorage.removeItem(AUTH_STORAGE_KEY);
    router.push('/login');
  };

  const isAdmin = () => {
    return state.role === 'ADMIN';
  };

  const isAuthenticated = () => {
    return state.token !== null && state.user !== null;
  };

  return (
    <AuthContext.Provider
      value={{
        ...state,
        login,
        register,
        logout,
        isAdmin,
        isAuthenticated,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
}

