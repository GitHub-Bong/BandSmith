// API configuration helper
// Centralizes API mode and base URL configuration

export type ApiMode = 'MOCK' | 'REAL';

/**
 * Get the current API mode from environment variable.
 * Defaults to 'MOCK' if not set.
 */
export function getApiMode(): ApiMode {
  const mode = process.env.NEXT_PUBLIC_API_MODE?.toUpperCase();
  return (mode === 'REAL' || mode === 'MOCK') ? mode : 'MOCK';
}

/**
 * Get the API base URL from environment variable.
 * Defaults to 'http://localhost:8000' for development.
 */
export function getApiBaseUrl(): string {
  return process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';
}

