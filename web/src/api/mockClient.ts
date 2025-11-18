// Mock API client implementation
// Uses in-memory state and timeouts to simulate network/queue delays
// Deterministic fake scores & tips; status flow: QUEUED -> DONE in ~1s for P1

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
  CreateRunResponse,
  GetUploadUrlResponse,
  SubmitPartResponse,
  GetResultResponse,
  PartResult,
  Topic,
  CreateTopicRequest,
  UpdateTopicRequest,
  BankItem,
  CreateBankItemRequest,
  UpdateBankItemRequest,
  BankItemStatus,
  UserRole,
} from './contracts';

// In-memory state
interface MockState {
  runs: Map<string, {
    id: string;
    status: 'queued' | 'in_progress' | 'done';
    createdAt: string;
    parts: Map<number, {
      attemptId: string;
      status: 'queued' | 'done';
      key: string;
      result?: PartResult;
    }>;
  }>;
  users: Map<string, { id: string; username: string; password: string }>;
  tokens: Map<string, string>; // token -> userId
  topics: Map<string, Topic>;
  bankItems: Map<string, BankItem>;
}

const state: MockState = {
  runs: new Map(),
  users: new Map(),
  tokens: new Map(),
  topics: new Map(),
  bankItems: new Map(),
};

// Initialize test users
state.users.set('admin1', { id: '1', username: 'admin1', password: 'admin1' });
state.users.set('learner1', { id: '2', username: 'learner1', password: 'learner1' });

// Helper to simulate network delay
const delay = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

// Generate deterministic fake scores based on runId and part number
const generateFakeScores = (runId: string, part: number): PartResult['scores'] => {
  // Deterministic hash-like function
  const hash = (str: string) => {
    let h = 0;
    for (let i = 0; i < str.length; i++) {
      h = ((h << 5) - h) + str.charCodeAt(i);
      h = h & h; // Convert to 32bit integer
    }
    return Math.abs(h);
  };
  
  const seed = hash(runId + part.toString());
  const base = (seed % 30) + 60; // Scores between 60-90
  
  return {
    fc: base + (seed % 5),
    lr: base + ((seed * 2) % 5),
    gra: base + ((seed * 3) % 5),
    prn: base + ((seed * 4) % 5),
    overall: Math.round((base * 4 + (seed % 20)) / 4),
  };
};

// Generate deterministic fake tips
const generateFakeTips = (runId: string, part: number): string[] => {
  const hash = (str: string) => {
    let h = 0;
    for (let i = 0; i < str.length; i++) {
      h = ((h << 5) - h) + str.charCodeAt(i);
      h = h & h;
    }
    return Math.abs(h);
  };
  
  const seed = hash(runId + part.toString());
  const tipTemplates = [
    'Try to speak more fluently without long pauses.',
    'Use a wider range of vocabulary to express your ideas.',
    'Pay attention to grammatical accuracy in complex sentences.',
    'Work on your pronunciation of key words.',
    'Practice connecting your ideas more smoothly.',
  ];
  
  const numTips = 2 + (seed % 3); // 2-4 tips
  const tips: string[] = [];
  for (let i = 0; i < numTips; i++) {
    tips.push(tipTemplates[(seed + i) % tipTemplates.length]);
  }
  
  return tips;
};

