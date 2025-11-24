/**
 * @jest-environment jsdom
 */

import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useRouter } from 'next/navigation';
import RegisterPage from '@/app/register/page';
import { AuthProvider } from '@/auth/AuthContext';
import { ApiProvider } from '@/api/provider';

// Mock next/navigation
jest.mock('next/navigation', () => ({
  useRouter: jest.fn(),
}));

// Mock the API provider to use MOCK mode
process.env.NEXT_PUBLIC_API_MODE = 'MOCK';

describe('RegisterPage', () => {
  const mockPush = jest.fn();
  
  beforeEach(() => {
    jest.clearAllMocks();
    (useRouter as jest.Mock).mockReturnValue({
      push: mockPush,
    });
    // Clear localStorage
    localStorage.clear();
  });

  const renderWithProviders = (component: React.ReactElement) => {
    return render(
      <ApiProvider>
        <AuthProvider>
          {component}
        </AuthProvider>
      </ApiProvider>
    );
  };

  it('should render registration form', () => {
    renderWithProviders(<RegisterPage />);
    
    expect(screen.getByText('Create Your Account')).toBeInTheDocument();
    expect(screen.getByTestId('register-username-input')).toBeInTheDocument();
    expect(screen.getByTestId('register-password-input')).toBeInTheDocument();
    expect(screen.getByTestId('register-confirm-password-input')).toBeInTheDocument();
    expect(screen.getByTestId('register-button')).toBeInTheDocument();
  });

  it('should successfully register and redirect to /runner/p1', async () => {
    const user = userEvent.setup();
    renderWithProviders(<RegisterPage />);
    
    // Fill form
    await user.type(screen.getByTestId('register-username-input'), 'newuser');
    await user.type(screen.getByTestId('register-password-input'), 'password123');
    await user.type(screen.getByTestId('register-confirm-password-input'), 'password123');
    
    // Submit form
    await user.click(screen.getByTestId('register-button'));
    
    // Wait for redirect
    await waitFor(() => {
      expect(mockPush).toHaveBeenCalledWith('/runner/p1');
    }, { timeout: 2000 });
    
    // Verify user is stored in localStorage
    const authData = JSON.parse(localStorage.getItem('auth_data') || '{}');
    expect(authData.user.username).toBe('newuser');
    expect(authData.role).toBe('LEARNER');
  });

  it('should show error when passwords do not match', async () => {
    const user = userEvent.setup();
    renderWithProviders(<RegisterPage />);
    
    // Fill form with mismatched passwords
    await user.type(screen.getByTestId('register-username-input'), 'newuser');
    await user.type(screen.getByTestId('register-password-input'), 'password123');
    await user.type(screen.getByTestId('register-confirm-password-input'), 'different');
    
    // Submit form
    await user.click(screen.getByTestId('register-button'));
    
    // Wait for error message
    await waitFor(() => {
      expect(screen.getByText('Passwords do not match')).toBeInTheDocument();
    });
    
    // Should not redirect
    expect(mockPush).not.toHaveBeenCalled();
  });

  it('should show error when username already exists', async () => {
    const user = userEvent.setup();
    
    // First, register a user
    renderWithProviders(<RegisterPage />);
    await user.type(screen.getByTestId('register-username-input'), 'existinguser');
    await user.type(screen.getByTestId('register-password-input'), 'password123');
    await user.type(screen.getByTestId('register-confirm-password-input'), 'password123');
    await user.click(screen.getByTestId('register-button'));
    
    // Wait for first registration to complete
    await waitFor(() => {
      expect(mockPush).toHaveBeenCalled();
    });
    
    // Clear the push mock and try to register again with same username
    mockPush.mockClear();
    renderWithProviders(<RegisterPage />);
    
    await user.type(screen.getByTestId('register-username-input'), 'existinguser');
    await user.type(screen.getByTestId('register-password-input'), 'password123');
    await user.type(screen.getByTestId('register-confirm-password-input'), 'password123');
    await user.click(screen.getByTestId('register-button'));
    
    // Wait for error message
    await waitFor(() => {
      expect(screen.getByText(/username already exists/i)).toBeInTheDocument();
    });
    
    // Should not redirect
    expect(mockPush).not.toHaveBeenCalled();
  });

  it('should show link to login page', () => {
    renderWithProviders(<RegisterPage />);
    
    const loginLink = screen.getByText('Log in');
    expect(loginLink).toBeInTheDocument();
    expect(loginLink.closest('a')).toHaveAttribute('href', '/login');
  });
});

