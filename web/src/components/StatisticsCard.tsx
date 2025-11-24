// Reusable card component for displaying statistics

interface StatisticsCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon?: React.ReactNode;
  color?: string;
}

export function StatisticsCard({ 
  title, 
  value, 
  subtitle, 
  icon,
  color = '#053365'
}: StatisticsCardProps) {
  return (
    <div style={{
      background: 'white',
      borderRadius: '12px',
      padding: '1.5rem',
      boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
      display: 'flex',
      flexDirection: 'column',
      gap: '0.5rem',
    }}>
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
      }}>
        <div style={{
          color: '#6B7280',
          fontSize: '0.875rem',
          fontWeight: '600',
          textTransform: 'uppercase',
          letterSpacing: '0.05em',
        }}>
          {title}
        </div>
        {icon && (
          <div style={{ color }}>
            {icon}
          </div>
        )}
      </div>
      <div style={{
        color: color,
        fontSize: '2rem',
        fontWeight: '700',
        lineHeight: 1,
      }}>
        {value}
      </div>
      {subtitle && (
        <div style={{
          color: '#9CA3AF',
          fontSize: '0.75rem',
        }}>
          {subtitle}
        </div>
      )}
    </div>
  );
}

