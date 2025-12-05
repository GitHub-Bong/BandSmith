# Backend Testing Guide

This document explains how to run tests for the BandSmith speaking backend and tracks testing availability across different implementation steps.

## Quick Start

Run all tests:
```bash
cd infra
docker compose exec api python manage.py test
```

## Testing by Implementation Step

### Step P2-2: SRT Parsing & Transcript Statistics
**Status:** ✅ **Available** - Fully implemented and tested

**What was implemented:**
- SRT parsing from STT provider output
- Transcript JSON structure with segments and full transcript
- Speech statistics calculation (duration, WPM, fillers, pauses)
- Integration into Celery scoring pipeline

**Tests available:**
- Unit tests: `speaking.tests.test_transcript` (8 tests)
- Management command: `python manage.py test_transcript`
- Integration: Verified in `test_scoring_pipeline` and `test_views`

**How to test:**
```bash
# Unit tests
docker compose exec api python manage.py test speaking.tests.test_transcript

# Management command (comprehensive test)
docker compose exec api python manage.py test_transcript

# Quick shell test
docker compose exec api python manage.py shell
# Then: from speaking.transcript import parse_srt_to_transcript_json
```

**What it tests:**
- SRT timecode parsing (comma and period separators)
- Segment extraction (index, start, end, text)
- Full transcript concatenation
- Speech statistics:
  - Duration calculation
  - Word count (total and proper, excluding fillers)
  - Words per minute (WPM)
  - Filler word detection and breakdown
  - Pause detection (longest pause, pauses over threshold)
- Edge cases: empty SRT, multiline segments, case-insensitive fillers

**Verification in production:**
- Check `PartAttempt.transcript_json` field after audio submission
- Verify segments, full_transcript_raw, and stats are populated
- See `TRANSCRIPT_TESTING.md` for detailed verification steps

---

### Step P2-3: GPT Scoring (Bands + Tags JSON)
**Status:** ✅ **Available** - Fully implemented and tested

**What was implemented:**
- Evaluation schema with tag vocabularies
- Evaluation adapter for LLM integration
- OpenAI client implementation
- eval_json storage in EvaluationResult
- Backward compatibility with legacy fields

**Tests available:**
- Unit tests: `speaking.tests.test_evaluation_adapter` (7 tests)
- Integration tests: `speaking.tests.test_scoring_pipeline` (4 tests)
- End-to-end: Verified in `test_views.RunsTests.test_score_audio_task_creates_evaluation_result`

**How to test:**
```bash
# Evaluation adapter tests
docker compose exec api python manage.py test speaking.tests.test_evaluation_adapter

# Full pipeline tests
docker compose exec api python manage.py test speaking.tests.test_scoring_pipeline
```

**What it tests:**
- Prompt construction with question text, transcript, and stats
- LLM client integration (mocked)
- eval_json validation:
  - Band score ranges (0.0-9.0)
  - Tag vocabulary validation (24 tags across 4 criteria)
  - Required fields validation
- Invalid response handling
- Error handling (LLM failures, validation errors)
- Backward compatibility (legacy fields still populated)

**Verification in production:**
- Check `EvaluationResult.eval_json` field after scoring
- Verify structure: `overall_band`, `fluency`, `vocab`, `grammar`, `pronunciation`
- Each criterion should have `band` (float) and `issues` (list of tags)

---

### Step P1: Authentication & Authorization
**Status:** ✅ **Available** - Fully implemented and tested

**Tests available:**
- `speaking.tests.test_views.AuthTests` (4 tests)
- `speaking.tests.test_views.RegistrationTests` (6 tests)
- `speaking.tests.test_views.RBACTests` (3 tests)

**What it tests:**
- Login endpoint (token, role, user info)
- Registration endpoint (learner creation, validation)
- Role-based access control (ADMIN vs LEARNER)
- Token authentication

---

### Step P1: Runs & Audio Upload
**Status:** ✅ **Available** - Fully implemented and tested

**Tests available:**
- `speaking.tests.test_views.RunsTests` (18 tests)

**What it tests:**
- Run creation
- Presigned URL generation for S3/MinIO upload
- Part submission and PartAttempt creation
- Result retrieval
- User runs listing
- User statistics
- Ownership enforcement

---

### Step P2-4: Knowledge Base (KBArticle) Retrieval
**Status:** ✅ **Available** - Fully implemented and tested

**What was implemented:**
- KBArticle model with part, criterion, band range, tags, and content fields
- PostgreSQL ArrayField for tags storage
- Django admin interface for managing KB articles
- SQL-based retrieval helper (no vectors, no embeddings)
- Tag-based article matching using ArrayField overlap

