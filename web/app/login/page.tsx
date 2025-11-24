'use client';

// Login page: username/password form

import { useState } from 'react';
import Link from 'next/link';
import { useAuth } from '@/auth/AuthContext';
import { BandSmithLogo } from '@/components/BandSmithLogo';

export default function LoginPage() {
  const { login, isLoading } = useAuth();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      await login({ username, password });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed');
      setIsSubmitting(false);
    }
  };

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
          Welcome to BandSmith
        </h1>
        <p style={{
          color: '#6B7280',
          textAlign: 'center',
          marginBottom: '2rem',
        }}>
          Sign in to continue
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
              data-testid="username-input"
              style={{
                width: '100%',
                padding: '0.75rem',
                borderRadius: '6px',
                border: '1px solid #D1D5DB',
                fontSize: '1rem',
                boxSizing: 'border-box',
              }}
              placeholder="Enter your username"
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
              data-testid="password-input"
              style={{
                width: '100%',
                padding: '0.75rem',
                borderRadius: '6px',
                border: '1px solid #D1D5DB',
                fontSize: '1rem',
                boxSizing: 'border-box',
              }}
              placeholder="Enter your password"
            />
          </div>

          <button
            type="submit"
            disabled={isSubmitting || isLoading}
            data-testid="login-button"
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
            {isSubmitting || isLoading ? 'Logging in...' : 'Login'}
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
            marginBottom: '1rem',
          }}>
            Don't have an account?{' '}
            <Link
              href="/register"
              style={{
                color: '#053365',
                fontWeight: '600',
                textDecoration: 'none',
              }}
            >
              Create an account
            </Link>
          </p>
        </div>

        <div style={{
          marginTop: '1rem',
          padding: '1rem',
          background: '#F3F4F6',
          borderRadius: '6px',
          fontSize: '0.875rem',
          color: '#6B7280',
        }}>
          <p style={{ margin: 0, fontWeight: '600', marginBottom: '0.5rem' }}>Test accounts:</p>
          <p style={{ margin: 0 }}>Admin: username starts with "admin" (e.g., admin1)</p>
          <p style={{ margin: 0 }}>Learner: any other username (e.g., learner1)</p>
        </div>
      </div>
    </div>
  );
}

