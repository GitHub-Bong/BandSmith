'use client';

// Results page for a single run
// Shows scores and tips for all completed parts

import { useState, useEffect, useRef, useCallback } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { useApi } from '@/api/provider';
import { useAuth } from '@/auth/AuthContext';
import { ProtectedRoute } from '@/auth/ProtectedRoute';
import { PartScoresCard } from '@/components/PartScoresCard';
import type { GetResultResponse, PartResult } from '@/api/contracts';

const POLL_INTERVAL_MS = 2000; // 2 seconds
const MAX_POLL_TIME_MS = 5 * 60 * 1000; // 5 minutes max polling time

function ResultPageContent() {
  const params = useParams();
  const router = useRouter();
  const api = useApi();
  const { isAdmin } = useAuth();
  const runId = params.id as string;

  const [result, setResult] = useState<GetResultResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isPolling, setIsPolling] = useState(false);
  const pollingRef = useRef<NodeJS.Timeout | null>(null);
  const pollStartTimeRef = useRef<number | null>(null);

  // Check if result is complete (has at least one part with scores)
  const isComplete = useCallback((result: GetResultResponse | null): boolean => {
    if (!result || result.parts.length === 0) {
      return false;
    }
    // Consider complete if we have at least one part with scores (even if overall is 0)
    return result.parts.some(part => part.scores && typeof part.scores.overall === 'number');
  }, []);

  // Stop polling
  const stopPolling = useCallback(() => {
    if (pollingRef.current) {
      clearInterval(pollingRef.current);
      pollingRef.current = null;
    }
    setIsPolling(false);
    pollStartTimeRef.current = null;
  }, []);

  // Fetch result
  const fetchResult = useCallback(async () => {
    try {
      const data = await api.runs.getResult(runId);
      setResult(data);
      setError(null);
      return data;
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to load results';
      setError(errorMessage);
      setResult(null);
      throw err;
    } finally {
      setLoading(false);
    }
  }, [api, runId]);

  // Start polling
  const startPolling = useCallback(() => {
    if (pollingRef.current) {
      clearInterval(pollingRef.current);
    }
    
    setIsPolling(true);
    pollStartTimeRef.current = Date.now();
    
    pollingRef.current = setInterval(async () => {
      try {
        // Check if we've exceeded max polling time
        if (pollStartTimeRef.current && Date.now() - pollStartTimeRef.current > MAX_POLL_TIME_MS) {
          stopPolling();
          setError('Evaluation is taking longer than expected. Please check back later or contact support.');
          return;
        }
        
        const data = await fetchResult();
        // Stop polling if we have complete results
        if (isComplete(data)) {
          stopPolling();
        }
      } catch (err) {
        // On error, stop polling
        stopPolling();
      }
    }, POLL_INTERVAL_MS);
  }, [fetchResult, isComplete, stopPolling]);

  // Initial load and polling logic
  useEffect(() => {
    const loadInitial = async () => {
      try {
        const data = await fetchResult();
        // Start polling if not complete
        if (!isComplete(data)) {
          startPolling();
        }
      } catch (err) {
        // Error already handled in fetchResult
      }
    };

    if (runId) {
      loadInitial();
    }

    // Cleanup polling on unmount
    return () => {
      stopPolling();
    };
  }, [runId, fetchResult, isComplete, startPolling, stopPolling]);

  // Calculate overall band (average of all parts' overall scores)
  const calculateOverallBand = (): number | null => {
    if (!result || result.parts.length === 0) {
      return null;
    }
    const sum = result.parts.reduce((acc, part) => acc + part.scores.overall, 0);
    return sum / result.parts.length;
  };

  // Format timestamp
  const formatTimestamp = (isoString: string): string => {
    try {
      const date = new Date(isoString);
      return date.toLocaleString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      });
    } catch {
      return isoString;
    }
  };

  const overallBand = calculateOverallBand();
  const hasResults = result && result.parts.length > 0;
  const complete = isComplete(result);

  return (
    <div style={{
      minHeight: '100vh',
      background: 'linear-gradient(to bottom, #F3F4F6, #FFFFFF)',
      padding: '2rem',
    }}>
      <div style={{
        maxWidth: '900px',
        margin: '0 auto',
      }}>
        {/* Header */}
        <div style={{
          marginBottom: '2rem',
        }}>
          <h1 
            data-testid="results-header"
            style={{
              fontSize: '2rem',
              fontWeight: '700',
              color: '#1F2937',
              marginBottom: '0.5rem',
            }}
          >
            Speaking Test Results
          </h1>
          {result && (
            <p style={{
              color: '#6B7280',
              fontSize: '0.875rem',
            }}>
              Last updated: {formatTimestamp(result.updatedAt)}
            </p>
          )}
        </div>

        {/* Overall Summary */}
        {complete && overallBand !== null && (
          <div style={{
            background: 'white',
            borderRadius: '12px',
            padding: '2rem',
            boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
            marginBottom: '2rem',
            textAlign: 'center',
          }}>
            <div style={{
              color: '#6B7280',
              fontSize: '0.875rem',
              fontWeight: '600',
              marginBottom: '0.5rem',
              textTransform: 'uppercase',
              letterSpacing: '0.05em',
            }}>
              Overall Band Score
            </div>
            <div style={{
              color: '#053365',
              fontSize: '4rem',
              fontWeight: '700',
              lineHeight: 1,
            }}>
              {overallBand.toFixed(1)}
            </div>
          </div>
        )}

        {/* Loading State */}
        {loading && (
          <div 
            data-testid="results-loading"
            style={{
              background: 'white',
              borderRadius: '12px',
              padding: '3rem',
              boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
              textAlign: 'center',
            }}
          >
            <div style={{
              color: '#053365',
              fontSize: '1.25rem',
              fontWeight: '600',
              marginBottom: '1rem',
            }}>
              Evaluating your answers…
            </div>
            <div style={{
              color: '#6B7280',
              fontSize: '0.875rem',
            }}>
              Please wait while we process your recordings.
            </div>
          </div>
        )}

        {/* Polling State */}
        {!loading && isPolling && !complete && (
          <div style={{
            background: 'white',
            borderRadius: '12px',
            padding: '2rem',
            boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
            textAlign: 'center',
            marginBottom: '2rem',
          }}>
            <div style={{
              color: '#053365',
              fontSize: '1.25rem',
              fontWeight: '600',
              marginBottom: '1rem',
            }}>
              Evaluating your answers…
            </div>
            <div style={{
              color: '#6B7280',
              fontSize: '0.875rem',
              marginBottom: '1rem',
            }}>
              Still processing, please wait…
            </div>
            {pollStartTimeRef.current && (
              <div style={{
                color: '#9CA3AF',
                fontSize: '0.75rem',
                fontStyle: 'italic',
              }}>
                This may take a few minutes. The page will update automatically when results are ready.
              </div>
            )}
          </div>
        )}

        {/* Error State */}
        {error && (
          <div style={{
            background: 'white',
            borderRadius: '12px',
            padding: '3rem',
            boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
            textAlign: 'center',
            marginBottom: '2rem',
          }}>
            <div style={{
              color: '#DC2626',
              fontSize: '1.25rem',
              fontWeight: '600',
              marginBottom: '1rem',
            }}>
              Error Loading Results
            </div>
            <div style={{
              color: '#6B7280',
              fontSize: '0.875rem',
              marginBottom: '2rem',
            }}>
              {error}
            </div>
            <button
              onClick={() => {
                if (isAdmin()) {
                  router.push('/admin/banks');
                } else {
                  router.push('/runner/p1');
                }
              }}
              style={{
                background: '#053365',
                color: 'white',
                border: 'none',
                padding: '0.75rem 1.5rem',
                borderRadius: '8px',
                fontSize: '1rem',
                fontWeight: '600',
                cursor: 'pointer',
              }}
            >
              Back to Home
            </button>
          </div>
        )}

        {/* Results */}
        {!loading && !error && hasResults && (
          <div>
            {result.parts.map((part) => (
              <PartScoresCard key={part.n} partResult={part} />
            ))}
          </div>
        )}

        {/* Show results even if polling (partial results) */}
        {!loading && !error && hasResults && isPolling && (
          <div style={{
            marginTop: '1rem',
            padding: '1rem',
            background: '#FEF3C7',
            borderRadius: '8px',
            color: '#92400E',
            fontSize: '0.875rem',
            textAlign: 'center',
          }}>
            Some results are available. Still waiting for remaining parts...
          </div>
        )}

        {/* No Results State */}
        {!loading && !error && !hasResults && complete && (
          <div style={{
            background: 'white',
            borderRadius: '12px',
            padding: '3rem',
            boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
            textAlign: 'center',
          }}>
            <div style={{
              color: '#6B7280',
              fontSize: '1rem',
            }}>
              No results available yet. Please complete a speaking test first.
            </div>
          </div>
        )}

        {/* Navigation Button */}
        {!loading && (
          <div style={{
            marginTop: '2rem',
            textAlign: 'center',
          }}>
            <button
              onClick={() => {
                if (isAdmin()) {
                  router.push('/admin/banks');
                } else {
                  router.push('/runner/p1');
                }
              }}
              style={{
                background: '#F3F4F6',
                color: '#374151',
                border: 'none',
                padding: '0.75rem 1.5rem',
                borderRadius: '8px',
                fontSize: '1rem',
                fontWeight: '600',
                cursor: 'pointer',
              }}
            >
              {isAdmin() ? 'Back to Admin' : 'Back to Practice'}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

export default function ResultPage() {
  return (
    <ProtectedRoute>
      <ResultPageContent />
    </ProtectedRoute>
  );
}


