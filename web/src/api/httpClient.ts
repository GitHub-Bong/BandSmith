// HTTP client for making API requests to the Django backend
// Handles authentication, error handling, and JSON parsing

import { getApiBaseUrl } from './config';

/**
 * Get the current auth token from localStorage.
 * This is the single source of truth for the auth token.
 */
function getAuthToken(): string | null {
  if (typeof window === 'undefined') {
    return null;
  }
  
  try {
    const authData = localStorage.getItem('auth_data');
    if (!authData) {
      return null;
    }
    const parsed = JSON.parse(authData);
    return parsed.token || null;
  } catch {
    return null;
  }
}

export interface RequestOptions extends RequestInit {
  /**
   * If true, include Authorization header with Bearer token.
   * Defaults to false.
   */
  auth?: boolean;
}

/**
 * Make an HTTP request to the API.
 * 
 * @param path - API endpoint path (e.g., '/auth/login')
 * @param options - Fetch options with optional auth flag
 * @returns Parsed JSON response
 * @throws Error if request fails or response is not ok
 */
export async function request<T>(
  path: string,
  options: RequestOptions = {}
): Promise<T> {
  const baseUrl = getApiBaseUrl();
  const url = `${baseUrl}${path}`;
  
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  };
  
  // Add auth token if requested
  if (options.auth) {
    const token = getAuthToken();
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }
  }
  
  // Add timeout to prevent hanging requests
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 30000); // 30 second timeout
  
  let response: Response;
  try {
    response = await fetch(url, {
      ...options,
      headers,
      signal: controller.signal,
    });
    clearTimeout(timeoutId);
  } catch (error) {
    clearTimeout(timeoutId);
    if (error instanceof Error && error.name === 'AbortError') {
      throw new Error('Request timeout - the server took too long to respond');
    }
    throw error;
  }
  
  // Handle error responses
  if (!response.ok) {
    // Handle 401 Unauthorized - token expired or invalid
    if (response.status === 401 && options.auth) {
      // Clear the expired token from localStorage
      if (typeof window !== 'undefined') {
        localStorage.removeItem('auth_data');
        // Redirect to login page
        // Use window.location instead of router since this is not a React component
        if (window.location.pathname !== '/login') {
          window.location.href = '/login';
        }
      }
    }
    
    // Handle 403 Forbidden - user doesn't have permission
    if (response.status === 403 && options.auth) {
      let errorMessage = 'Forbidden: You do not have permission to access this resource';
      try {
        const errorData = await response.json();
        errorMessage = errorData.error || errorData.detail || errorMessage;
      } catch {
        errorMessage = response.statusText || errorMessage;
      }
      console.error(`403 Forbidden for ${path}:`, errorMessage);
      throw new Error(errorMessage);
    }
    
    let errorMessage = `HTTP ${response.status}`;
    
    try {
      const errorData = await response.json();
      errorMessage = errorData.error || errorData.detail || errorMessage;
      // Log detailed error for debugging
      console.error(`API Error for ${path}:`, {
        status: response.status,
        statusText: response.statusText,
        error: errorData
      });
    } catch {
      // If response is not JSON, use status text
      errorMessage = response.statusText || errorMessage;
      console.error(`API Error for ${path}:`, {
        status: response.status,
        statusText: response.statusText
      });
    }
    
    throw new Error(errorMessage);
  }
  
  // Handle empty responses (e.g., 204 No Content)
  if (response.status === 204 || response.headers.get('content-length') === '0') {
    return {} as T;
  }
  
  // Parse JSON response
  try {
    return await response.json();
  } catch (error) {
    throw new Error('Failed to parse response as JSON');
  }
}

/**
 * GET request helper
 */
export function get<T>(path: string, options: Omit<RequestOptions, 'method' | 'body'> = {}): Promise<T> {
  return request<T>(path, { ...options, method: 'GET' });
}

/**
 * POST request helper
 */
export function post<T>(path: string, data?: unknown, options: Omit<RequestOptions, 'method' | 'body'> = {}): Promise<T> {
  return request<T>(path, {
    ...options,
    method: 'POST',
    body: data ? JSON.stringify(data) : undefined,
  });
}

/**
 * PUT request helper
 */
export function put<T>(path: string, data?: unknown, options: Omit<RequestOptions, 'method' | 'body'> = {}): Promise<T> {
  return request<T>(path, {
    ...options,
    method: 'PUT',
    body: data ? JSON.stringify(data) : undefined,
  });
}

/**
 * DELETE request helper
 */
export function del<T>(path: string, options: Omit<RequestOptions, 'method' | 'body'> = {}): Promise<T> {
  return request<T>(path, { ...options, method: 'DELETE' });
}

