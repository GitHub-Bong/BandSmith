'use client';

// Unified IELTS Speaking Test Runner
// Flow: Part 1 (10 questions) → Part 2 (cue card) → Part 3 (5 questions) → Complete

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useRecorder } from '@/hooks/useRecorder';
import { useDirectUploadMock } from '@/hooks/useDirectUploadMock';
import { useApi } from '@/api/provider';
import { ProtectedRoute } from '@/auth/ProtectedRoute';
import { QuestionCard } from '@/components/QuestionCard';
import { RecorderPanel } from '@/components/RecorderPanel';
import { StatusToast, ToastStatus } from '@/components/StatusToast';

type Part = 1 | 2 | 3;
type Part1State = {
  questions: string[];
  currentQuestionIndex: number;
  isComplete: boolean;
};

type Part3State = {
  questions: string[];
  currentQuestionIndex: number;
  isComplete: boolean;
};

function SpeakingTestRunnerContent() {
  const api = useApi();
  const router = useRouter();
  const recorder = useRecorder();
  const uploader = useDirectUploadMock();
  
  // Current part (1, 2, or 3)
  const [currentPart, setCurrentPart] = useState<Part>(1);
  
  // Part 1 state
  const [part1State, setPart1State] = useState<Part1State>({
    questions: [],
    currentQuestionIndex: 0,
    isComplete: false,
  });
  
  // Part 2 state
  const [part2Question, setPart2Question] = useState<string | null>(null);
  const [part2Complete, setPart2Complete] = useState(false);
  
  // Part 3 state (similar to Part 1, with multiple questions)
  const [part3State, setPart3State] = useState<Part3State>({
    questions: [],
    currentQuestionIndex: 0,
    isComplete: false,
  });
  
  // Common state
  const [runId, setRunId] = useState<string | null>(null);
  const [toastStatus, setToastStatus] = useState<ToastStatus>('idle');
  const [isTransitioning, setIsTransitioning] = useState(false);
  const [hasUploaded, setHasUploaded] = useState(false);
  const [isCreatingRun, setIsCreatingRun] = useState(false);
  const [isLoadingQuestions, setIsLoadingQuestions] = useState(true);

  // Load all questions on mount
  useEffect(() => {
    async function initialize() {
      setIsLoadingQuestions(true);
      try {
        // Load Part 1 questions
        const part1Response = await api.runs.getQuestions(1);
        setPart1State(prev => ({
          ...prev,
          questions: part1Response.questions,
        }));

        // Load Part 2 question
        const part2Response = await api.runs.getQuestions(2);
        if (part2Response.questions.length > 0) {
          setPart2Question(part2Response.questions[0]);
        }

        // Load Part 3 questions (5 questions)
        const part3Response = await api.runs.getQuestions(3);
        setPart3State(prev => ({
          ...prev,
          questions: part3Response.questions,
        }));
      } catch (err) {
        console.error('Failed to load questions:', err);
        // Fallback questions (10 for Part 1)
        setPart1State(prev => ({
          ...prev,
          questions: [
            'What is your full name?',
            'Do you work or study?',
            'What do you like about your hometown?',
            'Where are you from?',
            'What do you do in your free time?',
            'Do you enjoy reading?',
            'What kind of music do you like?',
            'Do you prefer to travel alone or with others?',
            'What is your favorite season?',
            'How do you usually spend your weekends?',
          ],
        }));
        setPart2Question('Describe a book you have read recently. You should say:\n- What the book is about\n- Why you read it\n- What you learned from it');
        setPart3State(prev => ({
          ...prev,
          questions: [
            'Do you think reading books is important? Why or why not?',
            'How has technology changed the way people read?',
            'What are the benefits of reading for children?',
            'Should schools focus more on digital or traditional reading?',
            'How do you think reading habits will change in the future?',
          ],
        }));
      } finally {
        setIsLoadingQuestions(false);
      }
    }
    initialize();
  }, [api]);

  // Create run when user starts recording for the first time
  const handleStartRecording = async () => {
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
    await recorder.startRecording();
  };

  // Handle Part 1 recording stop and upload
  useEffect(() => {
    if (
      currentPart === 1 &&
      !recorder.isRecording &&
      recorder.audioBlob &&
      runId &&
      part1State.questions.length > 0 &&
      part1State.currentQuestionIndex < part1State.questions.length &&
      !hasUploaded &&
      !part1State.isComplete
    ) {
      const handleUpload = async () => {
        if (!recorder.audioBlob || !runId) return;

        const questionIndex = part1State.currentQuestionIndex;
        const currentQuestion = part1State.questions[questionIndex];
        // For Part 1, all questions are uploaded as part_number=1
        // Note: Each upload will overwrite the previous one, but that's okay
        // as we're using the last question's bank_item for evaluation
        const part = 1;
        
        setToastStatus('uploading');
        setHasUploaded(true);
        
        try {
          await uploader.upload(runId, part, recorder.audioBlob, currentQuestion);
          setToastStatus('queued');
          
          setTimeout(() => {
            setIsTransitioning(true);
            setTimeout(() => {
              if (questionIndex < part1State.questions.length - 1) {
                // Move to next Part 1 question
                setPart1State(prev => ({
                  ...prev,
                  currentQuestionIndex: prev.currentQuestionIndex + 1,
                }));
                recorder.reset();
                setToastStatus('idle');
                setHasUploaded(false);
                setIsTransitioning(false);
              } else {
                // Part 1 complete, move to Part 2
                setPart1State(prev => ({ ...prev, isComplete: true }));
                setCurrentPart(2);
                recorder.reset();
                setToastStatus('idle');
                setHasUploaded(false);
                setIsTransitioning(false);
              }
            }, 300);
          }, 700);
        } catch (err) {
          setToastStatus('error');
          setHasUploaded(false);
          console.error('Upload failed:', err);
        }
      };
      
      handleUpload();
    }
  }, [
    currentPart,
    recorder.isRecording,
    recorder.audioBlob,
    runId,
    part1State,
    uploader,
    hasUploaded,
  ]);

  // Handle Part 2 recording stop and upload
  useEffect(() => {
    if (
      currentPart === 2 &&
      !recorder.isRecording &&
      recorder.audioBlob &&
      runId &&
      part2Question &&
      !hasUploaded &&
      !part2Complete
    ) {
      const handleUpload = async () => {
        if (!recorder.audioBlob || !runId) return;

        setToastStatus('uploading');
        setHasUploaded(true);
        
        try {
          await uploader.upload(runId, 2, recorder.audioBlob, part2Question);
          setToastStatus('queued');
          
          setTimeout(() => {
            setPart2Complete(true);
            setCurrentPart(3);
            recorder.reset();
            setToastStatus('idle');
            setHasUploaded(false);
            setIsTransitioning(false);
          }, 1000);
        } catch (err) {
          setToastStatus('error');
          setHasUploaded(false);
          console.error('Upload failed:', err);
        }
      };
      
      handleUpload();
    }
  }, [
    currentPart,
    recorder.isRecording,
    recorder.audioBlob,
    runId,
    part2Question,
    uploader,
    hasUploaded,
    part2Complete,
  ]);

  // Handle Part 3 recording stop and upload
  useEffect(() => {
    if (
      currentPart === 3 &&
      !recorder.isRecording &&
      recorder.audioBlob &&
      runId &&
      part3State.questions.length > 0 &&
      part3State.questions[part3State.currentQuestionIndex] &&
      !hasUploaded &&
      !part3State.isComplete
    ) {
      const handleUpload = async () => {
        if (!recorder.audioBlob || !runId) return;

        const questionIndex = part3State.currentQuestionIndex;
        const currentQuestion = part3State.questions[questionIndex];
        
        setToastStatus('uploading');
        setHasUploaded(true);
        
        try {
          await uploader.upload(runId, 3, recorder.audioBlob, currentQuestion);
          setToastStatus('queued');
          
          setTimeout(() => {
            // Move to next question or complete Part 3
            if (part3State.currentQuestionIndex < part3State.questions.length - 1) {
              setPart3State(prev => ({
                ...prev,
                currentQuestionIndex: prev.currentQuestionIndex + 1,
              }));
              recorder.reset();
              setToastStatus('idle');
              setHasUploaded(false);
              setIsTransitioning(false);
            } else {
              setPart3State(prev => ({ ...prev, isComplete: true }));
              setToastStatus('idle');
              setHasUploaded(false);
              setIsTransitioning(false);
            }
          }, 1000);
        } catch (err) {
          setToastStatus('error');
          setHasUploaded(false);
          console.error('Upload failed:', err);
        }
      };
      
      handleUpload();
    }
  }, [
    currentPart,
    recorder.isRecording,
    recorder.audioBlob,
    runId,
    part3State,
    uploader,
    hasUploaded,
  ]);

  const handleRetry = async () => {
    if (recorder.audioBlob && runId) {
      setToastStatus('uploading');
      setHasUploaded(true);
      try {
        await uploader.retry();
        setToastStatus('queued');
        
        setTimeout(() => {
          if (currentPart === 1) {
            if (part1State.currentQuestionIndex < part1State.questions.length - 1) {
              setPart1State(prev => ({
                ...prev,
                currentQuestionIndex: prev.currentQuestionIndex + 1,
              }));
              recorder.reset();
              setToastStatus('idle');
              setHasUploaded(false);
            } else {
              setPart1State(prev => ({ ...prev, isComplete: true }));
              setCurrentPart(2);
              recorder.reset();
              setToastStatus('idle');
              setHasUploaded(false);
            }
          } else if (currentPart === 2) {
            setPart2Complete(true);
            setCurrentPart(3);
            recorder.reset();
            setToastStatus('idle');
            setHasUploaded(false);
          } else if (currentPart === 3) {
            if (part3State.currentQuestionIndex < part3State.questions.length - 1) {
              setPart3State(prev => ({
                ...prev,
                currentQuestionIndex: prev.currentQuestionIndex + 1,
              }));
              recorder.reset();
              setToastStatus('idle');
              setHasUploaded(false);
            } else {
              setPart3State(prev => ({ ...prev, isComplete: true }));
              setToastStatus('idle');
              setHasUploaded(false);
            }
          }
        }, 1000);
      } catch (err) {
        setToastStatus('error');
        setHasUploaded(false);
        console.error('Retry failed:', err);
      }
    }
  };

  // Get current question and max duration based on part
  const getCurrentQuestion = (): string | null => {
    if (currentPart === 1) {
      return part1State.questions[part1State.currentQuestionIndex] || null;
    } else if (currentPart === 2) {
      return part2Question;
    } else {
      return part3State.questions[part3State.currentQuestionIndex] || null;
    }
  };

  const getMaxDuration = (): number => {
    if (currentPart === 1) return 60;
    if (currentPart === 2) return 240; // 4 minutes
    return 120; // 2 minutes
  };

  const isAllComplete = part1State.isComplete && part2Complete && part3State.isComplete;

  if (isLoadingQuestions) {
    return (
      <div style={{
        minHeight: '100vh',
        background: 'linear-gradient(to bottom, #F3F4F6, #FFFFFF)',
        padding: '2rem',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
      }}>
        <div style={{
          background: 'white',
          borderRadius: '12px',
          padding: '3rem',
          boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
          textAlign: 'center',
        }}>
          <div style={{
            color: '#053365',
            fontSize: '1.25rem',
            fontWeight: '600',
            marginBottom: '1rem',
          }}>
            Loading Questions...
          </div>
          <div style={{
            color: '#6B7280',
            fontSize: '1rem',
          }}>
            Please wait while we prepare your test.
          </div>
        </div>
      </div>
    );
  }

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
        maxWidth: currentPart === 2 ? '700px' : '600px',
        width: '100%',
        opacity: isTransitioning ? 0.5 : 1,
        transition: 'opacity 0.3s',
      }}>
        {isAllComplete ? (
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
              Test Complete! 🎉
            </h2>
            <p style={{
              color: '#6B7280',
              fontSize: '1rem',
              marginBottom: '2rem',
            }}>
              All parts have been recorded. Evaluation is in progress.
            </p>
            {runId && (
              <button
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
        ) : currentPart === 1 ? (
          <>
            <QuestionCard
              question={getCurrentQuestion() || ''}
              questionNumber={part1State.currentQuestionIndex + 1}
              totalQuestions={part1State.questions.length}
              data-testid={`question-${part1State.currentQuestionIndex + 1}`}
            />
            
            <RecorderPanel 
              recorder={recorder} 
              maxDuration={getMaxDuration()}
              disabled={isTransitioning || hasUploaded || isCreatingRun}
              onStartRecording={handleStartRecording}
            />
          </>
        ) : currentPart === 2 ? (
          <>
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
                {part2Question || 'No question available'}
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
              maxDuration={getMaxDuration()}
              disabled={isTransitioning || hasUploaded || isCreatingRun}
              onStartRecording={handleStartRecording}
            />
          </>
        ) : (
          <>
            <QuestionCard
              question={getCurrentQuestion() || 'No question available'}
              questionNumber={part3State.currentQuestionIndex + 1}
              totalQuestions={part3State.questions.length}
              data-testid={`question-${part3State.currentQuestionIndex + 1}`}
            />
            
            <RecorderPanel 
              recorder={recorder} 
              maxDuration={getMaxDuration()}
              disabled={isTransitioning || hasUploaded || isCreatingRun}
              onStartRecording={handleStartRecording}
            />
          </>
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

export default function SpeakingTestRunnerPage() {
  return (
    <ProtectedRoute>
      <SpeakingTestRunnerContent />
    </ProtectedRoute>
  );
}

