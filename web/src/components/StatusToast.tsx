// StatusToast component - shows Uploading/Queued status

export type ToastStatus = 'idle' | 'uploading' | 'queued' | 'error';

interface StatusToastProps {
  status: ToastStatus;
  error?: string;
  onRetry?: () => void;
}

export function StatusToast({ status, error, onRetry }: StatusToastProps) {
  if (status === 'idle') {
    return null;
  }

  const getStatusConfig = () => {
    switch (status) {
      case 'uploading':
        return {
          message: 'Uploading...',
          bgColor: '#3B82F6',
          textColor: 'white',
        };
      case 'queued':
        return {
          message: 'Queued',
          bgColor: '#10B981',
          textColor: 'white',
        };
      case 'error':
        return {
          message: error || 'Upload failed',
          bgColor: '#DC2626',
          textColor: 'white',
        };
      default:
        return null;
    }
  };

  const config = getStatusConfig();
  if (!config) return null;

  return (
    <div
      style={{
        position: 'fixed',
        bottom: '2rem',
        right: '2rem',
        background: config.bgColor,
        color: config.textColor,
        padding: '1rem 1.5rem',
        borderRadius: '8px',
        boxShadow: '0 4px 12px rgba(0, 0, 0, 0.15)',
        display: 'flex',
        alignItems: 'center',
        gap: '1rem',
        zIndex: 1000,
        minWidth: '200px',
      }}
    >
      <span style={{ fontWeight: '500' }}>{config.message}</span>
      {status === 'error' && onRetry && (
        <button
          onClick={onRetry}
          style={{
            background: 'rgba(255, 255, 255, 0.2)',
            border: 'none',
            color: 'white',
            padding: '0.25rem 0.75rem',
            borderRadius: '4px',
            cursor: 'pointer',
            fontSize: '0.875rem',
            fontWeight: '600',
          }}
        >
          Retry
        </button>
      )}
    </div>
  );
}

