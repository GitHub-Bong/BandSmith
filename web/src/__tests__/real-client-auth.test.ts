/**
 * @jest-environment jsdom
 */

/// <reference types="jest" />
import '@testing-library/jest-dom';
import { expect } from '@jest/globals';
import { realAPI } from '@/api/realClient';
import { get, post } from '@/api/httpClient';

// Mock the HTTP client
jest.mock('@/api/httpClient', () => ({
  get: jest.fn(),
  post: jest.fn(),
}));

describe('Real API Client - Auth', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    localStorage.clear();
  });

  describe('login', () => {
    it('should call POST /auth/login and return token, role, and user', async () => {
      const mockResponse: { token: string; role: string; user: { id: string; username: string } } = {
        token: 'test-token-123',
        role: 'LEARNER',
        user: {
          id: 'user-123',
          username: 'testuser',
        },
      };

      (post as jest.Mock).mockResolvedValue(mockResponse);

      const result = await realAPI.auth.login({
        username: 'testuser',
        password: 'password123',
      });

      expect(post).toHaveBeenCalledWith(
        '/auth/login',
        { username: 'testuser', password: 'password123' },
        { auth: false }
      );

      expect(result).toEqual(mockResponse);
      expect(result.token).toBe('test-token-123');
      expect(result.role).toBe('LEARNER');
      expect(result.user.username).toBe('testuser');
    });

    it('should throw error on failed login', async () => {
      (post as jest.Mock).mockRejectedValue(new Error('Invalid credentials'));

      await expect(
        realAPI.auth.login({
          username: 'testuser',
          password: 'wrong',
        })
      ).rejects.toThrow('Invalid credentials');
    });
  });

  describe('register', () => {
    it('should call POST /auth/register and return token, role, and user', async () => {
      const mockResponse: { token: string; role: 'LEARNER'; user: { id: string; username: string; role: 'LEARNER' } } = {
        token: 'test-token-456',
        role: 'LEARNER',
        user: {
          id: 'user-456',
          username: 'newuser',
          role: 'LEARNER',
        },
      };

      (post as jest.Mock).mockResolvedValue(mockResponse);

      const result = await realAPI.auth.register({
        username: 'newuser',
        password: 'password123',
        confirmPassword: 'password123',
      });

      expect(post).toHaveBeenCalledWith(
        '/auth/register',
        {
          username: 'newuser',
          password: 'password123',
          confirmPassword: 'password123',
        },
        { auth: false }
      );

      expect(result).toEqual(mockResponse);
      expect(result.role).toBe('LEARNER');
      expect(result.user.role).toBe('LEARNER');
    });
  });
});

