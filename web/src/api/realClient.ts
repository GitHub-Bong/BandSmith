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
  UserRun,
  UserStats,
  Topic,
  CreateTopicRequest,
  UpdateTopicRequest,
  BankItem,
  CreateBankItemRequest,
  UpdateBankItemRequest,
  BankItemStatus,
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

  async submitPart(runId: string, part: number, key: string): Promise<SubmitPartResponse> {
    return post<SubmitPartResponse>(
      `/runs/${runId}/parts/${part}/submit`,
      { key },
      { auth: true }
    );
  },

  async getResult(runId: string): Promise<GetResultResponse> {
    return get<GetResultResponse>(`/runs/${runId}/result`, { auth: true });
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
    return get<Topic[]>('/admin/topics', { auth: true });
  },

  async create(request: CreateTopicRequest): Promise<Topic> {
    return post<Topic>('/admin/topics', request, { auth: true });
  },

  async update(id: string, request: UpdateTopicRequest): Promise<Topic> {
    return put<Topic>(`/admin/topics/${id}`, request, { auth: true });
  },

  async delete(id: string): Promise<void> {
    await del<void>(`/admin/topics/${id}`, { auth: true });
  },
};

// Real Admin API - Bank Items
const realBankItemsAPI: BankItemsAPI = {
  async list(part?: number, status?: BankItemStatus): Promise<BankItem[]> {
    const params = new URLSearchParams();
    if (part !== undefined) params.append('part', part.toString());
    if (status) params.append('status', status);
    
    const query = params.toString() ? `?${params.toString()}` : '';
    return get<BankItem[]>(`/admin/banks${query}`, { auth: true });
  },

  async get(id: string): Promise<BankItem> {
    return get<BankItem>(`/admin/banks/${id}`, { auth: true });
  },

  async create(request: CreateBankItemRequest): Promise<BankItem> {
    return post<BankItem>('/admin/banks', request, { auth: true });
  },

  async update(id: string, request: UpdateBankItemRequest): Promise<BankItem> {
    return put<BankItem>(`/admin/banks/${id}`, request, { auth: true });
  },

  async delete(id: string): Promise<void> {
    await del<void>(`/admin/banks/${id}`, { auth: true });
  },

  async publish(id: string): Promise<BankItem> {
    return post<BankItem>(`/admin/banks/${id}/publish`, undefined, { auth: true });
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
