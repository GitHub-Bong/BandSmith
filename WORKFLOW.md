# BandSmith System Workflow and Architecture

This document provides a comprehensive overview of the BandSmith IELTS Speaking Test practice system, explaining how each component works and how data flows through the system.

## Table of Contents

1. [System Overview](#system-overview)
2. [Architecture Components](#architecture-components)
3. [Data Flow](#data-flow)
4. [Component Details](#component-details)
5. [Evaluation Pipeline](#evaluation-pipeline)
6. [Storage and Data Models](#storage-and-data-models)

---

## System Overview

BandSmith is an IELTS Speaking Test practice application that:
- Allows learners to practice speaking tests (Parts 1, 2, and 3)
- Records audio responses
- Evaluates responses using Azure Pronunciation Assessment
- Provides IELTS band scores (0-9) and detailed feedback
- Tracks progress and statistics
- Allows admins to manage topics and question banks

### Technology Stack

- **Frontend**: Next.js (React) with TypeScript
- **Backend**: Django REST Framework (Python)
- **Database**: PostgreSQL
- **Message Queue**: Redis (Celery broker)
- **Object Storage**: MinIO (S3-compatible)
- **Speech Assessment**: Azure Speech Service
- **Feedback Generation**: OpenAI GPT
- **Containerization**: Docker Compose

---

## Architecture Components

### 1. PostgreSQL Database

**Purpose**: Primary data store for all application data

**What it stores**:
- User accounts and authentication data
- Speaking test runs and attempts
- Question bank items (Part 1, 2, 3 questions)
- Topics for organizing questions
- Evaluation results and scores
- Knowledge base articles for feedback
- Transcripts and speech statistics

**Key Tables**:
- `User`: User accounts with roles (ADMIN, LEARNER)
- `Run`: A complete speaking test session
- `PartAttempt`: Individual part (1, 2, or 3) within a run
- `EvaluationResult`: Scores and evaluation data for each part
- `BankItem`: Questions for IELTS speaking parts
- `Topic`: Categories for organizing questions
- `KBArticle`: Knowledge base articles for feedback

**Connection**: Django ORM connects to PostgreSQL via connection pool

---

### 2. Redis

**Purpose**: Message queue and result backend for Celery

**What it does**:
- **Celery Broker**: Stores task messages when audio scoring is queued
- **Result Backend**: Stores task results and status
- **Task Queue**: Manages async processing of audio evaluation

**How it works**:
1. When a user submits audio, Django enqueues a Celery task to Redis
2. Celery worker picks up the task from Redis
3. Worker processes the audio and stores results back in Redis (optional)
4. Results are primarily stored in PostgreSQL

**Configuration**: 
- Broker URL: `redis://redis:6379/0`
- Result Backend: `redis://redis:6379/1`

---

### 3. MinIO (S3-Compatible Storage)

**Purpose**: Object storage for audio files

**What it stores**:
- Audio recordings (WAV format) from learners
- Files are stored with keys: `u/{userId}/r/{runId}/p/{partNumber}.wav`

**How it works**:
1. **Upload Flow**:
   - Frontend requests presigned PUT URL from Django API
   - Django generates presigned URL with MinIO credentials
   - Frontend uploads audio directly to MinIO using presigned URL
   - Django API is notified when upload completes

2. **Download Flow**:
   - Celery worker needs audio for processing
   - Django generates presigned GET URL or downloads directly
   - Worker accesses audio from MinIO

**Access**:
- **Console**: http://localhost:9001 (minioadmin/minioadmin)
- **API Endpoint**: http://localhost:9000
- **Bucket**: `bandsmith-audio` (created automatically)

**Security**: 
- Private bucket (no public access)
- Presigned URLs with expiration (15 minutes default)
- Access controlled via Django authentication

---

### 4. Django API

**Purpose**: REST API backend for the application

**What it does**:
- **Authentication**: JWT-based auth with role-based access control
- **API Endpoints**: 
  - `/auth/login`, `/auth/register`, `/auth/me`
  - `/runs` - Create and manage speaking test runs
  - `/runs/{id}/parts/{n}/upload-url` - Get presigned upload URL
  - `/runs/{id}/parts/{n}/submit` - Submit audio for evaluation
  - `/runs/{id}/result` - Get evaluation results
  - `/api/admin/*` - Admin endpoints for question bank management
  - `/admin/banks/generate-questions` - AI-powered question generation (ADMIN only)
- **Task Queueing**: Enqueues Celery tasks for async audio processing
- **Database Management**: Handles all database operations via Django ORM

**Key Modules**:
- `speaking/views/`: API endpoint handlers
- `speaking/models.py`: Database models
- `speaking/serializers.py`: Request/response serialization
- `speaking/storage.py`: S3/MinIO integration
- `speaking/tasks.py`: Celery task definitions

**Port**: 8000

---

### 5. Celery Worker

**Purpose**: Async background processing of audio evaluation

**What it does**:
1. **Receives Tasks**: Picks up `score_audio` tasks from Redis queue
2. **Downloads Audio**: Gets audio file from MinIO
3. **Calls Azure**: Sends audio to Azure Pronunciation Assessment API
4. **Processes Results**: 
   - Parses Azure response
   - Calculates IELTS band scores
   - Stores transcript and statistics
5. **Generates Feedback**: Calls GPT to generate detailed feedback
6. **Updates Database**: Saves all results to PostgreSQL

**Task Flow**:
```
PartAttempt submitted → Celery task enqueued → Worker picks up task 
→ Download audio → Call Azure → Calculate bands → Generate feedback 
→ Save to database → Mark PartAttempt as DONE
```

**Key Modules**:
- `speaking/tasks.py`: `score_audio` task
- `speaking/azure_adapter.py`: Azure API integration
- `speaking/azure_band_mapping.py`: Score-to-band conversion
- `speaking/feedback_adapter.py`: GPT feedback generation
- `speaking/question_generator.py`: AI question generation logic
- `speaking/llm_question_client.py`: OpenAI integration for question generation

---

## Data Flow

### Complete User Journey: From Recording to Results

#### Step 1: User Login
```
Frontend → POST /auth/login → Django API
→ Validates credentials → Returns JWT token
→ Frontend stores token for subsequent requests
```

#### Step 2: Create Run
```
Frontend → POST /runs → Django API
→ Creates Run record in PostgreSQL
→ Returns runId to frontend
```

#### Step 3: Get Question
```
Frontend → GET /runs/{id}/parts/{n}/question → Django API
→ Queries BankItem from PostgreSQL (APPROVED status only)
→ Returns question text to frontend
```

#### Step 4: Record Audio
```
Frontend: User records audio using browser MediaRecorder API
→ Audio stored as Blob in browser memory
```

#### Step 5: Upload Audio
```
Frontend → POST /runs/{id}/parts/{n}/upload-url → Django API
→ Django generates presigned PUT URL using MinIO credentials
→ Returns URL to frontend

Frontend → PUT audio to MinIO presigned URL
→ Audio file stored in MinIO bucket
→ Key: u/{userId}/r/{runId}/p/{n}.wav
```

#### Step 6: Submit for Evaluation
```
Frontend → POST /runs/{id}/parts/{n}/submit → Django API
→ Creates PartAttempt record in PostgreSQL (status: QUEUED)
→ Enqueues Celery task to Redis
→ Returns attemptId to frontend
```

#### Step 7: Async Processing (Celery Worker)
```
Celery Worker:
1. Picks up task from Redis queue
2. Updates PartAttempt status to SCORING
3. Downloads audio from MinIO (or gets presigned URL)
4. Calls Azure Pronunciation Assessment API
   → Sends audio URL to Azure
   → Receives JSON response with scores and transcript
5. Processes Azure response:
   → Parses transcript and statistics
   → Maps Azure scores (0-100) to IELTS bands (0-9)
   → Creates EvaluationResult record
6. Generates feedback:
   → Retrieves relevant KB articles from PostgreSQL
   → Calls GPT with scores, transcript, and KB snippets
   → Receives detailed feedback JSON
7. Updates database:
   → Saves transcript_json to PartAttempt
   → Saves eval_json (Azure summary) to EvaluationResult
   → Saves final_feedback_json to EvaluationResult
   → Updates PartAttempt status to DONE
8. Triggers run-level feedback generation (when all parts complete)
```

#### Step 8: Get Results
```
Frontend → GET /runs/{id}/result → Django API
→ Queries PostgreSQL for Run, PartAttempts, EvaluationResults
→ Aggregates data into result payload
→ Returns:
  - Overall band score
  - Per-part bands (fluency, vocab, grammar, pronunciation)
  - Per-part feedback text
  - Overall run feedback
  - Statistics (duration, words per minute, etc.)
```

---

## Component Details

### Azure Pronunciation Assessment

**What it does**:
- Analyzes speech audio for pronunciation quality
- Provides scores (0-100) for:
  - Pronunciation
  - Accuracy
  - Fluency
  - Prosody (rhythm, stress, intonation)
  - Vocabulary (often 0 for unscripted speech)
  - Grammar (often 0 for unscripted speech)
  - Topic relevance (often 0 for unscripted speech)
- Generates transcript of spoken words
- Identifies problem words (mispronunciations)

**Integration**:
- Called by Celery worker via `azure_adapter.py`
- Uses Azure Speech SDK
- Requires: `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION`
- Mode: Unscripted / language-learning mode

**Response Format**:
```json
{
  "NBest": [{
    "Display": "transcript text",
    "PronunciationAssessment": {
      "AccuracyScore": 85,
      "FluencyScore": 80,
      "ProsodyScore": 75,
      ...
    }
  }],
  "Words": [{
    "Word": "example",
    "PronunciationAssessment": {
      "AccuracyScore": 70,
      ...
    }
  }]
}
```

### IELTS Band Score Calculation

**How it works**:
1. Azure provides scores (0-100) for 7 metrics
2. BandSmith maps each score to IELTS band (0-9) using thresholds:
   - 0-39 → 4.0
   - 40-49 → 5.0
   - 50-59 → 5.5
   - 60-69 → 6.0
   - 70-79 → 7.0
   - 80-89 → 7.5
   - 90-94 → 8.5
   - 95-100 → 9.0

3. Calculates 4 IELTS criteria bands using weighted combinations:
   - **Pronunciation**: (pronunciation × 50%) + (accuracy × 30%) + (prosody × 20%)
   - **Grammar**: (grammar × 70%) + (accuracy × 30%)
   - **Fluency & Coherence**: (fluency × 70%) + (topic × 30%)
   - **Lexical Resource**: (vocabulary × 80%) + (topic × 20%)

4. Overall band: Average of 4 criteria, rounded to nearest 0.5

**Implementation**: `speaking/azure_band_mapping.py`

### GPT Feedback Generation

**What it does**:
- Generates detailed, personalized feedback text
- Explains Azure's scores (does not change them)
- Provides specific examples from transcript
- Suggests actionable improvements

**Input to GPT**:
- IELTS band scores (from Azure)
- Azure scores (0-100)
- Full transcript
- Problem words list
- Speech statistics (duration, WPM, fillers)
- Question/topic text
- Relevant KB article snippets

**Output Format**:
```json
{
  "perPart": {
    "1": {
      "feedback": {
        "fluency": "Detailed feedback text...",
        "vocab": "Detailed feedback text...",
        "grammar": "Detailed feedback text...",
        "pronunciation": "Detailed feedback text..."
      }
    }
  },
  "runFeedback": {
    "overallComment": "Overall summary..."
  }
}
```

**Implementation**: `speaking/feedback_adapter.py`

### Knowledge Base (KB) Retrieval

**What it is**:
- SQL-based article retrieval (no vector DB)
- Articles stored in PostgreSQL `KBArticle` table
- Filtered by: part, criterion, band range, tags

**How it works**:
1. System derives issue tags from Azure scores (e.g., "fluency_low", "monotone")
2. Queries KB articles matching:
   - Criterion (fluency, vocab, grammar, pronunciation) OR 'general'
   - Part (1, 2, 3) OR 'general'
   - Band range (band_min ≤ score ≤ band_max)
   - Tags (overlap with derived tags)
3. Returns top 2 articles per criterion per part
4. Articles included in GPT prompt for context

**Implementation**: `speaking/kb_retrieval.py`

### Question Generator (AI-Powered)

**What it is**:
- AI-powered question generation using OpenAI GPT
- Generates IELTS Speaking questions (Parts 1, 2, 3) automatically
- Creates BankItem records with status='DRAFT' for admin review

**How it works**:

1. **Admin Request**:
   - Admin calls `POST /admin/banks/generate-questions` endpoint
   - Provides parameters:
     - `part`: 1, 2, or 3
     - `topic`: Optional topic string (e.g., "travel", "education")
     - `count`: Number of questions to generate (1-20)
     - `creativity`: "safe" (0.3), "balanced" (0.7), or "creative" (0.9)

2. **LLM Call**:
   - System builds a prompt with part-specific instructions
   - Calls OpenAI API (default: `gpt-5.1`) with:
     - System message: "You are an IELTS question generator"
     - User prompt: Part-specific format instructions + topic + count
     - Temperature: Based on creativity setting
     - Response format: JSON mode

3. **Prompt Structure**:
   - **Part 1**: Instructions for short, personal questions (1-2 sentences)
   - **Part 2**: Instructions for cue cards with question + 3-5 bullet points
   - **Part 3**: Instructions for abstract, opinion-based questions
   - Includes topic constraint (if provided)
   - Includes safety constraints (avoid inappropriate content)

4. **JSON Response Format**:
   - **Part 1/3**: `{"items": [{"topic": "...", "question": "..."}]}`
   - **Part 2**: `{"items": [{"topic": "...", "question": "...", "bullet_points": [...]}]}`

5. **BankItem Creation**:
   - Parses JSON response
   - For each item:
     - Maps part to BankItem type (PART1, PART2, PART3)
     - Resolves topic (uses admin-provided topic or "general")
     - Builds text:
       - Part 1/3: Just the question text
       - Part 2: Question + blank line + bullet points (markdown format)
     - Creates BankItem with:
       - `status='DRAFT'` (requires admin approval)
       - `generated_by='AI'`
       - `generation_batch_id` (UUID to group items from same generation)

6. **Response**:
   - Returns batch ID and list of created items
   - Items are in DRAFT status and need admin approval

**Example Flow**:
```
Admin → POST /admin/banks/generate-questions
  {part: 2, topic: "travel", count: 5, creativity: "balanced"}
    ↓
System → OpenAI API (gpt-5.1, temperature=0.7)
    ↓
OpenAI → JSON with 5 Part 2 cue cards
    ↓
System → Creates 5 BankItems (status=DRAFT, type=PART2)
    ↓
Admin → Reviews and approves items in Django admin
```

**Key Features**:
- **Topic Assignment**: Uses admin-provided topic or "general" (never creates new topics)
- **Batch Tracking**: All items from one generation share a `generation_batch_id`
- **Draft Status**: All generated items start as DRAFT (admin must approve)
- **Duplicate Prevention**: Skips items with duplicate text (unique constraint)
- **Error Handling**: Continues processing even if some items fail

**Implementation**:
- `speaking/question_generator.py`: Core logic and BankItem creation
- `speaking/llm_question_client.py`: OpenAI API integration
- `speaking/views/admin_views.py`: API endpoint handler

**Configuration**:
- `OPENAI_API_KEY`: Required for OpenAI API access
- `QUESTION_GENERATOR_MODEL`: Model to use (default: `gpt-5.1`)

---

## Evaluation Pipeline

### Per-Part Evaluation Flow

```
1. Audio Upload
   ├─ Frontend gets presigned PUT URL
   ├─ Uploads audio to MinIO
   └─ Submits PartAttempt

2. Task Queueing
   ├─ Django creates PartAttempt (status: QUEUED)
   ├─ Enqueues Celery task to Redis
   └─ Returns attemptId

3. Worker Processing
   ├─ Worker picks up task
   ├─ Updates status to SCORING
   ├─ Downloads audio from MinIO
   │
   ├─ Azure Assessment
   │  ├─ Calls Azure Pronunciation Assessment
   │  ├─ Receives scores and transcript
   │  └─ Parses response
   │
   ├─ Band Calculation
   │  ├─ Maps Azure scores to IELTS bands
   │  ├─ Calculates 4 criteria bands
   │  └─ Calculates overall band
   │
   ├─ KB Retrieval
   │  ├─ Derives issue tags
   │  ├─ Queries relevant KB articles
   │  └─ Prepares KB snippets
   │
   ├─ Feedback Generation
   │  ├─ Builds GPT prompt
   │  ├─ Calls GPT API
   │  └─ Parses feedback JSON
   │
   └─ Database Update
      ├─ Saves transcript_json to PartAttempt
      ├─ Saves eval_json to EvaluationResult
      ├─ Saves final_feedback_json to EvaluationResult
      └─ Updates status to DONE

4. Run-Level Feedback (when all parts complete)
   ├─ Triggers run-level feedback generation
   ├─ Aggregates all part results
   ├─ Calls GPT for overall feedback
   └─ Saves to Run.final_feedback_json
```

### Data Storage Locations

**PartAttempt.transcript_json**:
```json
{
  "segments": [...],
  "full_transcript_raw": "transcript text",
  "stats": {
    "duration_seconds": 45.2,
    "word_count_total": 120,
    "words_per_minute": 159.3,
    "filler_count": 5,
    ...
  }
}
```

**EvaluationResult.eval_json** (Azure Summary):
```json
{
  "transcript": "transcript text",
  "overall_scores": {
    "pronunciation": 85,
    "accuracy": 80,
    "fluency": 75,
    ...
  },
  "ielts_bands": {
    "fluency_coherence": 7.0,
    "lexical_resource": 7.5,
    "grammatical_range_accuracy": 7.0,
    "pronunciation": 7.5,
    "overall": 7.25
  },
  "problem_words": [...],
  "meta": {
    "question": "question text",
    "duration_seconds": 45.2
  }
}
```

**EvaluationResult.final_feedback_json**:
```json
{
  "perPart": {
    "1": {
      "feedback": {
        "fluency": "...",
        "vocab": "...",
        "grammar": "...",
        "pronunciation": "..."
      }
    }
  },
  "runFeedback": {
    "overallComment": "..."
  }
}
```

---

## Storage and Data Models

### Key Relationships

```
User
 ├─ Runs (one-to-many)
 │   ├─ PartAttempts (one-to-many)
 │   │   └─ EvaluationResult (one-to-one)
 │   └─ final_feedback_json (run-level)
 │
 └─ (role: ADMIN or LEARNER)

Topic
 └─ BankItems (one-to-many)
     └─ PartAttempts (one-to-many, optional)

KBArticle
 └─ (referenced by feedback generation, not directly linked)
```

### Data Lifecycle

1. **Run Creation**: User creates a Run → stored in PostgreSQL
2. **PartAttempt Creation**: User submits audio → PartAttempt created (status: QUEUED)
3. **Processing**: Worker updates PartAttempt (status: SCORING) → processes audio
4. **Result Storage**: EvaluationResult created with scores and feedback
5. **Completion**: PartAttempt updated (status: DONE)
6. **Run Completion**: When all parts done → Run status: COMPLETED

---

## Summary

BandSmith uses a microservices-like architecture with:
- **PostgreSQL**: Central data store
- **Redis**: Task queue for async processing
- **MinIO**: Object storage for audio files
- **Django**: REST API and business logic
- **Celery**: Async task processing
- **Azure**: Speech assessment and scoring
- **GPT**: Feedback generation

The system processes audio asynchronously to avoid blocking the API, ensuring fast response times while performing computationally intensive speech analysis and feedback generation in the background.

