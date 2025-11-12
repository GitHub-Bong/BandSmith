'use client';

// Dummy test page to verify API integration
// Call api.runs.getResult() and see mocked JSON in console

import { useEffect, useState } from 'react';
import { useApi } from '@/api/provider';

export default function TestApiPage() {
  const api = useApi();
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [runId, setRunId] = useState<string | null>(null);

  useEffect(() => {
    async function testApi() {
      try {
        // Create a run
        console.log('Creating run...');
        const run = await api.runs.createRun();
        console.log('Created run:', run);
        setRunId(run.id);

        // Get upload URL for part 1
        console.log('Getting upload URL for part 1...');
        const uploadUrl = await api.runs.getUploadUrl(run.id, 1);
        console.log('Upload URL:', uploadUrl);

        // Submit part 1
        console.log('Submitting part 1...');
        const submitResult = await api.runs.submitPart(run.id, 1, uploadUrl.key);
        console.log('Submit result:', submitResult);

        // Wait a bit for async evaluation (P1 completes in ~1s)
        console.log('Waiting for evaluation...');
        await new Promise(resolve => setTimeout(resolve, 1200));

        // Get result
        console.log('Getting result...');
        const result = await api.runs.getResult(run.id);
        console.log('Result:', result);
        setResult(result);
      } catch (err) {
        console.error('API test error:', err);
        setError(err instanceof Error ? err.message : 'Unknown error');
      }
    }

    testApi();
  }, [api]);

  return (
    <div style={{ padding: '2rem', fontFamily: 'system-ui' }}>
      <h1>API Test Page</h1>
      <p>Check the browser console for API calls and responses.</p>
      
      {runId && (
        <div style={{ marginTop: '1rem' }}>
          <p><strong>Run ID:</strong> {runId}</p>
        </div>
      )}

      {error && (
        <div style={{ marginTop: '1rem', color: 'red' }}>
          <p><strong>Error:</strong> {error}</p>
        </div>
      )}

      {result && (
        <div style={{ marginTop: '1rem' }}>
          <p><strong>Result:</strong></p>
          <pre style={{ background: '#f5f5f5', padding: '1rem', overflow: 'auto' }}>
            {JSON.stringify(result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}

