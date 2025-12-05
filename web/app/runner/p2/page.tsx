'use client';

// Part-2 runner page
// Flow: Show cue card question → Record (2-4 minutes) → Stop → Upload → Toast "Queued" → Completion screen

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useRecorder } from '@/hooks/useRecorder';
import { useDirectUploadMock } from '@/hooks/useDirectUploadMock';
import { useApi } from '@/api/provider';
import { ProtectedRoute } from '@/auth/ProtectedRoute';
import { RecorderPanel } from '@/components/RecorderPanel';
import { StatusToast, ToastStatus } from '@/components/StatusToast';

function Part2RunnerPageContent() {
  const api = useApi();
  const router = useRouter();
  const recorder = useRecorder();
  const uploader = useDirectUploadMock();
  
  const [question, setQuestion] = useState<string | null>(null);
  const [runId, setRunId] = useState<string | null>(null);
  const [toastStatus, setToastStatus] = useState<ToastStatus>('idle');
  const [isTransitioning, setIsTransitioning] = useState(false);
  const [hasUploaded, setHasUploaded] = useState(false);
  const [isCreatingRun, setIsCreatingRun] = useState(false);
  const [isComplete, setIsComplete] = useState(false);

  // Load random question from API on mount (but don't create run yet)
  useEffect(() => {
    async function initialize() {
      try {
        // Get random question for Part 2 from API
        const response = await api.runs.getQuestions(2);
        if (response.questions.length > 0) {
          setQuestion(response.questions[0]);
        } else {
          setQuestion(null);
        }
      } catch (err) {
        console.error('Failed to load question:', err);
        // Fallback to default question if API fails
        setQuestion('Describe a book you have read recently. You should say:\n- What the book is about\n- Why you read it\n- What you learned from it');
      }
    }
    initialize();
  }, [api]);

  // Create run when user starts recording for the first time
  const handleStartRecording = async () => {
    // If run doesn't exist yet, create it
    if (!runId && !isCreatingRun) {
      setIsCreatingRun(true);
      try {
        const run = await api.runs.createRun();
        setRunId(run.id);
      } catch (err) {
        console.error('Failed to create run:', err);
        setIsCreatingRun(false);
        return;
      }
      setIsCreatingRun(false);
    }
    // Start recording
    await recorder.startRecording();
  };

  // Handle recording stop and upload
  useEffect(() => {
    if (!recorder.isRecording && recorder.audioBlob && runId && question && !hasUploaded && !isComplete) {
      const handleUpload = async () => {
        if (!recorder.audioBlob || !runId) return;

        setToastStatus('uploading');
        setHasUploaded(true);
        
        try {
          await uploader.upload(runId, 2, recorder.audioBlob, question);
          setToastStatus('queued');
          
          // Show completion screen after upload
          setTimeout(() => {
            setIsComplete(true);
            setToastStatus('idle');
            setIsTransitioning(false);
          }, 1000);
        } catch (err) {
          setToastStatus('error');
          setHasUploaded(false); // Allow retry
          console.error('Upload failed:', err);
        }
      };
      
      handleUpload();
    }
  }, [recorder.isRecording, recorder.audioBlob, runId, question, uploader, hasUploaded, isComplete]);

  const handleRetry = async () => {
    if (recorder.audioBlob && runId) {
      setToastStatus('uploading');
      setHasUploaded(true);
      try {
        await uploader.retry();
        setToastStatus('queued');
        
        // Show completion screen after upload
        setTimeout(() => {
          setIsComplete(true);
          setToastStatus('idle');
          setIsTransitioning(false);
        }, 1000);
      } catch (err) {
        setToastStatus('error');
        setHasUploaded(false); // Allow retry again
        console.error('Retry failed:', err);
      }
    }
  };

  return (
    <div style={{
      minHeight: '100vh',
      background: 'linear-gradient(to bottom, #F3F4F6, #FFFFFF)',
      padding: '2rem',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
    }}>
      <div style={{
        maxWidth: '700px',
        width: '100%',
        opacity: isTransitioning ? 0.5 : 1,
        transition: 'opacity 0.3s',
      }}>
        {!question ? (
          <div style={{
            background: 'white',
            borderRadius: '12px',
            padding: '3rem',
            boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
            textAlign: 'center',
          }}>
            <h2 style={{
              color: '#053365',
              fontSize: '1.5rem',
              fontWeight: '600',
              marginBottom: '1rem',
            }}>
              No Question Available
            </h2>
            <p style={{
              color: '#6B7280',
              fontSize: '1rem',
            }}>
              Please create and approve Part 2 questions in the admin panel.
            </p>
          </div>
        ) : !isComplete ? (
          <>
            {/* Cue Card */}
            <div style={{
              background: 'white',
              borderRadius: '12px',
              padding: '2rem',
              boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
              marginBottom: '2rem',
            }}>
              <div style={{
                color: '#053365',
                fontSize: '0.875rem',
                fontWeight: '600',
                marginBottom: '1rem',
                textTransform: 'uppercase',
                letterSpacing: '0.05em',
              }}>
                Part 2 - Cue Card
              </div>
              <div style={{
                color: '#1F2937',
                fontSize: '1.25rem',
                fontWeight: '600',
                lineHeight: '1.8',
                whiteSpace: 'pre-line',
                marginBottom: '1rem',
              }}>
                {question}
              </div>
              <div style={{
                color: '#6B7280',
                fontSize: '0.875rem',
                fontStyle: 'italic',
                marginTop: '1rem',
                paddingTop: '1rem',
                borderTop: '1px solid #E5E7EB',
              }}>
                You have 1 minute to prepare. You should speak for 2-4 minutes.
              </div>
            </div>
            
            <RecorderPanel 
              recorder={recorder} 
              maxDuration={240} // 4 minutes max for Part 2
              disabled={isTransitioning || hasUploaded || isCreatingRun}
              onStartRecording={handleStartRecording}
            />
          </>
        ) : (
          <div style={{
            background: 'white',
            borderRadius: '12px',
            padding: '3rem',
            boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
            textAlign: 'center',
          }}>
            <h2 
              data-testid="part2-complete-header"
              style={{
                color: '#053365',
                fontSize: '1.5rem',
                fontWeight: '600',
                marginBottom: '1rem',
              }}
            >
              Part 2 Complete!
            </h2>
            <p style={{
              color: '#6B7280',
              fontSize: '1rem',
              marginBottom: '2rem',
            }}>
              Your response has been recorded. Evaluation is in progress.
            </p>
            {runId && (
              <button
                data-testid="view-results-button"
                onClick={() => router.push(`/runs/${runId}/result`)}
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
                View Results
              </button>
            )}
          </div>
        )}
      </div>

      <StatusToast
        status={toastStatus}
        error={uploader.error || undefined}
        onRetry={toastStatus === 'error' ? handleRetry : undefined}
      />
    </div>
  );
}

export default function Part2RunnerPage() {
  return (
    <ProtectedRoute>
      <Part2RunnerPageContent />
    </ProtectedRoute>
  );
}