**Tests available:**
- Unit tests: `speaking.tests.test_kb_retrieval` (8 tests)

**How to test:**
```bash
# KB retrieval tests
docker compose exec api python manage.py test speaking.tests.test_kb_retrieval
```

**What it tests:**
- Matching by part, criterion, and tags
- Band range filtering (with NULL handling)
- Tag overlap matching (ArrayField)
- Behavior when issues list is empty
- Ordering by specificity (specific before general)
- Limit enforcement
- Partial tag matching
- No matches scenario

**Verification in production:**
- Create KB articles via Django admin
- Test retrieval with different part/criterion/band/tags combinations
- Verify articles are returned in correct order (specific first, then general)

**Note:** No public HTTP endpoints were added for KB in v2.0. KB is managed via Django admin and retrieved internally by the feedback generator.

---

### Step P2-5: GPT Final Feedback Generation
**Status:** ✅ **Available** - Fully implemented and tested

**What was implemented:**
- Run-level final feedback JSON storage (`Run.final_feedback_json`)
- Feedback schema validation
- Feedback adapter for GPT-based feedback generation
- Context building from evaluation results, transcript stats, and KB articles
- Celery task for async feedback generation
- Integration into scoring pipeline

**Tests available:**
- Unit tests: `speaking.tests.test_feedback_adapter` (9 tests)
- Task tests: `speaking.tests.test_run_feedback_task` (4 tests)

**How to test:**
```bash
# All feedback tests
docker compose exec api python manage.py test speaking.tests.test_feedback_adapter speaking.tests.test_run_feedback_task

# Individual test modules
docker compose exec api python manage.py test speaking.tests.test_feedback_adapter
docker compose exec api python manage.py test speaking.tests.test_run_feedback_task
```

**What it tests:**
- Context building from Run with PartAttempts and EvaluationResults
- Context building with multiple parts and KB articles
- Feedback generation with valid/invalid responses
- Schema validation (runFeedback, perPart structure)
- Celery task: creates final_feedback_json, skips if exists, handles errors
- Integration with scoring pipeline (auto-enqueue after scoring)

**Verification in production:**
- Check `Run.final_feedback_json` field after all parts are scored
- Verify structure: `perPart` with part numbers, `runFeedback.overallComment`
- Each part should have feedback for all 4 criteria (fluency, vocab, grammar, pronunciation)

---

## Test Modules

### 1. SRT Parsing & Stats (P2-2)
**Module:** `speaking.tests.test_transcript`

Tests SRT parsing functionality and speech statistics calculation.

```bash
docker compose exec api python manage.py test speaking.tests.test_transcript
```

**Test classes:**
- `SRTParsingTests` - 8 test methods covering:
  - Timecode parsing
  - Simple SRT parsing
  - Filler word detection
  - Pause detection
  - Statistics calculation
  - Empty/invalid SRT handling
  - Multiline segments
  - Case-insensitive filler detection

### 2. Evaluation Adapter (P2-3)
**Module:** `speaking.tests.test_evaluation_adapter`

Tests GPT scoring adapter functionality.

```bash
docker compose exec api python manage.py test speaking.tests.test_evaluation_adapter
```

**Test classes:**
- `EvaluationAdapterTests` - 7 test methods covering:
  - Prompt construction with all components
  - Successful scoring with valid data
  - Invalid tag detection and validation
  - Invalid band score range detection
  - Missing criterion detection
  - Direct eval_json validation tests

### 3. Scoring Pipeline (P2-3)
**Module:** `speaking.tests.test_scoring_pipeline`

Tests the full Celery task pipeline integration.

```bash
docker compose exec api python manage.py test speaking.tests.test_scoring_pipeline
```

**Test classes:**
- `ScoringPipelineTests` - 4 test methods covering:
  - Full pipeline: transcript → eval_json → EvaluationResult
  - eval_json creation and storage
  - Error handling (invalid eval_json, LLM failures)
  - Result updates and status changes

### 4. Knowledge Base Retrieval (P2-4)
**Module:** `speaking.tests.test_kb_retrieval`

Tests SQL-based KB article retrieval functionality.

```bash
docker compose exec api python manage.py test speaking.tests.test_kb_retrieval
```

**Test classes:**
- `KBRetrievalTests` - 8 test methods covering:
  - Part/criterion/tag matching
  - Band range filtering
  - Empty issues list handling
  - NULL band range handling
  - Ordering by specificity
  - Limit enforcement
  - Partial tag matching
  - No matches scenario

### 5. API Endpoints & Views
**Module:** `speaking.tests.test_views`

General backend tests (auth, runs, RBAC, etc.)

```bash
docker compose exec api python manage.py test speaking.tests.test_views
```

