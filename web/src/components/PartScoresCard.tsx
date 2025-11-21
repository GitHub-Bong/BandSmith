// PartScoresCard component - displays scores for a single part

import type { PartResult } from '@/api/contracts';

interface PartScoresCardProps {
  partResult: PartResult;
}

export function PartScoresCard({ partResult }: PartScoresCardProps) {
  const { n, scores, tips } = partResult;

  return (
    <div style={{
      background: 'white',
      borderRadius: '12px',
      padding: '2rem',
      boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
      marginBottom: '2rem',
    }}>
      <h3 style={{
        color: '#053365',
        fontSize: '1.25rem',
        fontWeight: '700',
        marginBottom: '1.5rem',
      }}>
        Part {n}
      </h3>

      {/* Scores Grid */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))',
        gap: '1rem',
        marginBottom: '2rem',
      }}>
        <ScoreItem label="Fluency & Coherence" value={scores.fc} />
        <ScoreItem label="Lexical Resource" value={scores.lr} />
        <ScoreItem label="Grammar Range & Accuracy" value={scores.gra} />
        <ScoreItem label="Pronunciation" value={scores.prn} />
        <ScoreItem label="Overall" value={scores.overall} highlight />
      </div>

      {/* Tips */}
      {tips && tips.length > 0 && (
        <div>
          <h4 style={{
            color: '#374151',
            fontSize: '1rem',
            fontWeight: '600',
            marginBottom: '0.75rem',
          }}>
            Tips for Improvement
          </h4>
          <ul style={{
            listStyle: 'none',
            padding: 0,
            margin: 0,
          }}>
            {tips.map((tip, index) => (
              <li key={index} style={{
                color: '#6B7280',
                fontSize: '0.875rem',
                lineHeight: '1.6',
                marginBottom: '0.5rem',
                paddingLeft: '1.5rem',
                position: 'relative',
              }}>
                <span style={{
                  position: 'absolute',
                  left: 0,
                  color: '#053365',
                }}>•</span>
                {tip}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

interface ScoreItemProps {
  label: string;
  value: number;
  highlight?: boolean;
}

function ScoreItem({ label, value, highlight }: ScoreItemProps) {
  return (
    <div style={{
      background: highlight ? '#E0E7FF' : '#F9FAFB',
      padding: '1rem',
      borderRadius: '8px',
      border: highlight ? '2px solid #053365' : '1px solid #E5E7EB',
    }}>
      <div style={{
        color: '#6B7280',
        fontSize: '0.875rem',
        fontWeight: '500',
        marginBottom: '0.5rem',
      }}>
        {label}
      </div>
      <div style={{
        color: highlight ? '#053365' : '#1F2937',
        fontSize: '2rem',
        fontWeight: '700',
      }}>
        {value.toFixed(1)}
      </div>
    </div>
  );
}

