// Type definitions for API contracts

export interface PartResult {
  n: number; // Part number (1, 2, or 3)
  questionIndex?: number; // Index of the question within the part (0-based). Present for Part 1 and 3 with multiple questions.
  bands: {
    fluency: number | null;
    vocab: number | null;
    grammar: number | null;
    pronunciation: number | null;
    overall: number | null;
  };
  scores: {
    pronunciation: number | null;
    accuracy: number | null;
    fluency: number | null;
    prosody: number | null;
    vocabulary: number | null;
    grammar: number | null;
    topic: number | null;
  };
  issues: string[];
  stats: {
    durationSeconds: number;
    wordCountTotal: number;
    wordCountProper: number;
    wordsPerMinute: number;
    fillerCount: number;
    longestPauseSeconds: number;
  };
  feedback: {
    fluency?: string | { mistakes?: string[]; suggestions?: string[] };
    vocab?: string | { mistakes?: string[]; suggestions?: string[] };
    grammar?: string | { mistakes?: string[]; suggestions?: string[] };
    pronunciation?: string | { mistakes?: string[]; suggestions?: string[] };
    mistakes?: string[];
    suggestions?: string[];
  };
}

export interface GetResultResponse {
  overallBand: number | null;
  parts: PartResult[];
  runFeedback: {
    overallComment: string | null;
  };
  updatedAt: string;
}

export interface UserRun {
  id: string;
  status: string;
  createdAt: string;
  overallScore: number | null;
  partsCompleted: number;
}

export interface UserStats {
  totalTests: number;
  averageScores: {
    overall: number;
    fc: number;
    lr: number;
    gra: number;
    prn: number;
  };
  bestScores: {
    overall: number;
    fc: number;
    lr: number;
    gra: number;
    prn: number;
  };
  recentAverages: {
    fc: number;
    lr: number;
    gra: number;
    prn: number;
  };
  streak: {
    currentStreak: number;
    practiceCalendar: Array<{ date: string; practiced: boolean }>;
    practicesLast30Days: number;
  };
  chartData: Array<{ date: string; score: number }>;
  improvement: {
    overall: number;
  };
}

