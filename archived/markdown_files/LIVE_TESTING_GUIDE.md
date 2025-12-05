# Live Mode Testing Guide

This document describes how to test the BandSmith system in LIVE mode with real Azure Speech SDK and OpenAI API calls.

## Prerequisites

1. **Environment Variables** (set in `docker-compose.yml` or `.env`):
   - `BANDSMITH_SPEECH_MODE=LIVE`
   - `AZURE_SPEECH_KEY` - Your Azure Speech Service key
   - `AZURE_SPEECH_REGION` - Your Azure region (e.g., "japaneast")
   - `OPENAI_API_KEY` - Your OpenAI API key
   - `OPENAI_MODEL` - Model to use (default: "gpt-5-mini")

2. **Docker Services Running**:
   ```bash
   docker compose up -d
   ```

3. **Test Audio File**: `test-audio.wav` in the project root

## Running Tests

### Comprehensive End-to-End Test

The most thorough test is the end-to-end test script:

```bash
# From host machine
docker compose exec api python manage.py test_live_end_to_end --audio-file ../test-audio.wav

# Or with specific test sections
docker compose exec api python manage.py test_live_end_to_end \
  --audio-file ../test-audio.wav \
  --skip-api  # Skip API endpoint tests
```

This test covers:
1. **Direct Azure Assessment** - Tests `assess_speaking_live()` directly
2. **Azure via assess_speaking()** - Tests mode switching
3. **GPT Feedback Generation** - Tests OpenAI feedback client
4. **Celery Task Pipeline** - Tests full async processing
5. **API Endpoints** - Tests storage and presigned URLs

### Quick Live Mode Test

For a quicker test that focuses on Azure and GPT:

```bash
docker compose exec api python manage.py test_live_mode --audio-file ../test-audio.wav
```

## Manual Testing Workflow

1. **Start the stack**:
   ```bash
   docker compose up
   ```

2. **Verify services are healthy**:
   ```bash
   docker compose ps
   ```

3. **Check logs for LIVE mode**:
   ```bash
   docker compose logs api | grep "LIVE"
   # Should see: "Using LIVE Azure Speech SDK mode"
   ```

4. **Test via Web Interface**:
   - Log in as LEARNER at `/login`
   - Navigate to `/runner/p1`
   - Record an answer or upload `test-audio.wav`
   - Submit for Part 1
   - Wait for Celery worker to process (check logs: `docker compose logs -f worker`)
   - View results at `/runs/{runId}/result`

5. **Monitor Worker Logs**:
   ```bash
   docker compose logs -f worker
   ```
   Look for:
   - "Calling Azure assessment for PartAttempt..."
   - "Azure assessment completed..."
   - "Generating feedback for Run..."
   - Any error messages

## Common Issues and Fixes

### Issue: "Azure speech keys not configured"

**Fix**: Ensure `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION` are set in `docker-compose.yml` or environment.

### Issue: "OPENAI_API_KEY is not set"

**Fix**: Ensure `OPENAI_API_KEY` is set in `docker-compose.yml` or environment.

### Issue: "ModuleNotFoundError: No module named 'azure.cognitiveservices.speech'"

**Fix**: The Azure SDK should be installed via `requirements.txt`. Check that the Docker image was built correctly:
```bash
docker compose build api worker
```

### Issue: "Azure recognition failed: NoMatch"

**Possible causes**:
- Audio file is too short or silent
- Audio format is unsupported (must be WAV)
- Audio quality is too poor
- Network issues connecting to Azure

**Fix**: 
- Verify audio file is valid WAV format
- Check audio has actual speech content
- Verify network connectivity to Azure

### Issue: "Failed to create audio config"

**Possible causes**:
- Audio file format is not supported by Azure SDK
- Audio file is corrupted
- File path is incorrect

**Fix**: 
- Ensure audio is WAV format
- Verify file is not corrupted
- Check file permissions

### Issue: Empty transcript from Azure

**Note**: This is logged as a warning but processing continues. Azure may still provide scores even with empty transcript.

### Issue: GPT feedback generation fails

**Possible causes**:
- Invalid API key
- Rate limiting
- Network issues
- Invalid response format

**Fix**:
- Verify API key is valid and has credits
- Check OpenAI API status
- Review worker logs for detailed error messages

## Error Handling Improvements

The following error handling improvements have been made:

1. **Azure Recognition Errors**: More detailed error messages for different failure reasons (NoMatch, Canceled, etc.)

2. **Empty Transcripts**: System now warns but continues processing if transcript is empty (Azure may still provide scores)

3. **Missing Scores**: System warns if critical scores are missing but continues with defaults

4. **Pronunciation Assessment Errors**: Better error messages if PronunciationAssessmentResult creation fails

5. **JSON Parsing**: Graceful handling if Azure JSON response cannot be parsed

## Testing Checklist

Before deploying to production, verify:

- [ ] Azure assessment works with real audio files
- [ ] GPT feedback generation produces valid JSON
- [ ] Celery tasks complete successfully
- [ ] PartAttempt status transitions correctly (QUEUED → SCORING → DONE)
- [ ] EvaluationResult is created with valid eval_json
- [ ] Run.final_feedback_json is populated
- [ ] Results endpoint returns correct data structure
- [ ] Error handling works for invalid audio files
- [ ] Retry logic works for transient failures
- [ ] Worker logs show clear progress messages

## Performance Notes

- Azure assessment typically takes 10-30 seconds per audio file
- GPT feedback generation typically takes 10-20 seconds per run
- Full pipeline (upload → Azure → GPT) typically takes 30-60 seconds
- Monitor worker logs for actual timing

## Next Steps After Testing

1. Review test results
2. Check worker logs for any warnings or errors
3. Test manually via web interface
4. Verify results are displayed correctly in the UI
5. Monitor for any edge cases or unexpected behavior









