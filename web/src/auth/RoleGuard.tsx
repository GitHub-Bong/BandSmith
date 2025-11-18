'use client';

// RoleGuard: requires ADMIN for admin routes

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from './AuthContext';

interface RoleGuardProps {
  children: React.ReactNode;
  requiredRole?: 'ADMIN' | 'LEARNER';
}

export function RoleGuard({ children, requiredRole = 'ADMIN' }: RoleGuardProps) {
  const { isAdmin, isAuthenticated, isLoading } = useAuth();
  const router = useRouter();
  const [showToast, setShowToast] = useState(false);

  useEffect(() => {
    if (!isLoading) {
      if (!isAuthenticated()) {
        router.push('/login');
      } else if (requiredRole === 'ADMIN' && !isAdmin()) {
        setShowToast(true);
        setTimeout(() => {
          router.push('/login');
        }, 2000);
      }
    }
  }, [isAdmin, isAuthenticated, isLoading, requiredRole, router]);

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

  if (!isAuthenticated()) {
    return null;
  }

  if (requiredRole === 'ADMIN' && !isAdmin()) {
    return (
      <>
        {showToast && (
          <div style={{
            position: 'fixed',
            top: '2rem',
            right: '2rem',
            background: '#DC2626',
            color: 'white',
            padding: '1rem 1.5rem',
            borderRadius: '8px',
            boxShadow: '0 4px 12px rgba(0, 0, 0, 0.15)',
            zIndex: 1000,
          }}>
            Access denied. Admin role required.
          </div>
        )}
      </>
    );
  }

  return <>{children}</>;
}

