'use client';

// React context provider for API access
// Toggles between MOCK and REAL based on NEXT_PUBLIC_API_MODE env var

import React, { createContext, useContext, ReactNode } from 'react';
import type { API } from './contracts';
import { mockAPI } from './mockClient';
// import { realAPI } from './realClient'; // Uncomment when REAL is implemented

const ApiContext = createContext<API | null>(null);

interface ApiProviderProps {
  children: ReactNode;
}

export function ApiProvider({ children }: ApiProviderProps) {
  const apiMode = process.env.NEXT_PUBLIC_API_MODE || 'MOCK';
  
  const api: API = apiMode === 'MOCK' 
    ? mockAPI
    : mockAPI; // TODO: Replace with realAPI when implemented
  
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

