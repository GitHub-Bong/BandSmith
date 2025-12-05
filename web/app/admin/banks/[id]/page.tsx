'use client';

// Admin edit bank item page

import { useState, useEffect } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { useApi } from '@/api/provider';
import { RoleGuard } from '@/auth/RoleGuard';
import type { Topic, BankItem } from '@/api/contracts';

function EditBankItemPageContent() {
  const api = useApi();
  const router = useRouter();
  const params = useParams();
  const id = params.id as string;

  const [topics, setTopics] = useState<Topic[]>([]);
  const [bankItem, setBankItem] = useState<BankItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [formData, setFormData] = useState({
    text: '',
    topicId: '',
    part: 1,
    status: 'DRAFT' as const,
  });

  useEffect(() => {
    loadData();
  }, [id]);

  const loadData = async () => {
    try {
      setLoading(true);
      const [topicsList, item] = await Promise.all([
        api.admin.topics.list(),
        api.admin.bankItems.get(id),
      ]);
      setTopics(topicsList);
      setBankItem(item);
      setFormData({
        text: item.text,
        topicId: item.topic.id,
        part: item.part,
        status: item.status,
      });
    } catch (err) {
      console.error('Failed to load data:', err);
      alert('Failed to load bank item');
      router.push('/admin/banks');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.text.trim() || !formData.topicId) {
      alert('Please fill in all required fields');
      return;
    }

    try {
      setSaving(true);
      await api.admin.bankItems.update(id, {
        text: formData.text,
        topicId: formData.topicId,
        part: formData.part,
        status: formData.status,
      });
      router.push('/admin/banks');
    } catch (err) {
      console.error('Failed to update bank item:', err);
      alert('Failed to update bank item');
      setSaving(false);
    }
  };

  const handlePublish = async () => {
    try {
      setSaving(true);
      await api.admin.bankItems.publish(id);
      router.push('/admin/banks');
    } catch (err) {
      console.error('Failed to publish bank item:', err);
      alert(err instanceof Error ? err.message : 'Failed to publish bank item');
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!confirm('Are you sure you want to delete this bank item?')) {
      return;
    }
    try {
      await api.admin.bankItems.delete(id);
      router.push('/admin/banks');
    } catch (err) {
      console.error('Failed to delete bank item:', err);
      alert('Failed to delete bank item');
    }
  };

  if (loading) {
    return (
      <div style={{
        minHeight: '100vh',
        background: '#F9FAFB',
        padding: '2rem',
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
      }}>
        <div style={{ color: '#6B7280' }}>Loading...</div>
      </div>
    );
  }

  if (!bankItem) {
    return null;
  }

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
            Edit Question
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
            </div>

            <div>
              <label style={{
                display: 'block',
                fontWeight: '600',
                color: '#374151',
                marginBottom: '0.5rem',
              }}>
                Part
              </label>
              <div style={{
                padding: '0.75rem',
                background: '#F3F4F6',
                borderRadius: '6px',
                color: '#6B7280',
              }}>
                Part {formData.part} (cannot be changed)
              </div>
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
              justifyContent: 'space-between',
              marginTop: '1rem',
            }}>
              <button
                type="button"
                onClick={handleDelete}
                style={{
                  background: '#FEE2E2',
                  color: '#DC2626',
                  border: 'none',
                  padding: '0.75rem 1.5rem',
                  borderRadius: '6px',
                  fontSize: '1rem',
                  fontWeight: '600',
                  cursor: 'pointer',
                }}
              >
                Delete
              </button>
              <div style={{
                display: 'flex',
                gap: '1rem',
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
                {formData.status === 'DRAFT' && (
                  <button
                    type="button"
                    onClick={handlePublish}
                    disabled={saving}
                    style={{
                      background: '#10B981',
                      color: 'white',
                      border: 'none',
                      padding: '0.75rem 1.5rem',
                      borderRadius: '6px',
                      fontSize: '1rem',
                      fontWeight: '600',
                      cursor: saving ? 'not-allowed' : 'pointer',
                      opacity: saving ? 0.6 : 1,
                    }}
                  >
                    Publish
                  </button>
                )}
                <button
                  type="submit"
                  disabled={saving}
                  style={{
                    background: '#053365',
                    color: 'white',
                    border: 'none',
                    padding: '0.75rem 1.5rem',
                    borderRadius: '6px',
                    fontSize: '1rem',
                    fontWeight: '600',
                    cursor: saving ? 'not-allowed' : 'pointer',
                    opacity: saving ? 0.6 : 1,
                  }}
                >
                  {saving ? 'Saving...' : 'Save Changes'}
                </button>
              </div>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}

export default function EditBankItemPage() {
  return (
    <RoleGuard>
      <EditBankItemPageContent />
    </RoleGuard>
  );
}

