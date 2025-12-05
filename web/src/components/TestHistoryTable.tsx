'use client';

// Sortable table showing past test results

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import type { UserRun } from '@/api/contracts';

interface TestHistoryTableProps {
  runs: UserRun[];
}

type SortField = 'date' | 'score';
type SortDirection = 'asc' | 'desc';

export function TestHistoryTable({ runs }: TestHistoryTableProps) {
  const router = useRouter();
  const [sortField, setSortField] = useState<SortField>('date');
  const [sortDirection, setSortDirection] = useState<SortDirection>('desc');

  // Format date for display
  const formatDate = (isoString: string) => {
    const date = new Date(isoString);
    return date.toLocaleString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  // Sort runs
  const sortedRuns = [...runs].sort((a, b) => {
    let comparison = 0;
    
    if (sortField === 'date') {
      comparison = new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime();
    } else if (sortField === 'score') {
      const scoreA = a.overallScore ?? 0;
      const scoreB = b.overallScore ?? 0;
      comparison = scoreA - scoreB;
    }
    
    return sortDirection === 'asc' ? comparison : -comparison;
  });

  // Handle sort
  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortDirection('desc');
    }
  };

  // Handle row click
  const handleRowClick = (runId: string) => {
    router.push(`/runs/${runId}/result`);
  };

  if (runs.length === 0) {
    return (
      <div style={{
        background: 'white',
        borderRadius: '12px',
        padding: '3rem',
        boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
        textAlign: 'center',
        color: '#9CA3AF',
      }}>
        No test history yet. Complete your first test to see it here!
      </div>
    );
  }

  return (
    <div style={{
      background: 'white',
      borderRadius: '12px',
      padding: '2rem',
      boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
    }}>
      <h2 style={{
        fontSize: '1.5rem',
        fontWeight: '700',
        color: '#1F2937',
        marginBottom: '1.5rem',
      }}>
        Test History
      </h2>

      <div style={{
        overflowX: 'auto',
      }}>
        <table style={{
          width: '100%',
          borderCollapse: 'collapse',
        }}>
          <thead>
            <tr style={{
              borderBottom: '2px solid #E5E7EB',
            }}>
              <th
                onClick={() => handleSort('date')}
                style={{
                  padding: '1rem',
                  textAlign: 'left',
                  fontSize: '0.875rem',
                  fontWeight: '600',
                  color: '#6B7280',
                  textTransform: 'uppercase',
                  letterSpacing: '0.05em',
                  cursor: 'pointer',
                  userSelect: 'none',
                }}
              >
                Date {sortField === 'date' && (sortDirection === 'asc' ? '↑' : '↓')}
              </th>
              <th
                onClick={() => handleSort('score')}
                style={{
                  padding: '1rem',
                  textAlign: 'left',
                  fontSize: '0.875rem',
                  fontWeight: '600',
                  color: '#6B7280',
                  textTransform: 'uppercase',
                  letterSpacing: '0.05em',
                  cursor: 'pointer',
                  userSelect: 'none',
                }}
              >
                Overall Score {sortField === 'score' && (sortDirection === 'asc' ? '↑' : '↓')}
              </th>
              <th style={{
                padding: '1rem',
                textAlign: 'left',
                fontSize: '0.875rem',
                fontWeight: '600',
                color: '#6B7280',
                textTransform: 'uppercase',
                letterSpacing: '0.05em',
              }}>
                Parts Completed
              </th>
              <th style={{
                padding: '1rem',
                textAlign: 'left',
                fontSize: '0.875rem',
                fontWeight: '600',
                color: '#6B7280',
                textTransform: 'uppercase',
                letterSpacing: '0.05em',
              }}>
                Status
              </th>
              <th style={{
                padding: '1rem',
                textAlign: 'right',
                fontSize: '0.875rem',
                fontWeight: '600',
                color: '#6B7280',
                textTransform: 'uppercase',
                letterSpacing: '0.05em',
              }}>
                Action
              </th>
            </tr>
          </thead>
          <tbody>
            {sortedRuns.map((run) => (
              <tr
                key={run.id}
                style={{
                  borderBottom: '1px solid #E5E7EB',
                  cursor: 'pointer',
                  transition: 'background 0.2s',
                }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.background = '#F9FAFB';
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.background = 'white';
                }}
                onClick={() => handleRowClick(run.id)}
              >
                <td style={{
                  padding: '1rem',
                  fontSize: '0.875rem',
                  color: '#374151',
                }}>
                  {formatDate(run.createdAt)}
                </td>
                <td style={{
                  padding: '1rem',
                  fontSize: '1.25rem',
                  fontWeight: '700',
                  color: '#053365',
                }}>
                  {run.overallScore != null ? run.overallScore.toFixed(1) : '—'}
                </td>
                <td style={{
                  padding: '1rem',
                  fontSize: '0.875rem',
                  color: '#374151',
                }}>
                  {run.partsCompleted ?? 0}
                </td>
                <td style={{
                  padding: '1rem',
                  fontSize: '0.875rem',
                }}>
                  <span style={{
                    padding: '0.25rem 0.75rem',
                    borderRadius: '9999px',
                    fontSize: '0.75rem',
                    fontWeight: '600',
                    background: run.status === 'done' ? '#D1FAE5' : '#FEF3C7',
                    color: run.status === 'done' ? '#065F46' : '#92400E',
                  }}>
                    {run.status === 'done' ? 'Completed' : run.status}
                  </span>
                </td>
                <td style={{
                  padding: '1rem',
                  textAlign: 'right',
                }}>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleRowClick(run.id);
                    }}
                    style={{
                      padding: '0.5rem 1rem',
                      borderRadius: '6px',
                      fontSize: '0.875rem',
                      fontWeight: '600',
                      background: '#053365',
                      color: 'white',
                      border: 'none',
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
                    View Details
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

