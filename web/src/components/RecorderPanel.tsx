'use client';

// RecorderPanel component - Record/Stop button, 60s cap, simple timer

import { useEffect, useState } from 'react';
import { UseRecorderReturn } from '@/hooks/useRecorder';

interface RecorderPanelProps {
  recorder: UseRecorderReturn;
  maxDuration?: number; // in seconds, default 60
  disabled?: boolean; // disable the record button (e.g., during transitions)
  onStartRecording?: () => Promise<void>; // optional custom handler for starting recording
}

export function RecorderPanel({ recorder, maxDuration = 60, disabled = false, onStartRecording }: RecorderPanelProps) {
  const [elapsedSeconds, setElapsedSeconds] = useState(0);

  useEffect(() => {
    let interval: NodeJS.Timeout | null = null;
    
    if (recorder.isRecording) {
      interval = setInterval(() => {
        setElapsedSeconds(prev => {
          const next = prev + 1;
          if (next >= maxDuration) {
            // Auto-stop at max duration
            recorder.stopRecording();
            return maxDuration;
          }
          return next;
        });
      }, 1000);
    } else {
      // Reset timer when not recording
      setElapsedSeconds(0);
    }

    return () => {
      if (interval) {
        clearInterval(interval);
      }
    };
  }, [recorder.isRecording, maxDuration, recorder]);

  const formatTime = (seconds: number): string => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  const handleRecordClick = async () => {
    if (!recorder.isRecording) {
      if (onStartRecording) {
        await onStartRecording();
      } else {
        await recorder.startRecording();
      }
    }
  };

  const handleStopClick = () => {
    if (recorder.isRecording) {
      recorder.stopRecording();
    }
  };

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      gap: '1.5rem',
    }}>
      {/* Timer */}
      <div style={{
        fontSize: '2rem',
        fontWeight: '600',
        color: recorder.isRecording ? '#DC2626' : '#053365',
        fontFamily: 'monospace',
      }}>
        {formatTime(elapsedSeconds)}
      </div>

      {/* Record/Stop Button */}
      <button
        data-testid={recorder.isRecording ? 'stop-button' : 'record-button'}
        onClick={recorder.isRecording ? handleStopClick : handleRecordClick}
        disabled={recorder.error !== null || disabled}
        style={{
          width: '80px',
          height: '80px',
          borderRadius: '50%',
          border: 'none',
          background: recorder.isRecording ? '#DC2626' : '#053365',
          color: 'white',
          fontSize: '1rem',
          fontWeight: '600',
          cursor: (recorder.error || disabled) ? 'not-allowed' : 'pointer',
          opacity: (recorder.error || disabled) ? 0.5 : 1,
          transition: 'all 0.2s',
          boxShadow: '0 4px 12px rgba(0, 0, 0, 0.15)',
        }}
        onMouseEnter={(e) => {
          if (!recorder.error && !disabled) {
            e.currentTarget.style.transform = 'scale(1.05)';
          }
        }}
        onMouseLeave={(e) => {
          e.currentTarget.style.transform = 'scale(1)';
        }}
      >
        {recorder.isRecording ? 'Stop' : 'Record'}
      </button>

      {/* Error message */}
      {recorder.error && (
        <div style={{
          color: '#DC2626',
          fontSize: '0.875rem',
          textAlign: 'center',
        }}>
          {recorder.error}
        </div>
      )}
    </div>
  );
}

