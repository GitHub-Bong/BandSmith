# API Keys Setup Guide

## Current Implementation Status

### Rev.ai (Speech-to-Text) - **STUB MODE**
**Status:** Currently implemented as a **stub** that returns sample SRT data

**How it works:**
- The code checks for `REV_API_KEY` environment variable
- **If `REV_API_KEY` is NOT set:** Returns hardcoded sample SRT (for development)
- **If `REV_API_KEY` IS set:** Still returns sample (real implementation TODO)

**Current behavior:**
- ✅ Works without API key (uses sample data)
- ✅ All transcript parsing and statistics work correctly
- ⚠️ Real Rev.ai integration is not yet implemented (marked as TODO)

**File:** `api/speaking/stt_providers/rev_adapter.py`

---

### OpenAI (GPT Scoring) - **REAL IMPLEMENTATION**
**Status:** Fully implemented, requires API key for real usage

**How it works:**
- The code checks for `OPENAI_API_KEY` environment variable
- **If `REV_API_KEY` is NOT set:** Raises error when trying to score
- **If `OPENAI_API_KEY` IS set:** Makes real API calls to OpenAI

**Current behavior:**
- ✅ Code is fully implemented
- ⚠️ Requires `OPENAI_API_KEY` to work in production
- ✅ Tests use mocks (no API key needed for tests)

**File:** `api/speaking/llm_clients.py`

---

## Why Development Works Without Your API Keys

### 1. **Rev.ai - Stub Implementation**
- The code is designed to work without a key for development
- Returns sample SRT data that allows testing the entire pipeline
- All transcript parsing, statistics, and downstream features work correctly
- This is intentional for development/testing

### 2. **OpenAI - Mocked in Tests**
- All unit tests use `MockEvaluationClient` instead of real API calls
- Tests don't require API keys
- Real API calls only happen when:
  - Running in production/development with `OPENAI_API_KEY` set
  - Not using test mocks

### 3. **Development vs Production**
- **Development:** Can use stubs/mocks (no keys needed)
- **Production:** Will need real API keys for actual scoring

---

## Do You Need to Provide API Keys?

### For Current Development: **NO** ✅
- Rev.ai: Stub works fine (returns sample data)
- OpenAI: Tests use mocks, no key needed
- All features can be developed and tested without keys

### For Real Usage: **YES** ⚠️
- **Rev.ai:** When you want real transcriptions (not sample data)
- **OpenAI:** When you want real GPT scoring (not mocked responses)

---

## When You're Ready to Use Real APIs

### Option 1: Continue with Stubs/Mocks (Recommended for Now)
- ✅ No API keys needed
- ✅ All development and testing works
- ✅ Can implement all features
- ⚠️ Transcripts will be sample data
- ⚠️ Scores will be mocked (in tests) or fail (in real usage)

### Option 2: Set Up Real API Keys (For Production Testing)

#### Rev.ai Setup:
1. **Get API key:**
   - Sign up at https://www.rev.ai/
   - Get your API key from dashboard

2. **Add to environment:**
   ```bash
   # In infra/.env or docker-compose.yml
   REV_API_KEY=your_rev_api_key_here
   REV_API_BASE_URL=https://api.rev.ai  # Optional, defaults to this
   ```

3. **Note:** Real Rev.ai integration still needs to be implemented
   - Currently marked as TODO in `rev_adapter.py`
   - Will need to implement:
     - Audio upload to Rev.ai
     - Job polling
     - SRT download

#### OpenAI Setup:
1. **Get API key:**
   - Sign up at https://platform.openai.com/
   - Create API key in dashboard

2. **Add to environment:**
   ```bash
   # In infra/.env or docker-compose.yml
   OPENAI_API_KEY=sk-your_openai_api_key_here
   LLM_MODEL_NAME=gpt-5.1  # Optional, defaults to this
   OPENAI_API_BASE_URL=https://api.openai.com/v1  # Optional, defaults to this
   ```

3. **Restart services:**
   ```bash
   cd infra
   docker compose restart api worker
   ```

4. **Test:**
   - Record audio and submit
   - Check Celery worker logs for OpenAI API calls
   - Verify real scores are generated

---

## Current Recommendation

### For Development: **Keep Using Stubs/Mocks**
- ✅ No cost (no API calls)
- ✅ Fast development
- ✅ All features work
- ✅ Tests pass

### For Production Testing: **Set Up OpenAI Key**
- ⚠️ Rev.ai can stay as stub (or implement real integration)
- ✅ OpenAI key needed for real scoring
- ✅ Will generate real band scores and tags

---

## Environment Variables Reference

### Rev.ai (Optional - Currently Stub)
```bash
REV_API_KEY=your_key_here          # Optional, stub works without it
REV_API_BASE_URL=https://api.rev.ai  # Optional, defaults to this
REV_SRT_FIXTURE_PATH=/path/to/file.srt  # For testing with custom SRT
```

### OpenAI (Required for Real Scoring)
```bash
OPENAI_API_KEY=sk-your_key_here     # Required for real scoring
LLM_MODEL_NAME=gpt-5.1          # Optional, defaults to gpt-5.1
OPENAI_API_BASE_URL=https://api.openai.com/v1  # Optional, defaults to this
```

---

## How to Add API Keys

### Method 1: Environment File (Recommended)
1. Create or edit `infra/.env`:
   ```bash
   # OpenAI (for real scoring)
   OPENAI_API_KEY=sk-your_key_here
   LLM_MODEL_NAME=gpt-5.1
   
   # Rev.ai (optional, currently stub)
   # REV_API_KEY=your_key_here
   ```

2. Update `docker-compose.yml` to load `.env`:
   ```yaml
   services:
     api:
       env_file:
         - .env
     worker:
       env_file:
         - .env
   ```

### Method 2: Docker Compose Directly
Edit `infra/docker-compose.yml`:
```yaml
services:
  api:
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - LLM_MODEL_NAME=${LLM_MODEL_NAME:-gpt-5.1}
  worker:
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - LLM_MODEL_NAME=${LLM_MODEL_NAME:-gpt-5.1}
```

Then set in your shell:
```bash
export OPENAI_API_KEY=sk-your_key_here
```

---

## Testing Without API Keys

### Current Test Suite
- ✅ All tests use mocks (no API keys needed)
- ✅ Tests verify logic, not API integration
- ✅ Can run full test suite without keys

### Manual Testing
- ✅ Can test UI, recording, upload
- ✅ Can test transcript parsing (uses sample SRT)
- ⚠️ Scoring will fail without OpenAI key (or use mocks)

---

## Summary

| API | Current Status | Needs Key? | For Development | For Production |
|-----|---------------|------------|-----------------|----------------|
| **Rev.ai** | Stub | ❌ No | ✅ Works | ⚠️ Needs implementation |
| **OpenAI** | Real | ✅ Yes | ⚠️ Fails without key | ✅ Needs key |

**Recommendation:**
- **Now:** Continue development without keys (stubs/mocks work fine)
- **Later:** Add OpenAI key when ready for real scoring
- **Future:** Implement real Rev.ai integration when needed

---

## Questions?

If you want to:
- **Continue development:** No keys needed, everything works with stubs
- **Test real scoring:** Provide OpenAI API key
- **Test real transcription:** Need to implement Rev.ai integration first

Let me know when you're ready to set up real API keys, and I can help configure them!

---

*Last updated: After P2-4 implementation*

