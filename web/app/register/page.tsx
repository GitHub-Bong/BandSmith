'use client';

// Registration page: username/password/confirmPassword form

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { useAuth } from '@/auth/AuthContext';
import { BandSmithLogo } from '@/components/BandSmithLogo';

export default function RegisterPage() {
  const { register, isLoading, isAuthenticated, isAdmin } = useAuth();
  const router = useRouter();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Redirect if already logged in
  useEffect(() => {
    if (!isLoading && isAuthenticated()) {
      // Redirect based on role
      if (isAdmin()) {
        router.push('/admin/banks');
      } else {
        router.push('/runner/p1');
      }
    }
  }, [isLoading, isAuthenticated, isAdmin, router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);

    // Client-side validation
    if (password !== confirmPassword) {
      setError('Passwords do not match');
      setIsSubmitting(false);
      return;
    }

    try {
      await register({ username, password, confirmPassword });
      // Redirect is handled by AuthContext.register()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed');
      setIsSubmitting(false);
    }
  };

  // Show loading state while checking auth
  if (isLoading) {
    return (
      <div style={{
        minHeight: '100vh',
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        color: '#6B7280',
      }}>
        Loading...
      </div>
    );
  }

  // Don't render form if already authenticated (redirect will happen)
  if (isAuthenticated()) {
    return null;
  }

  return (
    <div style={{
      minHeight: '100vh',
      background: 'linear-gradient(to bottom, #F3F4F6, #FFFFFF)',
      display: 'flex',
      justifyContent: 'center',
      alignItems: 'center',
      padding: '2rem',
    }}>
      <div style={{
        background: 'white',
        padding: '3rem',
        borderRadius: '12px',
        boxShadow: '0 4px 12px rgba(0, 0, 0, 0.1)',
        width: '100%',
        maxWidth: '400px',
      }}>
        <div style={{
          display: 'flex',
          justifyContent: 'center',
          marginBottom: '1.5rem',
        }}>
          <BandSmithLogo size="large" />
        </div>
        <h1 style={{
          fontSize: '1.5rem',
          fontWeight: '600',
          color: '#053365',
          marginBottom: '0.5rem',
          textAlign: 'center',
        }}>
          Create Your Account
        </h1>
        <p style={{
          color: '#6B7280',
          textAlign: 'center',
          marginBottom: '2rem',
        }}>
          Sign up to start practicing IELTS Speaking
        </p>

        {error && (
          <div style={{
            background: '#FEE2E2',
            color: '#DC2626',
            padding: '0.75rem',
            borderRadius: '6px',
            marginBottom: '1.5rem',
            fontSize: '0.875rem',
          }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div style={{ marginBottom: '1.5rem' }}>
            <label style={{
              display: 'block',
              fontWeight: '600',
              color: '#374151',
              marginBottom: '0.5rem',
              fontSize: '0.875rem',
            }}>
              Username
            </label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
              disabled={isSubmitting || isLoading}
              data-testid="register-username-input"
              style={{
                width: '100%',
                padding: '0.75rem',
                borderRadius: '6px',
                border: '1px solid #D1D5DB',
                fontSize: '1rem',
                boxSizing: 'border-box',
              }}
              placeholder="Choose a username"
            />
          </div>

          <div style={{ marginBottom: '1.5rem' }}>
            <label style={{
              display: 'block',
              fontWeight: '600',
              color: '#374151',
              marginBottom: '0.5rem',
              fontSize: '0.875rem',
            }}>
              Password
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              disabled={isSubmitting || isLoading}
              data-testid="register-password-input"
              style={{
                width: '100%',
                padding: '0.75rem',
                borderRadius: '6px',
                border: '1px solid #D1D5DB',
                fontSize: '1rem',
                boxSizing: 'border-box',
              }}
              placeholder="Create a password"
            />
          </div>

          <div style={{ marginBottom: '1.5rem' }}>
            <label style={{
              display: 'block',
              fontWeight: '600',
              color: '#374151',
              marginBottom: '0.5rem',
              fontSize: '0.875rem',
            }}>
              Confirm Password
            </label>
            <input
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              required
              disabled={isSubmitting || isLoading}
              data-testid="register-confirm-password-input"
              style={{
                width: '100%',
                padding: '0.75rem',
                borderRadius: '6px',
                border: '1px solid #D1D5DB',
                fontSize: '1rem',
                boxSizing: 'border-box',
              }}
              placeholder="Confirm your password"
            />
          </div>

          <button
            type="submit"
            disabled={isSubmitting || isLoading}
            data-testid="register-button"
            style={{
              width: '100%',
              background: '#053365',
              color: 'white',
              border: 'none',
              padding: '0.75rem',
              borderRadius: '6px',
              fontSize: '1rem',
              fontWeight: '600',
              cursor: isSubmitting || isLoading ? 'not-allowed' : 'pointer',
              opacity: isSubmitting || isLoading ? 0.6 : 1,
            }}
          >
            {isSubmitting || isLoading ? 'Creating account...' : 'Create Account'}
          </button>
        </form>

        <div style={{
          marginTop: '2rem',
          textAlign: 'center',
        }}>
          <p style={{
            color: '#6B7280',
            fontSize: '0.875rem',
            margin: 0,
          }}>
            Already have an account?{' '}
            <Link
              href="/login"
              style={{
                color: '#053365',
                fontWeight: '600',
                textDecoration: 'none',
              }}
            >
              Log in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}

