// Real API client implementation
// Uses actual HTTP requests to Django backend

import type {
  API,
  AuthAPI,
  RunsAPI,
  EvalAPI,
  AdminAPI,
  TopicsAPI,
  BankItemsAPI,
  LoginCredentials,
  LoginResponse,
  RegisterRequest,
  RegisterResponse,
  CreateRunResponse,
  GetUploadUrlResponse,
  SubmitPartRequest,
  SubmitPartResponse,
  GetResultResponse,
  GetQuestionsResponse,
  UserRun,
  UserStats,
  Topic,
  CreateTopicRequest,
  UpdateTopicRequest,
  BankItem,
  CreateBankItemRequest,
  UpdateBankItemRequest,
  BankItemStatus,
  GenerateQuestionsRequest,
  GenerateQuestionsResponse,
} from './contracts';
import { get, post, put, del } from './httpClient';

// Real Auth API
const realAuthAPI: AuthAPI = {
  async login(creds: LoginCredentials): Promise<LoginResponse> {
    return post<LoginResponse>('/auth/login', creds, { auth: false });
  },

  async register(payload: RegisterRequest): Promise<RegisterResponse> {
    return post<RegisterResponse>('/auth/register', payload, { auth: false });
  },
};

// Real Runs API
const realRunsAPI: RunsAPI = {
  async createRun(): Promise<CreateRunResponse> {
    const response = await post<{ runId: string }>('/runs', undefined, { auth: true });
    
    return {
      id: response.runId,
      status: 'queued',
      createdAt: new Date().toISOString(),
    };
  },

  async getUploadUrl(runId: string, part: number): Promise<GetUploadUrlResponse> {
    return post<GetUploadUrlResponse>(
      `/runs/${runId}/parts/${part}/upload-url`,
      undefined,
      { auth: true }
    );
  },

  async submitPart(runId: string, part: number, key: string, questionText?: string): Promise<SubmitPartResponse> {
    const payload: { key: string; question_text?: string } = { key };
    if (questionText) {
      payload.question_text = questionText;
    }
    return post<SubmitPartResponse>(
      `/runs/${runId}/parts/${part}/submit`,
      payload,
      { auth: true }
    );
  },

  async getResult(runId: string): Promise<GetResultResponse> {
    return get<GetResultResponse>(`/runs/${runId}/result`, { auth: true });
  },

  async getQuestions(part: number): Promise<GetQuestionsResponse> {
    return get<GetQuestionsResponse>(`/questions/${part}`, { auth: true });
  },

  async getUserRuns(): Promise<UserRun[]> {
    return get<UserRun[]>('/users/me/runs', { auth: true });
  },

  async getUserStats(): Promise<UserStats> {
    return get<UserStats>('/users/me/stats', { auth: true });
  },
};

// Real Eval API (internal, minimal implementation)
const realEvalAPI: EvalAPI = {};

// Real Admin API - Topics
const realTopicsAPI: TopicsAPI = {
  async list(): Promise<Topic[]> {
    return get<Topic[]>('/api/admin/topics/', { auth: true });
  },

  async create(request: CreateTopicRequest): Promise<Topic> {
    return post<Topic>('/api/admin/topics/', request, { auth: true });
  },

  async update(id: string, request: UpdateTopicRequest): Promise<Topic> {
    return put<Topic>(`/api/admin/topics/${id}/`, request, { auth: true });
  },

  async delete(id: string): Promise<void> {
    await del<void>(`/api/admin/topics/${id}/`, { auth: true });
  },
};

// Real Admin API - Bank Items
const realBankItemsAPI: BankItemsAPI = {
  async list(part?: number, status?: BankItemStatus): Promise<BankItem[]> {
    const params = new URLSearchParams();
    if (part !== undefined) params.append('part', part.toString());
    if (status) params.append('status', status);
    
    const query = params.toString() ? `?${params.toString()}` : '';
    // DRF router expects trailing slash: /api/admin/banks/ (with or without query params)
    return get<BankItem[]>(`/api/admin/banks/${query}`, { auth: true });
  },

  async get(id: string): Promise<BankItem> {
    return get<BankItem>(`/api/admin/banks/${id}/`, { auth: true });
  },

  async create(request: CreateBankItemRequest): Promise<BankItem> {
    return post<BankItem>('/api/admin/banks/', request, { auth: true });
  },

  async update(id: string, request: UpdateBankItemRequest): Promise<BankItem> {
    return put<BankItem>(`/api/admin/banks/${id}/`, request, { auth: true });
  },

  async delete(id: string): Promise<void> {
    await del<void>(`/api/admin/banks/${id}/`, { auth: true });
  },

  async publish(id: string): Promise<BankItem> {
    return post<BankItem>(`/api/admin/banks/${id}/publish/`, undefined, { auth: true });
  },

  async generateQuestions(request: GenerateQuestionsRequest): Promise<GenerateQuestionsResponse> {
    return post<GenerateQuestionsResponse>('/api/admin/banks/generate-questions', request, { auth: true });
  },
};

// Real Admin API
const realAdminAPI: AdminAPI = {
  topics: realTopicsAPI,
  bankItems: realBankItemsAPI,
};

// Combined Real API
export const realAPI: API = {
  auth: realAuthAPI,
  runs: realRunsAPI,
  eval: realEvalAPI,
  admin: realAdminAPI,
};
