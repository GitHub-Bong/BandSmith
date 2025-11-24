'use client';

// React context provider for API access
// Toggles between MOCK and REAL based on NEXT_PUBLIC_API_MODE env var

import React, { createContext, useContext, ReactNode } from 'react';
import type { API } from './contracts';
import { getApiMode } from './config';
import { mockAPI } from './mockClient';
import { realAPI } from './realClient';

const ApiContext = createContext<API | null>(null);

interface ApiProviderProps {
  children: ReactNode;
}

export function ApiProvider({ children }: ApiProviderProps) {
  const apiMode = getApiMode();
  
  const api: API = apiMode === 'MOCK' 
    ? mockAPI
    : realAPI;
  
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

