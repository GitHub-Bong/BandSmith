# Transcript Pipeline Testing Guide

## Quick Answer: Why is transcript_json empty?

**The empty `transcript_json` you're seeing is normal!** 

Your existing PartAttempts were processed **before** we added the transcript_json functionality. The Celery worker was running old code that didn't populate this field.

**Solution:** The worker has been restarted with the new code. Any **NEW** audio recordings you submit will have `transcript_json` populated automatically.

---

## Running Tests

### Option 1: Django Management Command (Recommended)

```bash
cd infra
docker compose exec api python manage.py test_transcript
```

This runs comprehensive tests including:
- SRT parsing
- STT adapter
- Database verification
- Full pipeline mock test

### Option 2: Unit Tests

```bash
cd infra
docker compose exec api python manage.py test speaking.tests_transcript
```

### Option 3: Quick Shell Test

```bash
cd infra
docker compose exec api python manage.py shell
```

Then in the shell:
```python
from speaking.transcript import parse_srt_to_transcript_json

srt = """1
00:00:00,000 --> 00:00:02,500
Hello, my name is John.

2
00:00:02,500 --> 00:00:05,200
Um, I would like to talk about my favorite hobby.
"""

result = parse_srt_to_transcript_json(srt)
print(f"Segments: {len(result['segments'])}")
print(f"Duration: {result['stats']['duration_seconds']:.2f}s")
print(f"Fillers: {result['stats']['filler_count']}")
```

---

## Testing with Your Audio File

You have an audio file at `C:\Users\bweil\BandSmith\infra\tmp\test_audio.m4a`. To test the full pipeline:

### Step 1: Upload via Web Interface

1. Log in to the web interface
2. Create a new run
3. Record or upload audio for Part 1
4. Submit the part

### Step 2: Check the Result

After the Celery task completes (check worker logs), verify in Django shell:

```bash
docker compose exec api python manage.py shell
```

```python
from speaking.models import PartAttempt

# Get the latest PartAttempt
attempt = PartAttempt.objects.order_by('-created_at').first()

if attempt:
    print(f"Status: {attempt.status}")
    print(f"Has transcript: {bool(attempt.transcript_json and attempt.transcript_json != {})}")
    
    if attempt.transcript_json and attempt.transcript_json != {}:
        t = attempt.transcript_json
        print(f"Segments: {len(t.get('segments', []))}")
        print(f"Duration: {t.get('stats', {}).get('duration_seconds', 0):.2f}s")
        print(f"Words: {t.get('stats', {}).get('word_count_total', 0)}")
        print(f"WPM: {t.get('stats', {}).get('words_per_minute', 0):.1f}")
```

### Step 3: Check Worker Logs

```bash
docker compose logs worker --tail=50 | Select-String -Pattern "transcript|SRT|Transcribing"
```

You should see messages like:
- "Transcribing audio for PartAttempt..."
- "Parsing SRT for PartAttempt..."
- "Saved transcript_json for PartAttempt..."

---

## What Gets Populated

When a PartAttempt is processed, `transcript_json` will contain:

```json
{
  "segments": [
    {
      "index": 1,
      "start": 0.0,
      "end": 2.5,
      "text": "Hello, my name is John."
    },
    ...
  ],
  "full_transcript_raw": "Hello, my name is John. Um, I would like...",
  "stats": {
    "duration_seconds": 8.0,
    "word_count_total": 23,
    "word_count_proper": 20,
    "words_per_minute": 150.0,
    "filler_count": 3,
    "fillers_breakdown": {
      "um": 1,
      "like": 2
    },
    "pause_longest_seconds": 0.3,
    "pause_over_threshold_count": 0
  }
}
```

---

## Troubleshooting

### transcript_json is still empty after new recording

1. **Check worker is running:**
   ```bash
   docker compose ps worker
   ```

2. **Check worker logs for errors:**
   ```bash
   docker compose logs worker --tail=100
   ```

3. **Restart worker if needed:**
   ```bash
   docker compose restart worker
   ```

4. **Manually trigger task (for testing):**
   ```python
   from speaking.tasks import score_audio
   from speaking.models import PartAttempt
   
   attempt = PartAttempt.objects.order_by('-created_at').first()
   score_audio(str(attempt.id))  # Run synchronously
   ```

### Worker not processing tasks

1. Check Redis is running: `docker compose ps redis`
2. Check worker logs: `docker compose logs worker`
3. Restart worker: `docker compose restart worker`

---

## Files Created

- `api/speaking/transcript.py` - SRT parsing and stats
- `api/speaking/stt_providers/rev_adapter.py` - STT adapter (stub)
- `api/speaking/management/commands/test_transcript.py` - Test command
- `api/test_transcript_pipeline.py` - Comprehensive test script
- `api/run_transcript_tests.py` - Quick test script

---

## Next Steps

1. ✅ Code is implemented and tested
2. ✅ Worker has been restarted
3. ⏭️ **Submit a NEW audio recording** through the web interface
4. ⏭️ Verify `transcript_json` is populated in Django admin or via shell

The existing empty `transcript_json` records are from before the update - this is expected and normal!

