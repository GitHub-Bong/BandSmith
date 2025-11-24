/**
 * @jest-environment jsdom
 */

/// <reference types="jest" />
import '@testing-library/jest-dom';
import { expect } from '@jest/globals';
import { getApiMode, getApiBaseUrl } from '@/api/config';

describe('API Config', () => {
  const originalEnv = process.env;

  beforeEach(() => {
    jest.resetModules();
    process.env = { ...originalEnv };
  });

  afterEach(() => {
    process.env = originalEnv;
  });

  describe('getApiMode', () => {
    it('should return MOCK by default', () => {
      delete process.env.NEXT_PUBLIC_API_MODE;
      expect(getApiMode()).toBe('MOCK');
    });

    it('should return MOCK when set to MOCK', () => {
      process.env.NEXT_PUBLIC_API_MODE = 'MOCK';
      expect(getApiMode()).toBe('MOCK');
    });

    it('should return REAL when set to REAL', () => {
      process.env.NEXT_PUBLIC_API_MODE = 'REAL';
      expect(getApiMode()).toBe('REAL');
    });

    it('should be case-insensitive', () => {
      process.env.NEXT_PUBLIC_API_MODE = 'real';
      expect(getApiMode()).toBe('REAL');
      
      process.env.NEXT_PUBLIC_API_MODE = 'mock';
      expect(getApiMode()).toBe('MOCK');
    });

    it('should default to MOCK for invalid values', () => {
      process.env.NEXT_PUBLIC_API_MODE = 'INVALID';
      expect(getApiMode()).toBe('MOCK');
    });
  });

  describe('getApiBaseUrl', () => {
    it('should return default URL when not set', () => {
      delete process.env.NEXT_PUBLIC_API_BASE_URL;
      expect(getApiBaseUrl()).toBe('http://localhost:8000');
    });

    it('should return custom URL when set', () => {
      process.env.NEXT_PUBLIC_API_BASE_URL = 'http://api.example.com';
      expect(getApiBaseUrl()).toBe('http://api.example.com');
    });
  });
});

