'use client';

// Navigation component with role-based visibility

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useAuth } from '@/auth/AuthContext';
import { useApi } from '@/api/provider';
import { BandSmithLogo } from './BandSmithLogo';

export function Navigation() {
  const { isAuthenticated, isAdmin, logout, user, isLoading } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const api = useApi();
  const [hasCompletedRun, setHasCompletedRun] = useState(false);
  const [checkingRuns, setCheckingRuns] = useState(true);

  // Check if user has completed at least one run (for both learners and admins)
  // Re-check whenever pathname changes to ensure username becomes clickable after first test
  useEffect(() => {
    if (!isLoading && isAuthenticated()) {
      const checkUserRuns = async () => {
        try {
          const runs = await api.runs.getUserRuns();
          setHasCompletedRun(runs.length > 0);
        } catch (err) {
          console.error('Failed to check user runs:', err);
          setHasCompletedRun(false);
        } finally {
          setCheckingRuns(false);
        }
      };
      checkUserRuns();
    } else {
      setCheckingRuns(false);
    }
  }, [isLoading, isAuthenticated, api, pathname]);

  // Don't show navigation on login page or while loading
  if (isLoading || pathname === '/login' || !isAuthenticated()) {
    return null;
  }

  const handleLogout = () => {
    logout();
  };

  const handleUsernameClick = () => {
    if (hasCompletedRun) {
      router.push('/profile');
    }
  };

  return (
    <nav style={{
      background: 'white',
      borderBottom: '1px solid #E5E7EB',
      padding: '1rem 2rem',
      display: 'flex',
      justifyContent: 'space-between',
      alignItems: 'center',
    }}>
      <div style={{
        display: 'flex',
        gap: '2rem',
        alignItems: 'center',
      }}>
        <Link
          href="/runner/p1"
          style={{
            textDecoration: 'none',
            display: 'flex',
            alignItems: 'center',
          }}
        >
          <BandSmithLogo size="medium" />
        </Link>
        <div style={{
          display: 'flex',
          gap: '1.5rem',
          alignItems: 'center',
        }}>
          <Link
            href="/runner/p1"
            style={{
              color: '#374151',
              textDecoration: 'none',
              fontSize: '0.875rem',
            }}
          >
            Runner
          </Link>
          {isAdmin() && (
            <Link
              href="/admin/banks"
              style={{
                color: '#374151',
                textDecoration: 'none',
                fontSize: '0.875rem',
              }}
            >
              Admin
            </Link>
          )}
        </div>
      </div>
      <div style={{
        display: 'flex',
        gap: '1rem',
        alignItems: 'center',
      }}>
        <button
          onClick={handleUsernameClick}
          disabled={!hasCompletedRun || checkingRuns}
          title={
            !hasCompletedRun 
              ? 'Complete at least one test to access your profile' 
              : 'View your profile'
          }
          style={{
            background: 'transparent',
            border: 'none',
            color: hasCompletedRun ? '#053365' : '#6B7280',
            fontSize: '0.875rem',
            fontWeight: hasCompletedRun ? '600' : '400',
            cursor: hasCompletedRun ? 'pointer' : 'default',
            padding: '0.25rem',
            textDecoration: 'none',
            transition: 'color 0.2s',
          }}
          onMouseEnter={(e) => {
            if (hasCompletedRun) {
              e.currentTarget.style.color = '#042a54';
            }
          }}
          onMouseLeave={(e) => {
            if (hasCompletedRun) {
              e.currentTarget.style.color = '#053365';
            }
          }}
        >
          {user?.username}
        </button>
        <button
          onClick={handleLogout}
          style={{
            background: '#F3F4F6',
            color: '#374151',
            border: 'none',
            padding: '0.5rem 1rem',
            borderRadius: '6px',
            fontSize: '0.875rem',
            fontWeight: '600',
            cursor: 'pointer',
          }}
        >
          Logout
        </button>
      </div>
    </nav>
  );
}

