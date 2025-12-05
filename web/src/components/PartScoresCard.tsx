'use client';

// Component to display scores and feedback for a single part

import type { PartResult } from '@/api/contracts';

interface PartScoresCardProps {
  partResult: PartResult;
}

const BAND_METRICS: Record<string, Array<{ metric: string; weight: number }>> = {
  fluency: [
    { metric: 'Fluency Score', weight: 80 },
    { metric: 'Topic Score', weight: 20 },
  ],
  vocab: [
    { metric: 'Vocabulary Score', weight: 85 },
    { metric: 'Topic Score', weight: 15 },
  ],
  grammar: [
    { metric: 'Grammar Score', weight: 80 },
    { metric: 'Accuracy Score', weight: 20 },
  ],
  pronunciation: [
    { metric: 'Pronunciation Score', weight: 70 },
    { metric: 'Accuracy Score', weight: 20 },
    { metric: 'Prosody Score', weight: 10 },
  ],
  overall: [
    { metric: 'Fluency & Coherence', weight: 25 },
    { metric: 'Lexical Resource', weight: 25 },
    { metric: 'Grammar Range & Accuracy', weight: 25 },
    { metric: 'Pronunciation', weight: 25 },
  ],
};

export function PartScoresCard({ partResult }: PartScoresCardProps) {
  const { n, bands, scores, issues, stats, feedback } = partResult;

  // Extract feedback - handle criterion-based format (fluency, vocab, grammar, pronunciation)
  const feedbackItems: Array<{ criterion: string; label: string; text: string }> = [];
  
  if (feedback && typeof feedback === 'object') {
    const criterionMap: Record<string, string> = {
      'fluency': 'Fluency & Coherence',
      'vocab': 'Lexical Resource',
      'grammar': 'Grammar Range & Accuracy',
      'pronunciation': 'Pronunciation',
    };
    
    ['fluency', 'vocab', 'grammar', 'pronunciation'].forEach((key) => {
      const fb = (feedback as any)[key];
      if (typeof fb === 'string' && fb.trim()) {
        feedbackItems.push({
          criterion: key,
          label: criterionMap[key] || key,
          text: fb.trim(),
        });
      } else if (typeof fb === 'object' && fb !== null) {
        // Handle object format with mistakes/suggestions
        const fbObj = fb as { mistakes?: string[]; suggestions?: string[] };
        const parts: string[] = [];
        if (fbObj.mistakes && fbObj.mistakes.length > 0) {
          parts.push('Mistakes: ' + fbObj.mistakes.join('; '));
        }
        if (fbObj.suggestions && fbObj.suggestions.length > 0) {
          parts.push('Suggestions: ' + fbObj.suggestions.join('; '));
        }
        if (parts.length > 0) {
          feedbackItems.push({
            criterion: key,
            label: criterionMap[key] || key,
            text: parts.join('\n'),
          });
        }
      }
    });
  }

  return (
    <div style={{
      background: 'white',
      borderRadius: '12px',
      padding: '2rem',
      boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
      marginBottom: '2rem',
    }}>
      {/* Part Header */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '1.5rem',
        paddingBottom: '1rem',
        borderBottom: '2px solid #E5E7EB',
      }}>
        <h2 style={{
          color: '#053365',
          fontSize: '1.5rem',
          fontWeight: '700',
          margin: 0,
        }}>
          Part {n}
        </h2>
        {bands.overall !== null && (
          <div style={{
            color: '#053365',
            fontSize: '2rem',
            fontWeight: '700',
          }}>
            {bands.overall.toFixed(1)}
          </div>
        )}
      </div>

      {/* Criterion Bands */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
        gap: '1rem',
        marginBottom: '2rem',
      }}>
        {[
          { key: 'fluency', label: 'Fluency & Coherence' },
          { key: 'vocab', label: 'Lexical Resource' },
          { key: 'grammar', label: 'Grammar Range & Accuracy' },
          { key: 'pronunciation', label: 'Pronunciation' },
        ].map(({ key, label }) => {
          const band = bands[key as keyof typeof bands];
          return (
            <div key={key} style={{
              padding: '1rem',
              background: '#F9FAFB',
              borderRadius: '8px',
            }}>
              <div style={{
                color: '#6B7280',
                fontSize: '0.875rem',
                fontWeight: '600',
                marginBottom: '0.5rem',
              }}>
                {label}
              </div>
              <div style={{
                color: '#053365',
                fontSize: '1.5rem',
                fontWeight: '700',
              }}>
                {band !== null ? band.toFixed(1) : '—'}
              </div>
            </div>
          );
        })}
      </div>

      {/* Stats */}
      {stats && (
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))',
          gap: '1rem',
          marginBottom: '2rem',
          padding: '1rem',
          background: '#F9FAFB',
          borderRadius: '8px',
        }}>
          <div>
            <div style={{ color: '#6B7280', fontSize: '0.75rem', marginBottom: '0.25rem' }}>Duration</div>
            <div style={{ color: '#1F2937', fontSize: '1rem', fontWeight: '600' }}>
              {stats.durationSeconds ? `${Math.round(stats.durationSeconds)}s` : '—'}
            </div>
          </div>
          <div>
            <div style={{ color: '#6B7280', fontSize: '0.75rem', marginBottom: '0.25rem' }}>Words/Min</div>
            <div style={{ color: '#1F2937', fontSize: '1rem', fontWeight: '600' }}>
              {stats.wordsPerMinute ? Math.round(stats.wordsPerMinute) : '—'}
            </div>
          </div>
          <div>
            <div style={{ color: '#6B7280', fontSize: '0.75rem', marginBottom: '0.25rem' }}>Total Words</div>
            <div style={{ color: '#1F2937', fontSize: '1rem', fontWeight: '600' }}>
              {stats.wordCountTotal || '—'}
            </div>
          </div>
          <div>
            <div style={{ color: '#6B7280', fontSize: '0.75rem', marginBottom: '0.25rem' }}>Fillers</div>
            <div style={{ color: '#1F2937', fontSize: '1rem', fontWeight: '600' }}>
              {stats.fillerCount || 0}
            </div>
          </div>
        </div>
      )}

      {/* Feedback by Criterion */}
      {feedbackItems.length > 0 ? (
        <div>
          <h3 style={{
            color: '#053365',
            fontSize: '1.125rem',
            fontWeight: '600',
            marginBottom: '1rem',
            paddingBottom: '0.5rem',
            borderBottom: '2px solid #E5E7EB',
          }}>
            Detailed Feedback
          </h3>
          {feedbackItems.map((item, idx) => (
            <div key={idx} style={{
              marginBottom: '1.5rem',
              padding: '1rem',
              background: '#F9FAFB',
              borderRadius: '8px',
            }}>
              <h4 style={{
                color: '#053365',
                fontSize: '0.875rem',
                fontWeight: '600',
                marginBottom: '0.5rem',
                textTransform: 'uppercase',
                letterSpacing: '0.05em',
              }}>
                {item.label}
              </h4>
              <div style={{
                color: '#374151',
                fontSize: '0.875rem',
                lineHeight: '1.6',
                whiteSpace: 'pre-wrap',
              }}>
                {item.text}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div style={{
          padding: '1rem',
          background: '#F9FAFB',
          borderRadius: '8px',
          color: '#6B7280',
          fontSize: '0.875rem',
          textAlign: 'center',
        }}>
          Feedback is being generated...
        </div>
      )}
    </div>
  );
}

