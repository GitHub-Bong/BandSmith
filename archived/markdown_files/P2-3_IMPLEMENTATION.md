# P2-3 / A3 Implementation: GPT Scoring with eval_json

## Overview

This implementation adds GPT-based evaluation scoring for PartAttempts using `transcript_json` from P2-2. The scoring results are stored in `EvaluationResult.eval_json` with structured band scores and issue tags.

## Architecture

### Components

1. **evaluation_schema.py**: Tag vocabularies and validation
   - Defines tag vocabularies for each IELTS criterion
   - Validates eval_json structure and tag values
   - Ensures band scores are in 0.0-9.0 range

2. **evaluation_adapter.py**: GPT scoring interface
   - `score_part_attempt()`: Main scoring function
   - `build_evaluation_prompt()`: Constructs detailed IELTS prompts
   - Uses `EvaluationLLMClient` protocol for testability

3. **llm_clients.py**: LLM client implementations
   - `OpenAIEvaluationClient`: Real OpenAI API client
   - `MockEvaluationClient`: Mock client for testing
   - Configurable via environment variables

4. **tasks.py**: Celery pipeline integration
   - Fetches BankItem for question text
   - Calls evaluation adapter after transcript_json is populated
   - Saves eval_json to EvaluationResult

## Data Model

### EvaluationResult.eval_json Structure

```json
{
  "overall_band": 7.0,
  "fluency": {
    "band": 7.0,
    "issues": ["frequent_fillers", "uneven_rhythm"]
  },
  "vocab": {
    "band": 7.5,
    "issues": []
  },
  "grammar": {
    "band": 7.0,
    "issues": ["tense_consistency"]
  },
  "pronunciation": {
    "band": 6.5,
    "issues": ["word_stress"]
  }
}
```

### Tag Vocabularies

- **Fluency**: `short_answers`, `long_pauses`, `frequent_fillers`, `repetition`, `self_correction`, `slow_rate`, `uneven_rhythm`
- **Grammar**: `tense_consistency`, `subject_verb_agreement`, `article_usage`, `preposition_errors`, `sentence_fragments`, `run_on_sentences`
- **Vocabulary**: `limited_range`, `repetition_of_simple_words`, `incorrect_word_choice`, `weak_paraphrasing`, `limited_linking_phrases`, `topic_specific_vocab_missing`
- **Pronunciation**: `word_stress`, `sentence_stress`, `intonation`, `consonant_sounds`, `vowel_sounds`, `connected_speech`

## Configuration

### Environment Variables

```bash
# OpenAI API (for real LLM calls)
OPENAI_API_KEY=sk-...
LLM_MODEL_NAME=gpt-5.1  # Optional, defaults to gpt-5.1
OPENAI_API_BASE_URL=https://api.openai.com/v1  # Optional
```

### Without API Key

If `OPENAI_API_KEY` is not set, the system will fail when trying to score. For development/testing, use `MockEvaluationClient` in tests.

## Testing

### Run All Tests

```bash
cd infra
docker compose exec api python manage.py test
```

### Run Specific Test Modules

```bash
# Evaluation adapter tests
docker compose exec api python manage.py test speaking.tests.test_evaluation_adapter

# Scoring pipeline tests
docker compose exec api python manage.py test speaking.tests.test_scoring_pipeline

# SRT parsing tests (P2-2)
docker compose exec api python manage.py test speaking.tests_transcript
```

### Test Coverage

- ✅ Prompt construction
- ✅ LLM client integration (mocked)
- ✅ eval_json validation
- ✅ Invalid tag detection
- ✅ Band score range validation
- ✅ Full Celery pipeline integration
- ✅ Error handling (LLM failures, validation errors)
- ✅ Backward compatibility with legacy fields

## Usage Flow

1. **User submits audio** → PartAttempt created with status='QUEUED'
2. **Celery task starts** → `score_audio(part_attempt_id)`
3. **STT transcription** → `transcript_json` populated (P2-2)
4. **Question lookup** → BankItem fetched for question text
5. **GPT evaluation** → `score_part_attempt()` called with:
   - `question_text`: From BankItem
   - `transcript_json`: From PartAttempt
   - `client`: OpenAIEvaluationClient instance
6. **Validation** → `validate_eval_json()` ensures structure and tags
7. **Save results** → EvaluationResult created/updated with `eval_json`

## Error Handling

- **LLM API failures**: Retried with exponential backoff (max 5 retries)
- **Validation errors**: PartAttempt marked as FAILED, error logged
- **Missing BankItem**: PartAttempt marked as FAILED
- **Invalid transcript_json**: Falls back to empty structure, continues

## Backward Compatibility

Legacy fields (`fc`, `lr`, `gra`, `prn`, `overall`, `tips`) are still populated from `eval_json` for backward compatibility. The new `eval_json` field is the canonical source of truth.

## Files Created/Modified

### New Files
- `api/speaking/evaluation_schema.py`
- `api/speaking/evaluation_adapter.py`
- `api/speaking/llm_clients.py`
- `api/speaking/tests/test_evaluation_adapter.py`
- `api/speaking/tests/test_scoring_pipeline.py`
- `api/speaking/tests/__init__.py`
- `api/TESTING.md`

### Modified Files
- `api/speaking/models.py` (added `eval_json` field)
- `api/speaking/tasks.py` (integrated GPT scoring)
- `api/requirements.txt` (added `requests`)

### Migrations
- `api/speaking/migrations/0004_evaluationresult_eval_json.py`

## Next Steps (P2-5)

- Knowledge base retrieval using issue tags
- GPT-generated feedback using KB + scores + tags
- Tips generation from issues

## Troubleshooting

### "OPENAI_API_KEY not set" warning

This is expected if you haven't configured OpenAI. The system will fail when trying to score. For testing, use mocks.

### "No BankItem found" error

Ensure you have at least one BankItem with `status='APPROVED'` for each part type (PART1, PART2, PART3).

### Validation errors in logs

Check that the LLM is returning valid JSON with correct tag names. The validation is strict and will reject invalid tags.

