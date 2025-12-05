'use client';

// Modal component for AI question generation

import { useState, useEffect } from 'react';
import type { Topic, GenerateQuestionsRequest, GenerateQuestionsResponse } from '@/api/contracts';
import type { API } from '@/api/contracts';

interface AIGenerateQuestionModalProps {
  api: API;
  topics: Topic[];
  isOpen: boolean;
  onClose: () => void;
  onSuccess: (response: GenerateQuestionsResponse) => void;
}

export function AIGenerateQuestionModal({
  api,
  topics,
  isOpen,
  onClose,
  onSuccess,
}: AIGenerateQuestionModalProps) {
  const [formData, setFormData] = useState<GenerateQuestionsRequest>({
    part: 1,
    topic: undefined,
    count: 5,
    creativity: 'balanced',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Reset form when modal opens/closes
  useEffect(() => {
    if (!isOpen) {
      setFormData({
        part: 1,
        topic: undefined,
        count: 5,
        creativity: 'balanced',
      });
      setError(null);
    }
  }, [isOpen]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      const response = await api.admin.bankItems.generateQuestions(formData);
      onSuccess(response);
      onClose();
    } catch (err) {
      console.error('Failed to generate questions:', err);
      const errorMessage = err instanceof Error ? err.message : 'Failed to generate questions';
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        background: 'rgba(0, 0, 0, 0.5)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 1000,
      }}
      onClick={onClose}
    >
      <div
        style={{
          background: 'white',
          borderRadius: '12px',
          padding: '2rem',
          maxWidth: '500px',
          width: '90%',
          maxHeight: '90vh',
          overflow: 'auto',
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '1.5rem',
        }}>
          <h2 style={{
            fontSize: '1.5rem',
            fontWeight: '700',
            color: '#1F2937',
            margin: 0,
          }}>
            AI Generate Questions
          </h2>
          <button
            onClick={onClose}
            style={{
              background: 'transparent',
              border: 'none',
              fontSize: '1.5rem',
              color: '#6B7280',
              cursor: 'pointer',
              padding: '0.25rem 0.5rem',
            }}
          >
            ×
          </button>
        </div>

        {error && (
          <div style={{
            background: '#FEE2E2',
            color: '#DC2626',
            padding: '0.75rem 1rem',
            borderRadius: '6px',
            marginBottom: '1rem',
            fontSize: '0.875rem',
          }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div style={{
            display: 'flex',
            flexDirection: 'column',
            gap: '1.5rem',
          }}>
            <div>
              <label style={{
                display: 'block',
                fontWeight: '600',
                color: '#374151',
                marginBottom: '0.5rem',
              }}>
                Part *
              </label>
              <select
                value={formData.part}
                onChange={(e) => setFormData(prev => ({ ...prev, part: parseInt(e.target.value) }))}
                required
                style={{
                  width: '100%',
                  padding: '0.75rem',
                  borderRadius: '6px',
                  border: '1px solid #D1D5DB',
                  fontSize: '1rem',
                }}
              >
                <option value={1}>Part 1 - Short personal questions</option>
                <option value={2}>Part 2 - Cue card (long turn)</option>
                <option value={3}>Part 3 - Discussion/opinion questions</option>
              </select>
            </div>

            <div>
              <label style={{
                display: 'block',
                fontWeight: '600',
                color: '#374151',
                marginBottom: '0.5rem',
              }}>
                Topic (Optional)
              </label>
              <select
                value={formData.topic || ''}
                onChange={(e) => setFormData(prev => ({ ...prev, topic: e.target.value || undefined }))}
                style={{
                  width: '100%',
                  padding: '0.75rem',
                  borderRadius: '6px',
                  border: '1px solid #D1D5DB',
                  fontSize: '1rem',
                }}
              >
                <option value="">Any topic</option>
                {topics.map(topic => (
                  <option key={topic.id} value={topic.name}>
                    {topic.name}
                  </option>
                ))}
              </select>
              <p style={{
                fontSize: '0.875rem',
                color: '#6B7280',
                marginTop: '0.25rem',
              }}>
                Leave empty to generate questions on various topics
              </p>
            </div>

            <div>
              <label style={{
                display: 'block',
                fontWeight: '600',
                color: '#374151',
                marginBottom: '0.5rem',
              }}>
                Number of Questions *
              </label>
              <input
                type="number"
                min="1"
                max="20"
                value={formData.count}
                onChange={(e) => setFormData(prev => ({ ...prev, count: parseInt(e.target.value) || 1 }))}
                required
                style={{
                  width: '100%',
                  padding: '0.75rem',
                  borderRadius: '6px',
                  border: '1px solid #D1D5DB',
                  fontSize: '1rem',
                }}
              />
              <p style={{
                fontSize: '0.875rem',
                color: '#6B7280',
                marginTop: '0.25rem',
              }}>
                Between 1 and 20 questions
              </p>
            </div>

            <div>
              <label style={{
                display: 'block',
                fontWeight: '600',
                color: '#374151',
                marginBottom: '0.5rem',
              }}>
                Creativity Level *
              </label>
              <select
                value={formData.creativity}
                onChange={(e) => setFormData(prev => ({ ...prev, creativity: e.target.value as 'safe' | 'balanced' | 'creative' }))}
                required
                style={{
                  width: '100%',
                  padding: '0.75rem',
                  borderRadius: '6px',
                  border: '1px solid #D1D5DB',
                  fontSize: '1rem',
                }}
              >
                <option value="safe">Safe - Conservative, predictable questions</option>
                <option value="balanced">Balanced - Good mix of creativity and safety</option>
                <option value="creative">Creative - More diverse and unusual questions</option>
              </select>
            </div>

            <div style={{
              display: 'flex',
              gap: '1rem',
              justifyContent: 'flex-end',
              marginTop: '1rem',
            }}>
              <button
                type="button"
                onClick={onClose}
                disabled={loading}
                style={{
                  background: '#F3F4F6',
                  color: '#374151',
                  border: 'none',
                  padding: '0.75rem 1.5rem',
                  borderRadius: '6px',
                  fontSize: '1rem',
                  fontWeight: '600',
                  cursor: loading ? 'not-allowed' : 'pointer',
                  opacity: loading ? 0.6 : 1,
                }}
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={loading}
                style={{
                  background: '#053365',
                  color: 'white',
                  border: 'none',
                  padding: '0.75rem 1.5rem',
                  borderRadius: '6px',
                  fontSize: '1rem',
                  fontWeight: '600',
                  cursor: loading ? 'not-allowed' : 'pointer',
                  opacity: loading ? 0.6 : 1,
                }}
              >
                {loading ? 'Generating...' : 'Generate Questions'}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}

