'use client';

// User profile page with statistics, progress tracking, and test history

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useApi } from '@/api/provider';
import { useAuth } from '@/auth/AuthContext';
import { ProtectedRoute } from '@/auth/ProtectedRoute';
import { StatisticsCard } from '@/components/StatisticsCard';
import { StreakCalendar } from '@/components/StreakCalendar';
import { ProgressChart } from '@/components/ProgressChart';
import { TestHistoryTable } from '@/components/TestHistoryTable';
import type { UserStats, UserRun } from '@/api/contracts';

function ProfilePageContent() {
  const api = useApi();
  const { user, isAdmin } = useAuth();
  const router = useRouter();
  
  const [stats, setStats] = useState<UserStats | null>(null);
  const [runs, setRuns] = useState<UserRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        const [statsData, runsData] = await Promise.all([
          api.runs.getUserStats(),
          api.runs.getUserRuns(),
        ]);
        
        setStats(statsData);
        setRuns(runsData);
        setError(null);
      } catch (err) {
        console.error('Error fetching profile data:', err);
        setError(err instanceof Error ? err.message : 'Failed to load profile data');
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [api]);

  // Identify best and worst performing categories (returns all tied categories)
  const getBestCategories = () => {
    if (!stats || !stats.recentAverages) return [];
    const scores = stats.recentAverages;
    const categories = [
      { name: 'Fluency & Coherence', value: scores.fc || 0 },
      { name: 'Lexical Resource', value: scores.lr || 0 },
      { name: 'Grammar Range & Accuracy', value: scores.gra || 0 },
      { name: 'Pronunciation', value: scores.prn || 0 },
    ];
    
    const maxValue = Math.max(...categories.map(c => c.value));
    return categories.filter(cat => cat.value === maxValue);
  };

  const getWorstCategories = () => {
    if (!stats || !stats.recentAverages) return [];
    const scores = stats.recentAverages;
    const categories = [
      { name: 'Fluency & Coherence', value: scores.fc || 0 },
      { name: 'Lexical Resource', value: scores.lr || 0 },
      { name: 'Grammar Range & Accuracy', value: scores.gra || 0 },
      { name: 'Pronunciation', value: scores.prn || 0 },
    ];
    
    const minValue = Math.min(...categories.map(c => c.value));
    return categories.filter(cat => cat.value === minValue);
  };

  const bestCategories = getBestCategories();
  const worstCategories = getWorstCategories();

  return (
    <div style={{
      minHeight: '100vh',
      background: 'linear-gradient(to bottom, #F3F4F6, #FFFFFF)',
      padding: '2rem',
    }}>
      <div style={{
        maxWidth: '1200px',
        margin: '0 auto',
      }}>
        {/* Header */}
        <div style={{
          marginBottom: '2rem',
        }}>
          <h1 style={{
            fontSize: '2rem',
            fontWeight: '700',
            color: '#1F2937',
            marginBottom: '0.5rem',
          }}>
            My Profile
          </h1>
          <p style={{
            color: '#6B7280',
            fontSize: '0.875rem',
          }}>
            Welcome back, {user?.username}! Track your progress and review your test history.
          </p>
        </div>

        {/* Loading State */}
        {loading && (
          <div style={{
            background: 'white',
            borderRadius: '12px',
            padding: '3rem',
            boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
            textAlign: 'center',
          }}>
            <div style={{
              color: '#053365',
              fontSize: '1.25rem',
              fontWeight: '600',
            }}>
              Loading your profile...
            </div>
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
          }}>
            <div style={{
              color: '#DC2626',
              fontSize: '1.25rem',
              fontWeight: '600',
              marginBottom: '1rem',
            }}>
              Error Loading Profile
            </div>
            <div style={{
              color: '#6B7280',
              fontSize: '0.875rem',
              marginBottom: '2rem',
            }}>
              {error}
            </div>
            <button
              onClick={() => window.location.reload()}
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
              Retry
            </button>
          </div>
        )}

        {/* Profile Content */}
        {!loading && !error && stats && (
          <div style={{
            display: 'flex',
            flexDirection: 'column',
            gap: '2rem',
          }}>
            {/* Statistics Cards */}
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
              gap: '1rem',
            }}>
              <StatisticsCard
                title="Total Tests"
                value={stats.totalTests || 0}
                subtitle="Completed"
                icon={<span style={{ fontSize: '1.5rem' }}>📝</span>}
              />
              <StatisticsCard
                title="Average Score"
                value={(stats.averageScores?.overall || 0).toFixed(1)}
                subtitle="Overall band"
                icon={<span style={{ fontSize: '1.5rem' }}>📊</span>}
                color="#059669"
              />
              <StatisticsCard
                title="Best Score"
                value={(stats.bestScores?.overall || 0).toFixed(1)}
                subtitle="Your highest"
                icon={<span style={{ fontSize: '1.5rem' }}>🏆</span>}
                color="#DC2626"
              />
              <StatisticsCard
                title="Current Streak"
                value={`${stats.streak?.currentStreak || 0} days`}
                subtitle="Keep it up!"
                icon={<span style={{ fontSize: '1.5rem' }}>🔥</span>}
                color="#F59E0B"
              />
            </div>

            {/* Streak Calendar */}
            {stats.streak && (
              <StreakCalendar
                practiceCalendar={Array.isArray(stats.streak.practiceCalendar) ? stats.streak.practiceCalendar : []}
                currentStreak={stats.streak.currentStreak || 0}
                practicesLast30Days={stats.streak.practicesLast30Days || 0}
              />
            )}

            {/* Progress Chart */}
            {stats.chartData && <ProgressChart chartData={stats.chartData} />}

            {/* Performance Breakdown */}
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))',
              gap: '1rem',
            }}>
              <div style={{
                background: 'white',
                borderRadius: '12px',
                padding: '1.5rem',
                boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
              }}>
                <h3 style={{
                  fontSize: '1.125rem',
                  fontWeight: '700',
                  color: '#1F2937',
                  marginBottom: '1rem',
                }}>
                  Recent Performance
                </h3>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#6B7280', fontSize: '0.875rem' }}>Fluency & Coherence</span>
                    <span style={{ fontWeight: '700', color: '#053365' }}>{(stats.recentAverages?.fc || 0).toFixed(1)}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#6B7280', fontSize: '0.875rem' }}>Lexical Resource</span>
                    <span style={{ fontWeight: '700', color: '#053365' }}>{(stats.recentAverages?.lr || 0).toFixed(1)}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#6B7280', fontSize: '0.875rem' }}>Grammar Range</span>
                    <span style={{ fontWeight: '700', color: '#053365' }}>{(stats.recentAverages?.gra || 0).toFixed(1)}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#6B7280', fontSize: '0.875rem' }}>Pronunciation</span>
                    <span style={{ fontWeight: '700', color: '#053365' }}>{(stats.recentAverages?.prn || 0).toFixed(1)}</span>
                  </div>
                </div>
              </div>

              <div style={{
                background: 'white',
                borderRadius: '12px',
                padding: '1.5rem',
                boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
              }}>
                <h3 style={{
                  fontSize: '1.125rem',
                  fontWeight: '700',
                  color: '#1F2937',
                  marginBottom: '1rem',
                }}>
                  Insights
                </h3>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                  {bestCategories.length > 0 && (
                    <div>
                      <div style={{
                        fontSize: '0.75rem',
                        color: '#059669',
                        fontWeight: '600',
                        marginBottom: '0.25rem',
                      }}>
                        💪 STRONGEST SKILL{bestCategories.length > 1 ? 'S' : ''}
                      </div>
                      <div style={{ color: '#374151', fontSize: '0.875rem' }}>
                        {bestCategories.map((cat, idx) => (
                          <div key={cat.name}>
                            {cat.name} ({cat.value.toFixed(1)})
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                  {worstCategories.length > 0 && worstCategories[0].value > 0 && (
                    <div>
                      <div style={{
                        fontSize: '0.75rem',
                        color: '#F59E0B',
                        fontWeight: '600',
                        marginBottom: '0.25rem',
                      }}>
                        📈 FOCUS AREA{worstCategories.length > 1 ? 'S' : ''}
                      </div>
                      <div style={{ color: '#374151', fontSize: '0.875rem' }}>
                        {worstCategories.map((cat, idx) => (
                          <div key={cat.name}>
                            {cat.name} ({cat.value.toFixed(1)})
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                  {stats.improvement && stats.improvement.overall !== undefined && stats.improvement.overall !== 0 && (
                    <div>
                      <div style={{
                        fontSize: '0.75rem',
                        color: stats.improvement.overall > 0 ? '#059669' : '#DC2626',
                        fontWeight: '600',
                        marginBottom: '0.25rem',
                      }}>
                        {stats.improvement.overall > 0 ? '📈 IMPROVING' : '📉 NEEDS ATTENTION'}
                      </div>
                      <div style={{ color: '#374151', fontSize: '0.875rem' }}>
                        {stats.improvement.overall > 0 ? '+' : ''}{stats.improvement.overall.toFixed(1)} points this month
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Test History */}
            <TestHistoryTable runs={runs} />

            {/* Actions */}
            <div style={{
              display: 'flex',
              justifyContent: 'center',
              gap: '1rem',
              marginTop: '1rem',
            }}>
              {isAdmin() && (
                <button
                  onClick={() => router.push('/admin/banks')}
                  style={{
                    background: '#F3F4F6',
                    color: '#374151',
                    border: '2px solid #E5E7EB',
                    padding: '0.75rem 2rem',
                    borderRadius: '8px',
                    fontSize: '1rem',
                    fontWeight: '600',
                    cursor: 'pointer',
                    transition: 'all 0.2s',
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.background = '#E5E7EB';
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.background = '#F3F4F6';
                  }}
                >
                  Back to Admin
                </button>
              )}
              <button
                onClick={() => router.push('/runner')}
                style={{
                  background: '#053365',
                  color: 'white',
                  border: 'none',
                  padding: '0.75rem 2rem',
                  borderRadius: '8px',
                  fontSize: '1rem',
                  fontWeight: '600',
                  cursor: 'pointer',
                  transition: 'background 0.2s',
                }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.background = '#042a54';
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.background = '#053365';
                }}
              >
                Start New Practice
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default function ProfilePage() {
  return (
    <ProtectedRoute>
      <ProfilePageContent />
    </ProtectedRoute>
  );
}

