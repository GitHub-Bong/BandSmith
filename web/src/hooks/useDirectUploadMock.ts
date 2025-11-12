// useDirectUploadMock hook
// Calls api.runs.getUploadUrl (mock), then simulates PUT to S3 and calls api.runs.submitPart
// Includes 5% failure rate simulation

import { useState, useCallback } from 'react';
import { useApi } from '@/api/provider';

export interface UseDirectUploadMockReturn {
  upload: (runId: string, part: number, audioBlob: Blob) => Promise<void>;
  isUploading: boolean;
  error: string | null;
  retry: () => void;
}

export function useDirectUploadMock(): UseDirectUploadMockReturn {
  const api = useApi();
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastUploadParams, setLastUploadParams] = useState<{
    runId: string;
    part: number;
    audioBlob: Blob;
  } | null>(null);

  const upload = useCallback(async (runId: string, part: number, audioBlob: Blob) => {
    setIsUploading(true);
    setError(null);
    setLastUploadParams({ runId, part, audioBlob });

    try {
      // Step 1: Get upload URL
      const uploadUrlResponse = await api.runs.getUploadUrl(runId, part);
      
      // Step 2: Simulate PUT to S3 with 5% failure rate
      const shouldFail = Math.random() < 0.05; // 5% failure rate
      
      if (shouldFail) {
        // Simulate network delay before failure
        await new Promise(resolve => setTimeout(resolve, 300));
        throw new Error('Upload failed: Network error');
      }
      
      // Simulate S3 PUT upload (mock - we don't actually upload)
      await new Promise(resolve => setTimeout(resolve, 400)); // Simulate upload time
      
      // Step 3: Submit part
      await api.runs.submitPart(runId, part, uploadUrlResponse.key);
      
      setIsUploading(false);
    } catch (err) {
      setIsUploading(false);
      const errorMessage = err instanceof Error ? err.message : 'Upload failed';
      setError(errorMessage);
      throw err;
    }
  }, [api]);

  const retry = useCallback(() => {
    if (lastUploadParams) {
      upload(lastUploadParams.runId, lastUploadParams.part, lastUploadParams.audioBlob);
    }
  }, [lastUploadParams, upload]);

  return {
    upload,
    isUploading,
    error,
    retry,
  };
}

