'use client';

// Line chart showing score trends over time

import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import type { ChartDataPoint } from '@/api/contracts';

interface ProgressChartProps {
  chartData: ChartDataPoint[];
}

export function ProgressChart({ chartData }: ProgressChartProps) {
  // Format date for display
  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr);
    return `${date.getMonth() + 1}/${date.getDate()}`;
  };

  // Transform data for recharts
  const data = chartData.map(point => ({
    date: formatDate(point.date),
    score: point.score,
    fullDate: point.date,
  }));

  return (
    <div style={{
      background: 'white',
      borderRadius: '12px',
      padding: '2rem',
      boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
    }}>
      <div style={{
        marginBottom: '1.5rem',
      }}>
        <h2 style={{
          fontSize: '1.5rem',
          fontWeight: '700',
          color: '#1F2937',
          marginBottom: '0.5rem',
        }}>
          Progress Overview
        </h2>
        <p style={{
          color: '#6B7280',
          fontSize: '0.875rem',
        }}>
          Overall score of your practice for the last 1 month.
        </p>
      </div>

      {data.length === 0 ? (
        <div style={{
          textAlign: 'center',
          padding: '3rem',
          color: '#9CA3AF',
        }}>
          No practice data yet. Complete some tests to see your progress!
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={data} margin={{ top: 5, right: 30, left: 0, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
            <XAxis 
              dataKey="date" 
              stroke="#9CA3AF"
              style={{ fontSize: '0.75rem' }}
            />
            <YAxis 
              domain={[0, 9]}
              ticks={[0, 1, 2, 3, 4, 5, 6, 7, 8, 9]}
              stroke="#9CA3AF"
              style={{ fontSize: '0.75rem' }}
            />
            <Tooltip 
              contentStyle={{
                background: 'white',
                border: '1px solid #E5E7EB',
                borderRadius: '8px',
                fontSize: '0.875rem',
              }}
              labelFormatter={(value) => {
                const item = data.find(d => d.date === value);
                return item ? item.fullDate : value;
              }}
            />
            <Line 
              type="monotone" 
              dataKey="score" 
              stroke="#053365" 
              strokeWidth={3}
              dot={{ fill: '#053365', r: 5 }}
              activeDot={{ r: 7 }}
            />
          </LineChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}

