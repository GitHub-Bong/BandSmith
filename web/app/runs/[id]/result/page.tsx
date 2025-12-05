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

// Overall Band Score Card Component with Tooltip
function OverallBandScoreCard({ 
  overallBand, 
  criterionScores 
}: { 
  overallBand: number; 
  criterionScores: {
    fluency: number | null;
    vocab: number | null;
    grammar: number | null;
    pronunciation: number | null;
  };
}) {
  const [showTooltip, setShowTooltip] = useState(false);

  return (
    <div 
      style={{
        position: 'relative',
        background: 'white',
        borderRadius: '12px',
        padding: '2rem',
        boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
        marginBottom: '2rem',
        textAlign: 'center',
      }}
      onMouseEnter={() => setShowTooltip(true)}
      onMouseLeave={() => setShowTooltip(false)}
    >
      <div style={{
        color: '#6B7280',
        fontSize: '0.875rem',
        fontWeight: '600',
        marginBottom: '0.5rem',
        textTransform: 'uppercase',
        letterSpacing: '0.05em',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap: '0.5rem',
      }}>
        Overall Band Score
        <span style={{
          color: '#9CA3AF',
          fontSize: '0.75rem',
          cursor: 'help',
        }} title="Hover to see how this score is calculated">
          ℹ️
        </span>
      </div>
      <div style={{
        color: '#053365',
        fontSize: '4rem',
        fontWeight: '700',
        lineHeight: 1,
        marginBottom: '2rem',
      }}>
        {overallBand.toFixed(1)}
      </div>

      {/* Criterion Scores Grid */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
        gap: '1.5rem',
        marginTop: '2rem',
        paddingTop: '2rem',
        borderTop: '1px solid #E5E7EB',
      }}>
        <div>
          <div style={{
            color: '#6B7280',
            fontSize: '0.75rem',
            fontWeight: '600',
            marginBottom: '0.5rem',
            textTransform: 'uppercase',
            letterSpacing: '0.05em',
          }}>
            Fluency & Coherence
          </div>
          <div style={{
            color: criterionScores.fluency !== null ? '#053365' : '#9CA3AF',
            fontSize: '2rem',
            fontWeight: '700',
          }}>
            {criterionScores.fluency !== null ? criterionScores.fluency.toFixed(1) : '—'}
          </div>
        </div>
        <div>
          <div style={{
            color: '#6B7280',
            fontSize: '0.75rem',
            fontWeight: '600',
            marginBottom: '0.5rem',
            textTransform: 'uppercase',
            letterSpacing: '0.05em',
          }}>
            Lexical Resource
          </div>
          <div style={{
            color: criterionScores.vocab !== null ? '#053365' : '#9CA3AF',
            fontSize: '2rem',
            fontWeight: '700',
          }}>
            {criterionScores.vocab !== null ? criterionScores.vocab.toFixed(1) : '—'}
          </div>
        </div>
        <div>
          <div style={{
            color: '#6B7280',
            fontSize: '0.75rem',
            fontWeight: '600',
            marginBottom: '0.5rem',
            textTransform: 'uppercase',
            letterSpacing: '0.05em',
          }}>
            Grammar Range & Accuracy
          </div>
          <div style={{
            color: criterionScores.grammar !== null ? '#053365' : '#9CA3AF',
            fontSize: '2rem',
            fontWeight: '700',
          }}>
            {criterionScores.grammar !== null ? criterionScores.grammar.toFixed(1) : '—'}
          </div>
        </div>
        <div>
          <div style={{
            color: '#6B7280',
            fontSize: '0.75rem',
            fontWeight: '600',
            marginBottom: '0.5rem',
            textTransform: 'uppercase',
            letterSpacing: '0.05em',
          }}>
            Pronunciation
          </div>
          <div style={{
            color: criterionScores.pronunciation !== null ? '#053365' : '#9CA3AF',
            fontSize: '2rem',
            fontWeight: '700',
          }}>
            {criterionScores.pronunciation !== null ? criterionScores.pronunciation.toFixed(1) : '—'}
          </div>
        </div>
      </div>

      {/* Tooltip */}
      {showTooltip && (
        <div style={{
          position: 'absolute',
          bottom: '100%',
          left: '50%',
          transform: 'translateX(-50%)',
          marginBottom: '1rem',
          background: '#1F2937',
          color: 'white',
          padding: '1.25rem',
          borderRadius: '8px',
          fontSize: '0.875rem',
          minWidth: '280px',
          boxShadow: '0 4px 12px rgba(0, 0, 0, 0.3)',
          zIndex: 1000,
          pointerEvents: 'none',
        }}>
          <div style={{
            fontWeight: '600',
            marginBottom: '0.75rem',
            fontSize: '0.9375rem',
            borderBottom: '1px solid rgba(255, 255, 255, 0.2)',
            paddingBottom: '0.5rem',
          }}>
            How Overall Band Score is Calculated:
          </div>
          <div style={{
            display: 'flex',
            flexDirection: 'column',
            gap: '0.5rem',
            marginBottom: '0.75rem',
          }}>
            <div style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
            }}>
              <span style={{ color: '#D1D5DB' }}>Fluency & Coherence</span>
              <span style={{ fontWeight: '600', color: '#60A5FA' }}>25%</span>
            </div>
            <div style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
            }}>
              <span style={{ color: '#D1D5DB' }}>Lexical Resource</span>
              <span style={{ fontWeight: '600', color: '#60A5FA' }}>25%</span>
            </div>
            <div style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
            }}>
              <span style={{ color: '#D1D5DB' }}>Grammar Range & Accuracy</span>
              <span style={{ fontWeight: '600', color: '#60A5FA' }}>25%</span>
            </div>
            <div style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
            }}>
              <span style={{ color: '#D1D5DB' }}>Pronunciation</span>
              <span style={{ fontWeight: '600', color: '#60A5FA' }}>25%</span>
            </div>
          </div>
          <div style={{
            paddingTop: '0.75rem',
            borderTop: '1px solid rgba(255, 255, 255, 0.2)',
            fontSize: '0.75rem',
            color: '#9CA3AF',
            fontStyle: 'italic',
          }}>
            The overall band is the average of all four criteria, rounded to the nearest 0.5.
          </div>
        </div>
      )}
    </div>
  );
}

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

  // Check if result is complete (all 3 parts have feedback ready)
  const isComplete = useCallback((result: GetResultResponse | null): boolean => {
    if (!result) {
      return false;
    }
    
    // Check if we have all 3 parts (1, 2, 3)
    const partNumbers = new Set(result.parts.map(p => p.n));
    if (!partNumbers.has(1) || !partNumbers.has(2) || !partNumbers.has(3)) {
      return false;
    }
    
    // Check if all 3 parts have feedback with actual content
    // Feedback is considered ready if the feedback object exists and has at least one non-empty field
    const partsWithFeedback = result.parts.filter(part => {
      if (!part.feedback || part.feedback === null) {
        return false;
      }
      // Check if at least one feedback field has content
      // Handle both string and object formats
      const checkFeedbackField = (field: any): boolean => {
        if (!field) return false;
        if (typeof field === 'string') {
          return field.trim().length > 0;
        }
        if (typeof field === 'object') {
          // Check if it has mistakes or suggestions
          const mistakes = field.mistakes || [];
          const suggestions = field.suggestions || [];
          return mistakes.length > 0 || suggestions.length > 0;
        }
        return false;
      };
      
      const hasContent = 
        checkFeedbackField(part.feedback.fluency) ||
        checkFeedbackField(part.feedback.vocab) ||
        checkFeedbackField(part.feedback.grammar) ||
        checkFeedbackField(part.feedback.pronunciation) ||
        (Array.isArray(part.feedback.mistakes) && part.feedback.mistakes.length > 0) ||
        (Array.isArray(part.feedback.suggestions) && part.feedback.suggestions.length > 0);
      return hasContent;
    });
    
    // All 3 parts must have feedback with content
    return partsWithFeedback.length === 3;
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

  // Use overallBand from API response (v2.0)
  const overallBand = result?.overallBand ?? null;

  // Calculate overall criterion scores by averaging across all parts
  const calculateOverallCriterionScores = () => {
    if (!result || !result.parts || result.parts.length === 0) {
      return {
        fluency: null,
        vocab: null,
        grammar: null,
        pronunciation: null,
      };
    }

    const fluencyScores: number[] = [];
    const vocabScores: number[] = [];
    const grammarScores: number[] = [];
    const pronunciationScores: number[] = [];

    result.parts.forEach(part => {
      if (part.bands.fluency !== null) {
        fluencyScores.push(part.bands.fluency);
      }
      if (part.bands.vocab !== null) {
        vocabScores.push(part.bands.vocab);
      }
      if (part.bands.grammar !== null) {
        grammarScores.push(part.bands.grammar);
      }
      if (part.bands.pronunciation !== null) {
        pronunciationScores.push(part.bands.pronunciation);
      }
    });

    const average = (scores: number[]) => {
      if (scores.length === 0) return null;
      const sum = scores.reduce((acc, score) => acc + score, 0);
      return sum / scores.length;
    };

    return {
      fluency: average(fluencyScores),
      vocab: average(vocabScores),
      grammar: average(grammarScores),
      pronunciation: average(pronunciationScores),
    };
  };

  const overallCriterionScores = calculateOverallCriterionScores();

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

  const hasResults = result && result.parts && result.parts.length > 0;
  const complete = isComplete(result);
  
  // Show results even if feedback isn't complete - just show what we have
  // Also show if we have any bands data, even if parts array is empty (might be processing)
  const shouldShowResults = hasResults && (
    complete || 
    (result.parts && result.parts.some(p => p.bands && (p.bands.overall !== null || p.bands.fluency !== null)))
  );
  
  // Debug logging
  if (result) {
    console.log('Result data:', {
      partsCount: result.parts?.length || 0,
      overallBand: result.overallBand,
      hasResults,
      complete,
      shouldShowResults,
      parts: result.parts?.map(p => ({ n: p.n, hasBands: !!p.bands, hasFeedback: !!p.feedback }))
    });
  }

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
          <>
            <OverallBandScoreCard 
              overallBand={overallBand} 
              criterionScores={overallCriterionScores}
            />
            
            {/* Overall Feedback Section */}
            {result?.runFeedback?.overallComment && (
              <div style={{
                background: 'white',
                borderRadius: '12px',
                padding: '2rem',
                boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
                marginBottom: '2rem',
                borderLeft: '4px solid #053365',
              }}>
                <h3 style={{
                  color: '#053365',
                  fontSize: '1.25rem',
                  fontWeight: '700',
                  marginBottom: '0.5rem',
                }}>
                  Overall Feedback
                </h3>
                <div style={{
                  marginBottom: '1rem',
                  padding: '0.5rem 0.75rem',
                  background: '#FEF3C7',
                  borderRadius: '6px',
                  fontSize: '0.75rem',
                  color: '#92400E',
                  fontWeight: '500',
                }}>
                  📊 Combined feedback across all parts
                </div>
                <div style={{
                  color: '#374151',
                  fontSize: '1rem',
                  lineHeight: '1.8',
                  whiteSpace: 'pre-wrap',
                }}>
                  {result.runFeedback.overallComment}
                </div>
              </div>
            )}
          </>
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
                  router.push('/runner');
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

        {/* No Data State - Run exists but has no PartAttempts */}
        {!loading && !error && result && (!result.parts || result.parts.length === 0) && !isPolling && (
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
              No Results Available
            </div>
            <div style={{
              color: '#6B7280',
              fontSize: '0.875rem',
              marginBottom: '2rem',
            }}>
              This test run has no recorded attempts. The audio may not have been submitted or processed.
            </div>
            <button
              onClick={() => router.push('/runner')}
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
              Start New Test
            </button>
          </div>
        )}

        {/* Results */}
        {!loading && !error && shouldShowResults && (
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
                  router.push('/runner');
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


