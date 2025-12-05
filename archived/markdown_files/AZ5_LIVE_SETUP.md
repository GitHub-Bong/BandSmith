# AZ-5 LIVE Mode Setup Guide

This guide explains how to run BandSmith in LIVE mode with real Azure Speech SDK and OpenAI API calls.

## Prerequisites

1. Azure Speech Service account with:
   - `AZURE_SPEECH_KEY`
   - `AZURE_SPEECH_REGION`

2. OpenAI API account with:
   - `OPENAI_API_KEY`
   - Optional: `OPENAI_MODEL` (default: `gpt-5.1`)

## Installation

1. Install dependencies:

```bash
pip install -r requirements.txt
```

This will install:
- `azure-cognitiveservices-speech>=1.32.0`
- `openai>=1.0.0`
- `requests>=2.31.0` (already present)

## Configuration

Set environment variables (example, in `.env.dev` or `docker-compose.yml`):

```bash
# Azure Speech Service
AZURE_SPEECH_KEY=your-azure-speech-key-here
AZURE_SPEECH_REGION=your-azure-region-here  # e.g., "eastus", "westus2"

# OpenAI API
OPENAI_API_KEY=your-openai-key-here
OPENAI_MODEL=gpt-5.1  # optional, defaults to gpt-5.1

# Mode switch
BANDSMITH_SPEECH_MODE=LIVE  # Set to "LIVE" for real Azure calls, "MOCK" (or unset) for offline dev/tests
```

## Running in LIVE Mode

1. **Start the stack** (API + worker + MinIO + Postgres, etc.):

```bash
docker compose up
```

2. **Verify mode** - Check logs to confirm:

```
Using LIVE Azure Speech SDK mode
```

3. **Test the pipeline**:

   - Log in as LEARNER → `/runner/p1`
   - Record an answer, upload/submit for Part 1
   - Wait for Celery to process:
     - Azure scoring (`assess_speaking` LIVE)
     - GPT final feedback (`generate_run_feedback_task`)

4. **View results**:

   - Open `/runs/{runId}/result`
   - Confirm:
     - Bands (fluency/vocab/grammar/pronunciation/overall) look reasonable
     - You see `runFeedback.overallComment` and per-part feedback text
     - Backend logs show Azure and GPT calls without unhandled errors

## Running in MOCK Mode (Offline Development)

To go back to MOCK mode (for offline dev/tests):

- Unset `BANDSMITH_SPEECH_MODE` or set it to `"MOCK"`
- No Azure or GPT calls will be made; the pipeline uses synthetic summaries
- All tests will continue to work with mocked clients

## Error Handling

- **Azure failures**: PartAttempt status is set to `FAILED`, errors are logged
- **GPT failures**: Run continues without `final_feedback_json`; bands are still available
- **Network errors**: Celery tasks will retry up to `max_retries` times with exponential backoff

## Testing

All tests use mocked clients and run offline:

```bash
python manage.py test
```

Tests patch:
- `speaking.tasks.assess_speaking` (for Azure)
- `speaking.tasks.OpenAIFeedbackClient` (for GPT)

No real API calls are made during tests.

## Troubleshooting

### "Azure speech keys not configured"
- Ensure `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION` are set
- Check that environment variables are loaded in your Docker container

### "OPENAI_API_KEY is not set"
- Ensure `OPENAI_API_KEY` is set
- Check that the key is valid and has sufficient credits

### "ModuleNotFoundError: No module named 'azure.cognitiveservices.speech'"
- Run `pip install azure-cognitiveservices-speech`
- Restart the container

### "ModuleNotFoundError: No module named 'openai'"
- Run `pip install openai>=1.0.0`
- Restart the container

