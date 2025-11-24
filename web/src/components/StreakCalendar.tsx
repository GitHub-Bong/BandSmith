// Visual grid showing last 30 days practice activity

import type { PracticeCalendarDay } from '@/api/contracts';

interface StreakCalendarProps {
  practiceCalendar: PracticeCalendarDay[];
  currentStreak: number;
  practicesLast30Days: number;
}

export function StreakCalendar({ 
  practiceCalendar, 
  currentStreak,
  practicesLast30Days 
}: StreakCalendarProps) {
  return (
    <div style={{
      background: 'white',
      borderRadius: '12px',
      padding: '2rem',
      boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
    }}>
      {/* Header */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        gap: '1rem',
        marginBottom: '1.5rem',
      }}>
        <div style={{
          fontSize: '2.5rem',
        }}>
          🔥
        </div>
        <div>
          <div style={{
            fontSize: '1.5rem',
            fontWeight: '700',
            color: '#1F2937',
          }}>
            Current Streak
          </div>
          <div style={{
            color: '#6B7280',
            fontSize: '0.875rem',
          }}>
            You have practiced {practicesLast30Days} times in last 30 days.
          </div>
        </div>
        <div style={{
          marginLeft: 'auto',
          textAlign: 'right',
        }}>
          <div style={{
            fontSize: '2.5rem',
            fontWeight: '700',
            color: '#EF4444',
          }}>
            {currentStreak} Days
          </div>
        </div>
      </div>

      {/* Calendar Grid */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(10, 1fr)',
        gap: '0.5rem',
      }}>
        {practiceCalendar.map((day) => {
          const date = new Date(day.date);
          const dayOfMonth = date.getDate();
          
          return (
            <div
              key={day.date}
              title={`${day.date}${day.practiced ? ' - Practiced' : ''}`}
              style={{
                aspectRatio: '1',
                borderRadius: '6px',
                background: day.practiced ? '#10B981' : '#E5E7EB',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: '0.75rem',
                color: day.practiced ? 'white' : '#9CA3AF',
                fontWeight: day.practiced ? '600' : '400',
                cursor: 'pointer',
                transition: 'all 0.2s',
              }}
            >
              {dayOfMonth}
            </div>
          );
        })}
      </div>

      {/* Legend */}
      <div style={{
        marginTop: '1.5rem',
        display: 'flex',
        alignItems: 'center',
        gap: '1.5rem',
        fontSize: '0.875rem',
        color: '#6B7280',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <div style={{
            width: '16px',
            height: '16px',
            borderRadius: '4px',
            background: '#E5E7EB',
          }} />
          <span>No practice</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <div style={{
            width: '16px',
            height: '16px',
            borderRadius: '4px',
            background: '#10B981',
          }} />
          <span>Practiced</span>
        </div>
      </div>
    </div>
  );
}

