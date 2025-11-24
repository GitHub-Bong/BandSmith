// TypeScript types for all API payloads and responses
// Based on API.md v1.0

// Auth API
export interface LoginCredentials {
  username: string;
  password: string;
}

export interface RegisterRequest {
  username: string;
  password: string;
  confirmPassword: string;
}

export type UserRole = 'ADMIN' | 'LEARNER';

export interface LoginResponse {
  token: string;
  role: UserRole;
  user: {
    id: string;
    username: string;
  };
}

export interface RegisterResponse {
  token: string;
  role: 'LEARNER';
  user: {
    id: string;
    username: string;
    role: 'LEARNER';
  };
}

// Runs API
export interface CreateRunRequest {
  // Empty for now, may include metadata later
}

export interface CreateRunResponse {
  id: string;
  status: 'queued' | 'in_progress' | 'done';
  createdAt: string;
}

export interface GetUploadUrlRequest {
  runId: string;
  part: number; // 1, 2, or 3
}

export interface GetUploadUrlResponse {
  url: string;
  headers: {
    'Content-Type': string;
  };
  key: string;
}

export interface SubmitPartRequest {
  runId: string;
  part: number;
  key: string; // S3 key from upload-url response
}

export interface SubmitPartResponse {
  status: 'queued';
  attemptId: string;
}

export interface GetResultRequest {
  runId: string;
}

export interface PartResult {
  n: number; // Part number (1, 2, or 3)
  scores: {
    fc: number; // Fluency/Coherence
    lr: number; // Lexical Resource
    gra: number; // Grammar Range & Accuracy
    prn: number; // Pronunciation
    overall: number;
  };
  tips: string[];
}

export interface GetResultResponse {
  parts: PartResult[];
  updatedAt: string;
}

// User Profile API
export interface UserRun {
  id: string;
  createdAt: string;
  status: string;
  overallScore: number;
  partsCompleted: number;
}

export interface Scores {
  fc: number;
  lr: number;
  gra: number;
  prn: number;
  overall: number;
}

export interface ChartDataPoint {
  date: string;
  score: number;
}

export interface PracticeCalendarDay {
  date: string;
  practiced: boolean;
}

export interface StreakData {
  currentStreak: number;
  longestStreak: number;
  practicesLast30Days: number;
  practiceCalendar: PracticeCalendarDay[];
}

export interface UserStats {
  totalTests: number;
  averageScores: Scores;
  bestScores: Scores;
  recentAverages: Scores;
  improvement: Scores | null;
  chartData: ChartDataPoint[];
  streak: StreakData;
}

// Eval API (internal, but exposed for type safety)
export interface EvalRequest {
  attemptId: string;
  audioUrl: string;
}

export interface EvalResponse {
  attemptId: string;
  scores: {
    fc: number;
    lr: number;
    gra: number;
    prn: number;
    overall: number;
  };
  tips: string[];
}

// API Interfaces
export interface AuthAPI {
  login(creds: LoginCredentials): Promise<LoginResponse>;
  register(payload: RegisterRequest): Promise<RegisterResponse>;
}

export interface RunsAPI {
  createRun(): Promise<CreateRunResponse>;
  getUploadUrl(runId: string, part: number): Promise<GetUploadUrlResponse>;
  submitPart(runId: string, part: number, key: string): Promise<SubmitPartResponse>;
  getResult(runId: string): Promise<GetResultResponse>;
  getUserRuns(): Promise<UserRun[]>;
  getUserStats(): Promise<UserStats>;
}

export interface EvalAPI {
  // Internal API, may not be directly exposed to frontend
  // Included for completeness
}

// Admin API - Topics
export interface Topic {
  id: string;
  name: string;
  description?: string;
  createdAt: string;
  updatedAt: string;
}

export interface CreateTopicRequest {
  name: string;
  description?: string;
}

export interface UpdateTopicRequest {
  name: string;
  description?: string;
}

// Admin API - Bank Items
export type BankItemStatus = 'DRAFT' | 'APPROVED' | 'ARCHIVED';

export interface BankItem {
  id: string;
  text: string;
  topic: Topic;
  status: BankItemStatus;
  part: number; // 1, 2, or 3
  createdAt: string;
  updatedAt: string;
}

export interface CreateBankItemRequest {
  text: string;
  topicId: string;
  part: number;
  status?: BankItemStatus; // Defaults to DRAFT
}

export interface UpdateBankItemRequest {
  text?: string;
  topicId?: string;
  status?: BankItemStatus;
}

export interface PublishBankItemRequest {
  id: string;
}

// Admin API Interfaces
export interface TopicsAPI {
  list(): Promise<Topic[]>;
  create(request: CreateTopicRequest): Promise<Topic>;
  update(id: string, request: UpdateTopicRequest): Promise<Topic>;
  delete(id: string): Promise<void>;
}

export interface BankItemsAPI {
  list(part?: number, status?: BankItemStatus): Promise<BankItem[]>;
  get(id: string): Promise<BankItem>;
  create(request: CreateBankItemRequest): Promise<BankItem>;
  update(id: string, request: UpdateBankItemRequest): Promise<BankItem>;
  delete(id: string): Promise<void>;
  publish(id: string): Promise<BankItem>;
}

export interface AdminAPI {
  topics: TopicsAPI;
  bankItems: BankItemsAPI;
}

// Combined API interface
export interface API {
  auth: AuthAPI;
  runs: RunsAPI;
  eval: EvalAPI;
  admin: AdminAPI;
}

