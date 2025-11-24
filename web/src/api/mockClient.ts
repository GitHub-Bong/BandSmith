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
  RegisterRequest,
  RegisterResponse,
  CreateRunResponse,
  GetUploadUrlResponse,
  SubmitPartResponse,
  GetResultResponse,
  PartResult,
  UserRun,
  UserStats,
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
// Returns IELTS band scores (0-9 scale with 0.5 increments, typically 4.0-9.0)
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
  
  // Generate base score between 4.0-8.5 (realistic IELTS range)
  // Using 0.5 increments: 4.0, 4.5, 5.0, ..., 8.5
  const baseInt = (seed % 10); // 0-9
  const baseDecimal = ((seed * 2) % 2) * 0.5; // 0.0 or 0.5
  const base = 4.0 + baseInt * 0.5 + baseDecimal; // 4.0 to 8.5 in 0.5 steps
  
  // Generate sub-scores with small variations (±0.5) from base
  const variation1 = ((seed % 3) - 1) * 0.5; // -0.5, 0, or 0.5
  const variation2 = (((seed * 2) % 3) - 1) * 0.5;
  const variation3 = (((seed * 3) % 3) - 1) * 0.5;
  const variation4 = (((seed * 4) % 3) - 1) * 0.5;
  
  // Clamp scores to valid IELTS range (0-9) and round to nearest 0.5
  const clampAndRound = (score: number): number => {
    const clamped = Math.max(0, Math.min(9, score));
    return Math.round(clamped * 2) / 2; // Round to nearest 0.5
  };
  
  const fc = clampAndRound(base + variation1);
  const lr = clampAndRound(base + variation2);
  const gra = clampAndRound(base + variation3);
  const prn = clampAndRound(base + variation4);
  
  // Overall is average of the four sub-scores, rounded to nearest 0.5
  const overall = clampAndRound((fc + lr + gra + prn) / 4);
  
  return {
    fc,
    lr,
    gra,
    prn,
    overall,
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

  async register(payload: RegisterRequest): Promise<RegisterResponse> {
    await delay(300); // Simulate network delay
    
    // Validate password match
    if (payload.password !== payload.confirmPassword) {
      throw new Error('Passwords do not match');
    }
    
    // Check if username already exists
    if (state.users.has(payload.username)) {
      throw new Error('Username already exists');
    }
    
    // Validate username is non-empty
    if (!payload.username || payload.username.trim() === '') {
      throw new Error('Username is required');
    }
    
    // Validate password is non-empty
    if (!payload.password || payload.password.trim() === '') {
      throw new Error('Password is required');
    }
    
    // Create new LEARNER user
    const userId = `user_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    const user = { 
      id: userId, 
      username: payload.username.trim(), 
      password: payload.password 
    };
    state.users.set(payload.username.trim(), user);
    
    // Generate token
    const token = `mock_token_${user.id}_${Date.now()}`;
    state.tokens.set(token, user.id);
    
    return {
      token,
      role: 'LEARNER',
      user: {
        id: user.id,
        username: user.username,
        role: 'LEARNER',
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
    
    // Collect all completed parts with results
    for (const [partNum, partData] of run.parts.entries()) {
      if (partData.status === 'done' && partData.result) {
        parts.push(partData.result);
        // Update latestUpdate if this part was updated more recently
        // (In real implementation, this would come from the backend)
      }
    }
    
    // Sort parts by part number
    parts.sort((a, b) => a.n - b.n);
    
    return {
      parts,
      updatedAt: latestUpdate,
    };
  },

  async getUserRuns(): Promise<UserRun[]> {
    await delay(150); // Simulate network delay
    
    const userRuns: UserRun[] = [];
    
    // Get all runs and filter those with completed parts
    for (const [runId, run] of state.runs.entries()) {
      const completedParts = Array.from(run.parts.values()).filter(
        p => p.status === 'done' && p.result
      );
      
      if (completedParts.length > 0) {
        // Calculate average overall score from all completed parts
        const overallScores = completedParts.map(p => p.result!.scores.overall);
        const avgOverall = overallScores.reduce((sum, score) => sum + score, 0) / overallScores.length;
        
        userRuns.push({
          id: runId,
          createdAt: run.createdAt,
          status: run.status,
          overallScore: Math.round(avgOverall * 10) / 10, // Round to 1 decimal
          partsCompleted: completedParts.length,
        });
      }
    }
    
    // Sort by most recent first
    userRuns.sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime());
    
    return userRuns;
  },

  async getUserStats(): Promise<UserStats> {
    await delay(200); // Simulate network delay
    
    const allResults: PartResult[] = [];
    const now = new Date();
    const thirtyDaysAgo = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000);
    const recentResults: PartResult[] = [];
    const chartData: { date: string; score: number; runId: string; runDate: Date }[] = [];
    
    // Collect all completed results
    for (const [runId, run] of state.runs.entries()) {
      const runDate = new Date(run.createdAt);
      
      for (const [partNum, partData] of run.parts.entries()) {
        if (partData.status === 'done' && partData.result) {
          allResults.push(partData.result);
          
          if (runDate >= thirtyDaysAgo) {
            recentResults.push(partData.result);
          }
        }
      }
      
      // Add to chart data if has completed parts
      const completedParts = Array.from(run.parts.values()).filter(
        p => p.status === 'done' && p.result
      );
      
      if (completedParts.length > 0 && runDate >= thirtyDaysAgo) {
        const overallScores = completedParts.map(p => p.result!.scores.overall);
        const avgOverall = overallScores.reduce((sum, score) => sum + score, 0) / overallScores.length;
        
        chartData.push({
          date: runDate.toISOString().split('T')[0],
          score: Math.round(avgOverall * 10) / 10,
          runId,
          runDate,
        });
      }
    }
    
    // Calculate aggregates
    const totalTests = new Set(
      Array.from(state.runs.entries())
        .filter(([_, run]) => Array.from(run.parts.values()).some(p => p.status === 'done'))
        .map(([runId]) => runId)
    ).size;
    
    const calculateAverage = (results: PartResult[]) => {
      if (results.length === 0) {
        return { fc: 0, lr: 0, gra: 0, prn: 0, overall: 0 };
      }
      
      const sum = results.reduce(
        (acc, r) => ({
          fc: acc.fc + r.scores.fc,
          lr: acc.lr + r.scores.lr,
          gra: acc.gra + r.scores.gra,
          prn: acc.prn + r.scores.prn,
          overall: acc.overall + r.scores.overall,
        }),
        { fc: 0, lr: 0, gra: 0, prn: 0, overall: 0 }
      );
      
      return {
        fc: Math.round((sum.fc / results.length) * 10) / 10,
        lr: Math.round((sum.lr / results.length) * 10) / 10,
        gra: Math.round((sum.gra / results.length) * 10) / 10,
        prn: Math.round((sum.prn / results.length) * 10) / 10,
        overall: Math.round((sum.overall / results.length) * 10) / 10,
      };
    };
    
    const calculateBest = (results: PartResult[]) => {
      if (results.length === 0) {
        return { fc: 0, lr: 0, gra: 0, prn: 0, overall: 0 };
      }
      
      return {
        fc: Math.max(...results.map(r => r.scores.fc)),
        lr: Math.max(...results.map(r => r.scores.lr)),
        gra: Math.max(...results.map(r => r.scores.gra)),
        prn: Math.max(...results.map(r => r.scores.prn)),
        overall: Math.max(...results.map(r => r.scores.overall)),
      };
    };
    
    const averageScores = calculateAverage(allResults);
    const bestScores = calculateBest(allResults);
    const recentAverages = calculateAverage(recentResults);
    
    // Calculate improvement (mock)
    const improvement = recentResults.length > 0 ? {
      fc: Math.round((Math.random() - 0.5) * 10) / 10,
      lr: Math.round((Math.random() - 0.5) * 10) / 10,
      gra: Math.round((Math.random() - 0.5) * 10) / 10,
      prn: Math.round((Math.random() - 0.5) * 10) / 10,
      overall: Math.round((Math.random() - 0.5) * 10) / 10,
    } : null;
    
    // Calculate streak
    const practiceDates = new Set(
      Array.from(state.runs.entries())
        .filter(([_, run]) => Array.from(run.parts.values()).some(p => p.status === 'done'))
        .map(([_, run]) => new Date(run.createdAt).toISOString().split('T')[0])
    );
    
    const sortedDates = Array.from(practiceDates).sort().reverse();
    let currentStreak = 0;
    const todayStr = now.toISOString().split('T')[0];
    let checkDate = new Date(now);
    
    while (true) {
      const dateStr = checkDate.toISOString().split('T')[0];
      if (sortedDates.includes(dateStr)) {
        currentStreak++;
        checkDate = new Date(checkDate.getTime() - 24 * 60 * 60 * 1000);
      } else if (dateStr === todayStr && currentStreak === 0) {
        // If today hasn't been practiced yet, start from yesterday
        checkDate = new Date(checkDate.getTime() - 24 * 60 * 60 * 1000);
      } else {
        break;
      }
    }
    
    // Build practice calendar
    const practiceCalendar = [];
    for (let i = 29; i >= 0; i--) {
      const date = new Date(now.getTime() - i * 24 * 60 * 60 * 1000);
      const dateStr = date.toISOString().split('T')[0];
      practiceCalendar.push({
        date: dateStr,
        practiced: practiceDates.has(dateStr),
      });
    }
    
    const practicesLast30Days = Array.from(practiceDates).filter(
      dateStr => new Date(dateStr) >= thirtyDaysAgo
    ).length;
    
    // Sort and format chart data
    const formattedChartData = chartData
      .sort((a, b) => a.runDate.getTime() - b.runDate.getTime())
      .map(({ date, score }) => ({ date, score }));
    
    return {
      totalTests,
      averageScores,
      bestScores,
      recentAverages,
      improvement,
      chartData: formattedChartData,
      streak: {
        currentStreak,
        longestStreak: Math.max(currentStreak, sortedDates.length > 0 ? 3 : 0), // Mock
        practicesLast30Days,
        practiceCalendar,
      },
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

