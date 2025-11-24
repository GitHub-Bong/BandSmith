'use client';

// Part-1 runner page
// Flow: Show question → Record → Stop → Upload → Toast "Queued" → Next question (~1s) → Repeat for 3 questions

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useRecorder } from '@/hooks/useRecorder';
import { useDirectUploadMock } from '@/hooks/useDirectUploadMock';
import { useApi } from '@/api/provider';
import { ProtectedRoute } from '@/auth/ProtectedRoute';
import { QuestionCard } from '@/components/QuestionCard';
import { RecorderPanel } from '@/components/RecorderPanel';
import { StatusToast, ToastStatus } from '@/components/StatusToast';
import { getApprovedQuestionsForPart } from '@/api/mockClient';

function Part1RunnerPageContent() {
  const api = useApi();
  const router = useRouter();
  const recorder = useRecorder();
  const uploader = useDirectUploadMock();
  
  const [questions, setQuestions] = useState<string[]>([]);
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [runId, setRunId] = useState<string | null>(null);
  const [toastStatus, setToastStatus] = useState<ToastStatus>('idle');
  const [isTransitioning, setIsTransitioning] = useState(false);
  const [hasUploaded, setHasUploaded] = useState(false);
  const [isCreatingRun, setIsCreatingRun] = useState(false);

  // Load APPROVED questions on mount (but don't create run yet)
  useEffect(() => {
    async function initialize() {
      try {
        // Get APPROVED questions for Part 1
        const approvedQuestions = getApprovedQuestionsForPart(1);
        
        // Fallback to default questions if no approved questions exist
        if (approvedQuestions.length === 0) {
          setQuestions([
            'What is your full name?',
            'Do you work or study?',
            'What do you like about your hometown?',
          ]);
        } else {
          // Use at least 3 questions, or all available if less than 3
          const questionsToUse = approvedQuestions.length >= 3 
            ? approvedQuestions.slice(0, 3)
            : approvedQuestions;
          setQuestions(questionsToUse);
        }
      } catch (err) {
        console.error('Failed to initialize:', err);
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
    if (!recorder.isRecording && recorder.audioBlob && runId && questions.length > 0 && currentQuestionIndex < questions.length && !hasUploaded) {
      const handleUpload = async () => {
        if (!recorder.audioBlob || !runId) return;

        const part = currentQuestionIndex + 1; // Part numbers are 1-indexed
        
        setToastStatus('uploading');
        setHasUploaded(true);
        
        try {
          await uploader.upload(runId, part, recorder.audioBlob);
          setToastStatus('queued');
          
          // Move to next question within ~1s (don't wait for scoring)
          setTimeout(() => {
            setIsTransitioning(true);
            setTimeout(() => {
              if (currentQuestionIndex < questions.length - 1) {
                setCurrentQuestionIndex(prev => prev + 1);
                recorder.reset();
                setToastStatus('idle');
                setHasUploaded(false);
                setIsTransitioning(false);
              } else {
                // All questions completed - increment index to trigger completion screen
                setCurrentQuestionIndex(prev => prev + 1);
                setToastStatus('idle');
                setIsTransitioning(false);
              }
            }, 300); // Transition animation
          }, 700); // Total ~1s delay
        } catch (err) {
          setToastStatus('error');
          setHasUploaded(false); // Allow retry
          console.error('Upload failed:', err);
        }
      };
      
      handleUpload();
    }
  }, [recorder.isRecording, recorder.audioBlob, runId, currentQuestionIndex, uploader, recorder, hasUploaded, questions.length]);

  const handleRetry = async () => {
    if (recorder.audioBlob && runId) {
      setToastStatus('uploading');
      setHasUploaded(true);
      try {
        await uploader.retry();
        setToastStatus('queued');
        
        // Move to next question within ~1s (don't wait for scoring)
        setTimeout(() => {
          setIsTransitioning(true);
          setTimeout(() => {
            if (currentQuestionIndex < questions.length - 1) {
              setCurrentQuestionIndex(prev => prev + 1);
              recorder.reset();
              setToastStatus('idle');
              setHasUploaded(false);
              setIsTransitioning(false);
            } else {
              // All questions completed - increment index to trigger completion screen
              setCurrentQuestionIndex(prev => prev + 1);
              setToastStatus('idle');
              setIsTransitioning(false);
            }
          }, 300); // Transition animation
        }, 700); // Total ~1s delay
      } catch (err) {
        setToastStatus('error');
        setHasUploaded(false); // Allow retry again
        console.error('Retry failed:', err);
      }
    }
  };

  const isComplete = questions.length > 0 && currentQuestionIndex >= questions.length;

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
        maxWidth: '600px',
        width: '100%',
        opacity: isTransitioning ? 0.5 : 1,
        transition: 'opacity 0.3s',
      }}>
        {questions.length === 0 ? (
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
              No Questions Available
            </h2>
            <p style={{
              color: '#6B7280',
              fontSize: '1rem',
            }}>
              Please create and approve Part 1 questions in the admin panel.
            </p>
          </div>
        ) : !isComplete ? (
          <>
            <QuestionCard
              question={questions[currentQuestionIndex]}
              questionNumber={currentQuestionIndex + 1}
              totalQuestions={questions.length}
              data-testid={`question-${currentQuestionIndex + 1}`}
            />
            
            <RecorderPanel 
              recorder={recorder} 
              maxDuration={60}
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
              data-testid="part1-complete-header"
              style={{
                color: '#053365',
                fontSize: '1.5rem',
                fontWeight: '600',
                marginBottom: '1rem',
              }}
            >
              Part 1 Complete!
            </h2>
            <p style={{
              color: '#6B7280',
              fontSize: '1rem',
              marginBottom: '2rem',
            }}>
              All questions have been recorded. Evaluation is in progress.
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

export default function Part1RunnerPage() {
  return (
    <ProtectedRoute>
      <Part1RunnerPageContent />
    </ProtectedRoute>
  );
}

