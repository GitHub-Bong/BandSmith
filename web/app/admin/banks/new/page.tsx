'use client';

// Admin create new bank item page

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useApi } from '@/api/provider';
import { RoleGuard } from '@/auth/RoleGuard';
import type { Topic } from '@/api/contracts';

function NewBankItemPageContent() {
  const api = useApi();
  const router = useRouter();
  const [topics, setTopics] = useState<Topic[]>([]);
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    text: '',
    topicId: '',
    part: 1,
    status: 'DRAFT' as const,
  });

  useEffect(() => {
    loadTopics();
  }, []);

  const loadTopics = async () => {
    try {
      const topicsList = await api.admin.topics.list();
      setTopics(topicsList);
      if (topicsList.length > 0 && !formData.topicId) {
        setFormData(prev => ({ ...prev, topicId: topicsList[0].id }));
      }
    } catch (err) {
      console.error('Failed to load topics:', err);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.text.trim() || !formData.topicId) {
      alert('Please fill in all required fields');
      return;
    }

    try {
      setLoading(true);
      await api.admin.bankItems.create({
        text: formData.text,
        topicId: formData.topicId,
        part: formData.part,
        status: formData.status,
      });
      router.push('/admin/banks');
    } catch (err) {
      console.error('Failed to create bank item:', err);
      alert('Failed to create bank item');
      setLoading(false);
    }
  };

  return (
    <div style={{
      minHeight: '100vh',
      background: '#F9FAFB',
      padding: '2rem',
    }}>
      <div style={{
        maxWidth: '800px',
        margin: '0 auto',
      }}>
        <div style={{
          marginBottom: '2rem',
        }}>
          <button
            onClick={() => router.back()}
            style={{
              background: 'transparent',
              border: 'none',
              color: '#053365',
              fontSize: '1rem',
              cursor: 'pointer',
              marginBottom: '1rem',
            }}
          >
            ← Back
          </button>
          <h1 style={{
            fontSize: '2rem',
            fontWeight: '700',
            color: '#1F2937',
          }}>
            New Question
          </h1>
        </div>

        <form onSubmit={handleSubmit}>
          <div style={{
            background: 'white',
            padding: '2rem',
            borderRadius: '8px',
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
                Question Text *
              </label>
              <textarea
                value={formData.text}
                onChange={(e) => setFormData(prev => ({ ...prev, text: e.target.value }))}
                required
                rows={4}
                style={{
                  width: '100%',
                  padding: '0.75rem',
                  borderRadius: '6px',
                  border: '1px solid #D1D5DB',
                  fontSize: '1rem',
                  fontFamily: 'inherit',
                  resize: 'vertical',
                }}
                placeholder="Enter the question text..."
              />
            </div>

            <div>
              <label style={{
                display: 'block',
                fontWeight: '600',
                color: '#374151',
                marginBottom: '0.5rem',
              }}>
                Topic *
              </label>
              {topics.length === 0 ? (
                <div style={{
                  padding: '1rem',
                  background: '#F3F4F6',
                  borderRadius: '6px',
                  color: '#6B7280',
                }}>
                  No topics available. Please create a topic first.
                </div>
              ) : (
                <select
                  value={formData.topicId}
                  onChange={(e) => setFormData(prev => ({ ...prev, topicId: e.target.value }))}
                  required
                  style={{
                    width: '100%',
                    padding: '0.75rem',
                    borderRadius: '6px',
                    border: '1px solid #D1D5DB',
                    fontSize: '1rem',
                  }}
                >
                  {topics.map(topic => (
                    <option key={topic.id} value={topic.id}>
                      {topic.name}
                    </option>
                  ))}
                </select>
              )}
            </div>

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
                <option value={1}>Part 1</option>
                <option value={2}>Part 2</option>
                <option value={3}>Part 3</option>
              </select>
            </div>

            <div>
              <label style={{
                display: 'block',
                fontWeight: '600',
                color: '#374151',
                marginBottom: '0.5rem',
              }}>
                Status
              </label>
              <select
                value={formData.status}
                onChange={(e) => setFormData(prev => ({ ...prev, status: e.target.value as 'DRAFT' | 'APPROVED' | 'ARCHIVED' }))}
                style={{
                  width: '100%',
                  padding: '0.75rem',
                  borderRadius: '6px',
                  border: '1px solid #D1D5DB',
                  fontSize: '1rem',
                }}
              >
                <option value="DRAFT">Draft</option>
                <option value="APPROVED">Approved</option>
                <option value="ARCHIVED">Archived</option>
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
                onClick={() => router.back()}
                style={{
                  background: '#F3F4F6',
                  color: '#374151',
                  border: 'none',
                  padding: '0.75rem 1.5rem',
                  borderRadius: '6px',
                  fontSize: '1rem',
                  fontWeight: '600',
                  cursor: 'pointer',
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
                {loading ? 'Creating...' : 'Create Question'}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}

export default function NewBankItemPage() {
  return (
    <RoleGuard>
      <NewBankItemPageContent />
    </RoleGuard>
  );
}

