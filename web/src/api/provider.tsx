'use client';

// React context provider for API access
// Uses realAPI by default (connects to Django backend)

import React, { createContext, useContext, ReactNode } from 'react';
import type { API } from './contracts';
import { realAPI } from './realClient';

const ApiContext = createContext<API | null>(null);

interface ApiProviderProps {
  children: ReactNode;
}

export function ApiProvider({ children }: ApiProviderProps) {
  // Always use realAPI - connects to Django backend
  const api: API = realAPI;
  
  return (
    <ApiContext.Provider value={api}>
      {children}
    </ApiContext.Provider>
  );
}

export function useApi(): API {
  const api = useContext(ApiContext);
  if (!api) {
    throw new Error('useApi must be used within ApiProvider');
  }
  return api;
}