// Mock Auth API
const mockAuthAPI: AuthAPI = {
  async login(creds: LoginCredentials): Promise<LoginResponse> {
    await delay(300); // Simulate network delay
    
    // Check if user exists, or create on-the-fly for any username
    let user = state.users.get(creds.username);
    if (!user) {
      // Auto-create user for any username (for testing)
      const userId = `user_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
      user = { id: userId, username: creds.username, password: creds.password };
      state.users.set(creds.username, user);
    } else if (user.password !== creds.password) {
      throw new Error('Invalid credentials');
    }
    
    // Determine role: ADMIN if username starts with 'admin', else LEARNER
    const role: UserRole = creds.username.toLowerCase().startsWith('admin') ? 'ADMIN' : 'LEARNER';
    
    const token = `mock_token_${user.id}_${Date.now()}`;
    state.tokens.set(token, user.id);
    
    return {
      token,
      role,
      user: {
        id: user.id,
        username: user.username,
      },
    };
  },
};

// Mock Runs API
const mockRunsAPI: RunsAPI = {
  async createRun(): Promise<CreateRunResponse> {
    await delay(200); // Simulate network delay
    
    const runId = `run_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    const run = {
      id: runId,
      status: 'queued' as const,
      createdAt: new Date().toISOString(),
      parts: new Map<number, any>(),
    };
    
    state.runs.set(runId, run);
    
    return {
      id: runId,
      status: 'queued',
      createdAt: run.createdAt,
    };
  },
  
  async getUploadUrl(runId: string, part: number): Promise<GetUploadUrlResponse> {
    await delay(150); // Simulate network delay
    
    const run = state.runs.get(runId);
    if (!run) {
      throw new Error(`Run ${runId} not found`);
    }
    
    const key = `audio/${runId}/part_${part}_${Date.now()}.wav`;
    
    return {
      url: `https://s3.mock.amazonaws.com/mock-bucket/${key}`,
      headers: {
        'Content-Type': 'audio/wav',
      },
      key,
    };
  },
  
  async submitPart(runId: string, part: number, key: string): Promise<SubmitPartResponse> {
    await delay(200); // Simulate network delay
    
    const run = state.runs.get(runId);
    if (!run) {
      throw new Error(`Run ${runId} not found`);
    }
    
    const attemptId = `attempt_${runId}_${part}_${Date.now()}`;
    
    // Store the attempt
    run.parts.set(part, {
      attemptId,
      status: 'queued',
      key,
    });
    
    // For P1, simulate async evaluation completing in ~1s
    if (part === 1) {
      setTimeout(async () => {
        await delay(800); // Total ~1s from submission
        const partData = run.parts.get(part);
        if (partData) {
          partData.status = 'done';
          partData.result = {
            n: part,
            scores: generateFakeScores(runId, part),
            tips: generateFakeTips(runId, part),
          };
          
          // Update run status if all parts are done
          const allDone = Array.from(run.parts.values()).every(p => p.status === 'done');
          if (allDone) {
            run.status = 'done';
          } else {
            run.status = 'in_progress';
          }
        }
      }, 200);
    }
    
    return {
      status: 'queued',
      attemptId,
    };
  },
  
  async getResult(runId: string): Promise<GetResultResponse> {
    await delay(100); // Simulate network delay
    
    const run = state.runs.get(runId);
    if (!run) {
      throw new Error(`Run ${runId} not found`);
    }
    
    const parts: PartResult[] = [];
    let latestUpdate = run.createdAt;
    
    for (const [partNum, partData] of run.parts.entries()) {
      if (partData.status === 'done' && partData.result) {
        parts.push(partData.result);
        // Update latestUpdate if this part was updated more recently
        // (In real implementation, this would come from the backend)
      }
    }
    
    return {
      parts,
      updatedAt: latestUpdate,
    };
  },
};

// Mock Eval API (internal, minimal implementation)
const mockEvalAPI: EvalAPI = {};

// Mock Topics API
const mockTopicsAPI: TopicsAPI = {
  async list(): Promise<Topic[]> {
    await delay(150);
    return Array.from(state.topics.values());
  },
  
  async create(request: CreateTopicRequest): Promise<Topic> {
    await delay(200);
    const id = `topic_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    const now = new Date().toISOString();
    const topic: Topic = {
      id,
      name: request.name,
      createdAt: now,
      updatedAt: now,
    };
    state.topics.set(id, topic);
    return topic;
  },
  
  async update(id: string, request: UpdateTopicRequest): Promise<Topic> {
    await delay(200);
    const topic = state.topics.get(id);
    if (!topic) {
      throw new Error(`Topic ${id} not found`);
    }
    topic.name = request.name;
    topic.updatedAt = new Date().toISOString();
    return topic;
  },
  
  async delete(id: string): Promise<void> {
    await delay(150);
    if (!state.topics.has(id)) {
      throw new Error(`Topic ${id} not found`);
    }
    state.topics.delete(id);
    // Also delete bank items associated with this topic
    for (const [itemId, item] of state.bankItems.entries()) {
      if (item.topic.id === id) {
        state.bankItems.delete(itemId);
      }
    }
  },
};

// Mock Bank Items API
const mockBankItemsAPI: BankItemsAPI = {
  async list(part?: number, status?: BankItemStatus): Promise<BankItem[]> {
    await delay(150);
    let items = Array.from(state.bankItems.values());
    
    if (part !== undefined) {
      items = items.filter(item => item.part === part);
    }
    
    if (status !== undefined) {
      items = items.filter(item => item.status === status);
    }
    
    return items;
  },
  
  async get(id: string): Promise<BankItem> {
    await delay(100);
    const item = state.bankItems.get(id);
    if (!item) {
      throw new Error(`Bank item ${id} not found`);
    }
    return item;
  },
  
  async create(request: CreateBankItemRequest): Promise<BankItem> {
    await delay(200);
    const topic = state.topics.get(request.topicId);
    if (!topic) {
      throw new Error(`Topic ${request.topicId} not found`);
    }
    
    const id = `bank_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    const now = new Date().toISOString();
    const item: BankItem = {
      id,
      text: request.text,
      topic,
      status: request.status || 'DRAFT',
      part: request.part,
      createdAt: now,
      updatedAt: now,
    };
    state.bankItems.set(id, item);
    return item;
  },
  
  async update(id: string, request: UpdateBankItemRequest): Promise<BankItem> {
    await delay(200);
    const item = state.bankItems.get(id);
    if (!item) {
      throw new Error(`Bank item ${id} not found`);
    }
    
    if (request.text !== undefined) {
      item.text = request.text;
    }
    
    if (request.topicId !== undefined) {
      const topic = state.topics.get(request.topicId);
      if (!topic) {
        throw new Error(`Topic ${request.topicId} not found`);
      }
      item.topic = topic;
    }
    
    if (request.status !== undefined) {
      item.status = request.status;
    }
    
    item.updatedAt = new Date().toISOString();
    return item;
  },
  
  async delete(id: string): Promise<void> {
    await delay(150);
    if (!state.bankItems.has(id)) {
      throw new Error(`Bank item ${id} not found`);
    }
    state.bankItems.delete(id);
  },
  
  async publish(id: string): Promise<BankItem> {
    await delay(200);
    const item = state.bankItems.get(id);
    if (!item) {
      throw new Error(`Bank item ${id} not found`);
    }
    
    if (item.status !== 'DRAFT') {
      throw new Error(`Can only publish DRAFT items, current status: ${item.status}`);
    }
    
    item.status = 'APPROVED';
    item.updatedAt = new Date().toISOString();
    return item;
  },
};

// Mock Admin API
const mockAdminAPI: AdminAPI = {
  topics: mockTopicsAPI,
  bankItems: mockBankItemsAPI,
};

// Combined Mock API
export const mockAPI: API = {
  auth: mockAuthAPI,
  runs: mockRunsAPI,
  eval: mockEvalAPI,
  admin: mockAdminAPI,
};

// Helper function to get APPROVED questions for a part (used by runner)
export function getApprovedQuestionsForPart(part: number): string[] {
  const items = Array.from(state.bankItems.values())
    .filter(item => item.part === part && item.status === 'APPROVED')
    .map(item => item.text);
  return items;
}

