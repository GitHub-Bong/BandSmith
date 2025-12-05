'use client';

// Admin banks list page
// Shows all bank items with filtering by status and part

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useApi } from '@/api/provider';
import { RoleGuard } from '@/auth/RoleGuard';
import type { BankItem, BankItemStatus, Topic } from '@/api/contracts';

function BanksPageContent() {
  const api = useApi();
  const router = useRouter();
  const [bankItems, setBankItems] = useState<BankItem[]>([]);
  const [topics, setTopics] = useState<Topic[]>([]);
  const [loading, setLoading] = useState(true);
  const [filterPart, setFilterPart] = useState<number | undefined>(undefined);
  const [filterStatus, setFilterStatus] = useState<BankItemStatus | undefined>(undefined);
  const [filterTopic, setFilterTopic] = useState<string | undefined>(undefined);
  const [showTopicForm, setShowTopicForm] = useState(false);
  const [newTopicName, setNewTopicName] = useState('');

  useEffect(() => {
    loadData();
  }, [filterPart, filterStatus, filterTopic]);

  const loadData = async () => {
    try {
      setLoading(true);
      console.log('Loading admin data...', { filterPart, filterStatus, filterTopic });
      
      const [items, topicsList] = await Promise.all([
        api.admin.bankItems.list(filterPart, filterStatus),
        api.admin.topics.list(),
      ]);
      
      console.log('API responses:', {
        itemsCount: Array.isArray(items) ? items.length : 'not an array',
        itemsType: typeof items,
        itemsSample: Array.isArray(items) ? items.slice(0, 2) : items,
        topicsCount: Array.isArray(topicsList) ? topicsList.length : 'not an array',
        topicsType: typeof topicsList,
        topicsSample: Array.isArray(topicsList) ? topicsList.slice(0, 2) : topicsList,
      });
      
      // Ensure both are arrays to prevent .map() errors
      const safeItems = Array.isArray(items) ? items : [];
      const safeTopicsList = Array.isArray(topicsList) ? topicsList : [];
      
      console.log('Safe arrays:', {
        safeItemsCount: safeItems.length,
        safeTopicsCount: safeTopicsList.length,
      });
      
      // Filter by topic if selected
      let filteredItems = safeItems;
      if (filterTopic) {
        filteredItems = safeItems.filter(item => item.topic?.id === filterTopic);
      }
      
      // Sort by part: Part 1 first, Part 3 last
      filteredItems.sort((a, b) => a.part - b.part);
      
      setBankItems(filteredItems);
      setTopics(safeTopicsList);
      
      console.log('Data loaded successfully:', {
        bankItemsCount: filteredItems.length,
        topicsCount: safeTopicsList.length,
      });
    } catch (err) {
      console.error('Failed to load data:', err);
      // Log detailed error information
      if (err instanceof Error) {
        console.error('Error message:', err.message);
        console.error('Error stack:', err.stack);
      }
      // Set to empty arrays on error to prevent .map() errors
      setBankItems([]);
      setTopics([]);
      // Show user-friendly error message
      alert(`Failed to load data: ${err instanceof Error ? err.message : 'Unknown error'}\n\nPlease check the browser console for details.`);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateTopic = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTopicName.trim()) {
      return;
    }
    try {
      const newTopic = await api.admin.topics.create({ name: newTopicName.trim() });
      console.log('Topic created successfully:', newTopic);
      setNewTopicName('');
      setShowTopicForm(false);
      // Reload data to show the new topic
      await loadData();
    } catch (err) {
      console.error('Failed to create topic:', err);
      const errorMessage = err instanceof Error ? err.message : 'Failed to create topic';
      alert(`Error creating topic: ${errorMessage}\n\nPlease check the browser console for details.`);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Are you sure you want to delete this bank item?')) {
      return;
    }
    try {
      await api.admin.bankItems.delete(id);
      loadData();
    } catch (err) {
      console.error('Failed to delete bank item:', err);
      alert('Failed to delete bank item');
    }
  };

  const handlePublish = async (id: string) => {
    try {
      await api.admin.bankItems.publish(id);
      loadData();
    } catch (err) {
      console.error('Failed to publish bank item:', err);
      alert(err instanceof Error ? err.message : 'Failed to publish bank item');
    }
  };

  const getStatusColor = (status: BankItemStatus): string => {
    switch (status) {
      case 'DRAFT':
        return '#6B7280';
      case 'APPROVED':
        return '#10B981';
      case 'ARCHIVED':
        return '#DC2626';
      default:
        return '#6B7280';
    }
  };

  return (
    <div style={{
      minHeight: '100vh',
      background: '#F9FAFB',
      padding: '2rem',
    }}>
      <div style={{
        maxWidth: '1200px',
        margin: '0 auto',
      }}>
        {/* Header */}
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '2rem',
        }}>
          <h1 
            data-testid="admin-banks-header"
            style={{
              fontSize: '2rem',
              fontWeight: '700',
              color: '#1F2937',
            }}
          >
            Question Banks
          </h1>
          <button
            onClick={() => router.push('/admin/banks/new')}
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
            + New Question
          </button>
        </div>

        {/* Topics Section */}
        <div style={{
          background: 'white',
          padding: '1.5rem',
          borderRadius: '8px',
          marginBottom: '1.5rem',
        }}>
          <div style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            marginBottom: '1rem',
          }}>
            <h2 style={{
              fontSize: '1.25rem',
              fontWeight: '600',
              color: '#1F2937',
            }}>
              Topics
            </h2>
            {!showTopicForm && (
              <button
                onClick={() => setShowTopicForm(true)}
                style={{
                  background: '#F3F4F6',
                  color: '#374151',
                  border: 'none',
                  padding: '0.5rem 1rem',
                  borderRadius: '6px',
                  fontSize: '0.875rem',
                  fontWeight: '600',
                  cursor: 'pointer',
                }}
              >
                + New Topic
              </button>
            )}
          </div>
          {showTopicForm && (
            <form onSubmit={handleCreateTopic} style={{
              display: 'flex',
              gap: '0.5rem',
              marginBottom: '1rem',
            }}>
              <input
                type="text"
                value={newTopicName}
                onChange={(e) => setNewTopicName(e.target.value)}
                placeholder="Topic name"
                required
                style={{
                  flex: 1,
                  padding: '0.5rem',
                  borderRadius: '6px',
                  border: '1px solid #D1D5DB',
                  fontSize: '1rem',
                }}
              />
              <button
                type="submit"
                style={{
                  background: '#053365',
                  color: 'white',
                  border: 'none',
                  padding: '0.5rem 1rem',
                  borderRadius: '6px',
                  fontSize: '0.875rem',
                  fontWeight: '600',
                  cursor: 'pointer',
                }}
              >
                Create
              </button>
              <button
                type="button"
                onClick={() => {
                  setShowTopicForm(false);
                  setNewTopicName('');
                }}
                style={{
                  background: '#F3F4F6',
                  color: '#374151',
                  border: 'none',
                  padding: '0.5rem 1rem',
                  borderRadius: '6px',
                  fontSize: '0.875rem',
                  fontWeight: '600',
                  cursor: 'pointer',
                }}
              >
                Cancel
              </button>
            </form>
          )}
          <div style={{
            display: 'flex',
            flexWrap: 'wrap',
            gap: '0.5rem',
          }}>
            {topics.map(topic => (
              <span
                key={topic.id}
                style={{
                  background: '#E0E7FF',
                  color: '#053365',
                  padding: '0.5rem 1rem',
                  borderRadius: '6px',
                  fontSize: '0.875rem',
                  fontWeight: '500',
                }}
              >
                {topic.name}
              </span>
            ))}
            {topics.length === 0 && (
              <span style={{ color: '#6B7280', fontSize: '0.875rem' }}>
                No topics yet. Create one to get started.
              </span>
            )}
          </div>
        </div>

        {/* Filters */}
        <div style={{
          background: 'white',
          padding: '1.5rem',
          borderRadius: '8px',
          marginBottom: '1.5rem',
          display: 'flex',
          gap: '1rem',
          alignItems: 'center',
        }}>
          <label style={{ fontWeight: '600', color: '#374151' }}>Part:</label>
          <select
            value={filterPart ?? ''}
            onChange={(e) => setFilterPart(e.target.value ? parseInt(e.target.value) : undefined)}
            style={{
              padding: '0.5rem',
              borderRadius: '6px',
              border: '1px solid #D1D5DB',
              fontSize: '1rem',
            }}
          >
            <option value="">All Parts</option>
            <option value="1">Part 1</option>
            <option value="2">Part 2</option>
            <option value="3">Part 3</option>
          </select>

          <label style={{ fontWeight: '600', color: '#374151', marginLeft: '1rem' }}>Status:</label>
          <select
            value={filterStatus ?? ''}
            onChange={(e) => setFilterStatus(e.target.value as BankItemStatus || undefined)}
            style={{
              padding: '0.5rem',
              borderRadius: '6px',
              border: '1px solid #D1D5DB',
              fontSize: '1rem',
            }}
          >
            <option value="">All Statuses</option>
            <option value="DRAFT">Draft</option>
            <option value="APPROVED">Approved</option>
            <option value="ARCHIVED">Archived</option>
          </select>

          <label style={{ fontWeight: '600', color: '#374151', marginLeft: '1rem' }}>Topic:</label>
          <select
            value={filterTopic ?? ''}
            onChange={(e) => setFilterTopic(e.target.value || undefined)}
            style={{
              padding: '0.5rem',
              borderRadius: '6px',
              border: '1px solid #D1D5DB',
              fontSize: '1rem',
            }}
          >
            <option value="">All Topics</option>
            {topics.map(topic => (
              <option key={topic.id} value={topic.id}>
                {topic.name}
              </option>
            ))}
          </select>
        </div>

        {/* Bank Items List */}
        {loading ? (
          <div style={{ textAlign: 'center', padding: '3rem', color: '#6B7280' }}>
            Loading...
          </div>
        ) : bankItems.length === 0 ? (
          <div style={{
            background: 'white',
            padding: '3rem',
            borderRadius: '8px',
            textAlign: 'center',
            color: '#6B7280',
          }}>
            No bank items found. Create your first question!
          </div>
        ) : (
          <div style={{
            display: 'grid',
            gap: '1rem',
          }}>
            {bankItems.map((item) => (
              <div
                key={item.id}
                style={{
                  background: 'white',
                  padding: '1.5rem',
                  borderRadius: '8px',
                  border: '1px solid #E5E7EB',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'start',
                }}
              >
                <div style={{ flex: 1 }}>
                  <div style={{
                    display: 'flex',
                    gap: '1rem',
                    alignItems: 'center',
                    marginBottom: '0.5rem',
                  }}>
                    <span style={{
                      background: '#053365',
                      color: 'white',
                      padding: '0.25rem 0.75rem',
                      borderRadius: '4px',
                      fontSize: '0.875rem',
                      fontWeight: '600',
                    }}>
                      Part {item.part}
                    </span>
                    <span style={{
                      background: getStatusColor(item.status),
                      color: 'white',
                      padding: '0.25rem 0.75rem',
                      borderRadius: '4px',
                      fontSize: '0.875rem',
                      fontWeight: '600',
                    }}>
                      {item.status}
                    </span>
                    <span style={{
                      color: '#6B7280',
                      fontSize: '0.875rem',
                    }}>
                      {item.topic.name}
                    </span>
                  </div>
                  <p style={{
                    fontSize: '1rem',
                    color: '#1F2937',
                    margin: 0,
                  }}>
                    {item.text}
                  </p>
                </div>
                <div style={{
                  display: 'flex',
                  gap: '0.5rem',
                  marginLeft: '1rem',
                }}>
                  <button
                    onClick={() => router.push(`/admin/banks/${item.id}`)}
                    style={{
                      background: '#F3F4F6',
                      color: '#374151',
                      border: 'none',
                      padding: '0.5rem 1rem',
                      borderRadius: '6px',
                      fontSize: '0.875rem',
                      fontWeight: '600',
                      cursor: 'pointer',
                    }}
                  >
                    Edit
                  </button>
                  {item.status === 'DRAFT' && (
                    <button
                      onClick={() => handlePublish(item.id)}
                      style={{
                        background: '#10B981',
                        color: 'white',
                        border: 'none',
                        padding: '0.5rem 1rem',
                        borderRadius: '6px',
                        fontSize: '0.875rem',
                        fontWeight: '600',
                        cursor: 'pointer',
                      }}
                    >
                      Publish
                    </button>
                  )}
                  <button
                    onClick={() => handleDelete(item.id)}
                    style={{
                      background: '#FEE2E2',
                      color: '#DC2626',
                      border: 'none',
                      padding: '0.5rem 1rem',
                      borderRadius: '6px',
                      fontSize: '0.875rem',
                      fontWeight: '600',
                      cursor: 'pointer',
                    }}
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default function BanksPage() {
  return (
    <RoleGuard>
      <BanksPageContent />
    </RoleGuard>
  );
}