**Test classes:**
- `AuthTests` - Authentication endpoints (4 tests)
- `RegistrationTests` - User registration (6 tests)
- `RBACTests` - Role-based access control (3 tests)
- `RunsTests` - Runs, uploads, submissions (18 tests)

## Running Specific Tests

Run a specific test class:
```bash
docker compose exec api python manage.py test speaking.tests.test_evaluation_adapter.EvaluationAdapterTests
```

Run a specific test method:
```bash
docker compose exec api python manage.py test speaking.tests.test_evaluation_adapter.EvaluationAdapterTests.test_score_part_attempt_happy_path
```

## Test Structure

```
api/speaking/tests/
├── __init__.py                    # Test module documentation
├── test_transcript.py              # SRT parsing & stats tests (P2-2) - 8 tests
├── test_evaluation_adapter.py      # GPT scoring adapter tests (P2-3) - 7 tests
├── test_scoring_pipeline.py        # Celery pipeline tests (P2-3) - 4 tests
├── test_kb_retrieval.py            # KB retrieval tests (P2-4) - 8 tests
├── test_feedback_adapter.py        # Feedback adapter tests (P2-5) - 9 tests
├── test_run_feedback_task.py       # Run feedback task tests (P2-5) - 4 tests
└── test_views.py                   # API endpoint tests (P1) - 31 tests
```

**Total: 58 tests** covering all implemented features.

## Mocking

Tests use mocks to avoid real API calls:

- **MockEvaluationClient**: Returns predefined responses for LLM calls
- **@patch decorators**: Mock external dependencies (S3, STT, etc.)

Example:
```python
from unittest.mock import patch
from speaking.llm_clients import MockEvaluationClient

@patch('speaking.tasks.OpenAIEvaluationClient')
def test_something(mock_client_class):
    mock_client = MagicMock()
    mock_client.score.return_value = {...}
    mock_client_class.return_value = mock_client
    # Test code here
```

## Continuous Integration

For CI/CD pipelines, run tests with:
```bash
docker compose exec api python manage.py test --verbosity=2
```

## Troubleshooting

### Tests fail with database errors
- Ensure test database is properly set up
- Check migrations are applied: `python manage.py migrate`

### Import errors
- Ensure all dependencies are installed
- Check Python path includes the project root

### Mock not working
- Verify patch path matches the actual import path
- Check that mocks are applied before the code runs

## Additional Testing Resources

### P2-2 Transcript Testing
For detailed transcript pipeline testing, see:
- `api/TRANSCRIPT_TESTING.md` - Comprehensive guide for testing transcript_json
- `python manage.py test_transcript` - Management command for quick testing
- Manual verification in Django shell (see TRANSCRIPT_TESTING.md)

### P2-3 Evaluation Testing
For detailed evaluation testing, see:
- `api/P2-3_IMPLEMENTATION.md` - Implementation details and testing notes
- Evaluation schema validation is tested in `test_evaluation_adapter`
- Full pipeline integration is tested in `test_scoring_pipeline`

## Coverage

To check test coverage (if coverage.py is installed):
```bash
docker compose exec api coverage run --source='.' manage.py test
docker compose exec api coverage report
```

## Testing Status Summary

| Step | Feature | Tests Available | Status | Notes |
|------|---------|----------------|--------|-------|
| P1 | Authentication | ✅ 4 tests | Available | AuthTests, RegistrationTests |
| P1 | RBAC | ✅ 3 tests | Available | RBACTests |
| P1 | Runs & Uploads | ✅ 18 tests | Available | RunsTests |
| P2-2 | SRT Parsing | ✅ 8 tests | Available | test_transcript.py |
| P2-2 | Transcript Stats | ✅ Included in P2-2 | Available | Part of SRT parsing tests |
| P2-3 | Evaluation Adapter | ✅ 7 tests | Available | test_evaluation_adapter.py |
| P2-3 | Scoring Pipeline | ✅ 4 tests | Available | test_scoring_pipeline.py |
| P2-3 | eval_json Storage | ✅ Included in P2-3 | Available | Verified in pipeline tests |
| P2-4 | KB Retrieval | ✅ 8 tests | Available | test_kb_retrieval.py |
| P2-4 | KBArticle Model | ✅ Included in P2-4 | Available | Verified in retrieval tests |
| P2-5 | Feedback Adapter | ✅ 9 tests | Available | test_feedback_adapter.py |
| P2-5 | Run Feedback Task | ✅ 4 tests | Available | test_run_feedback_task.py |
| P2-5 | final_feedback_json | ✅ Included in P2-5 | Available | Verified in task tests |

**All tests are currently available and passing.** No tests have been eliminated in any step.

