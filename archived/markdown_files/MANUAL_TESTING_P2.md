# Manual Testing Guide - Phase 2 (P2) Features

This document provides step-by-step instructions for manually testing Phase 2 features in the BandSmith application.

---

## P2-2: SRT Parsing & Transcript Statistics

**Status:** ✅ Backend Only - Not visible in UI yet

### What Was Implemented
- SRT parsing from STT provider output
- Transcript JSON structure with segments and full transcript
- Speech statistics calculation (duration, WPM, fillers, pauses)
- Integration into Celery scoring pipeline

### How to Test

#### Via Django Admin

1. **Start the application:**
   ```bash
   cd infra
   docker compose up -d
   ```

2. **Record audio:**
   - Log in as LEARNER at `http://localhost:3000/login`
   - Go to `/runner/p1`
   - Record and submit at least one question

3. **Wait for scoring to complete:**
   - Check Celery worker logs:
     ```bash
     docker compose logs worker --tail=50
     ```
   - Look for messages like "Saved transcript_json for PartAttempt..."

4. **View transcript data:**
   - Go to Django admin: `http://localhost:8000/admin/`
   - Log in as admin
   - Navigate to **Speaking** → **Part attempts**
   - Find your PartAttempt (filter by user or date)
   - Click to view details
   - Scroll to **Transcript json** field

5. **Verify transcript_json contains:**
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

### Expected Results
- ✅ `transcript_json` field is populated (not empty `{}`)
- ✅ `segments` array contains transcript segments with timestamps
- ✅ `full_transcript_raw` contains complete transcript text
- ✅ `stats` object contains all calculated statistics
- ✅ Statistics are reasonable (WPM > 0, duration > 0, etc.)

### Troubleshooting
- **If transcript_json is empty:**
  - Check Celery worker is running: `docker compose ps worker`
  - Check worker logs for errors: `docker compose logs worker --tail=100`
  - Restart worker if needed: `docker compose restart worker`
  - Submit a NEW recording (old recordings won't have transcript_json)

---

## P2-3: GPT Scoring (Bands + Tags JSON)

**Status:** ✅ Partially Visible - Scores shown, issues/tags not yet displayed

### What Was Implemented
- Evaluation schema with tag vocabularies
- Evaluation adapter for LLM integration
- OpenAI client implementation
- eval_json storage in EvaluationResult
- Backward compatibility with legacy fields

### How to Test

#### Test 1: Recording and Scoring Flow

1. **Log in as LEARNER:**
   - Go to `http://localhost:3000/login`
   - Enter LEARNER credentials
   - You should be redirected to `/runner/p1`

2. **Record Part 1:**
   - Click **"Start Recording"** button
   - Speak for 10-30 seconds (answer the question)
   - Click **"Stop Recording"**
   - Click **"Submit Answer"**
   - Wait ~1 second for next question to appear
   - Repeat for all questions

3. **Complete Part 1:**
   - After all questions are answered, you'll see "Part 1 Complete!"
   - Click **"View Results"** button

4. **View Results:**
   - You should see:
     - **Overall Band Score** (large number at top, e.g., 6.5)
     - **Part 1** card with:
       - Fluency & Coherence score
       - Lexical Resource score
       - Grammar Range & Accuracy score
       - Pronunciation score
       - Overall score (highlighted)
     - **Tips for Improvement** (bullet points)

#### Test 2: Results Page Polling

1. **Complete a recording session** (as above)

2. **Navigate to results page:**
   - URL: `http://localhost:3000/runs/{runId}/result`
   - Or click "View Results" from Part 1 page

3. **Observe polling behavior:**
   - If scoring is in progress: You'll see "Evaluating your answers..." message
   - Page auto-refreshes every 2 seconds
   - When scoring completes: Scores appear automatically
   - "Last updated" timestamp is shown at top

4. **Expected behavior:**
   - ✅ Page shows loading state while scoring
   - ✅ Page auto-updates when results are ready
   - ✅ No need to manually refresh
   - ✅ "Last updated" timestamp updates

#### Test 3: Verify Scores Come from eval_json

1. **Complete a recording and view results:**
   - Note the scores shown on the website

2. **Check Django admin:**
   - Go to `http://localhost:8000/admin/`
   - Navigate to **Speaking** → **Evaluation results**
   - Find the EvaluationResult for your PartAttempt
   - Click to view details

3. **Verify eval_json field:**
   ```json
   {
     "overall_band": 6.5,
     "fluency": {
       "band": 6.0,
       "issues": ["frequent_fillers", "short_answers"]
     },
     "vocab": {
       "band": 6.5,
       "issues": ["limited_range"]
     },
     "grammar": {
       "band": 6.0,
       "issues": ["tense_consistency"]
     },
     "pronunciation": {
       "band": 5.5,
       "issues": []
     }
   }
   ```

4. **Compare with UI:**
   - Scores in UI should match `eval_json` bands
   - Legacy fields (`fc`, `lr`, `gra`, `prn`, `overall`) should also match

#### Test 4: Multiple Parts Scoring

1. **Complete Part 1:**
   - Record and submit all Part 1 questions
   - View results (should show Part 1 scores)

2. **Complete Part 2:**
   - Go to `/runner/p2` (if available)
   - Record cue card response (2-4 minutes)
   - Submit

3. **Complete Part 3:**
   - Go to `/runner/p3` (if available)
   - Record discussion questions
   - Submit

4. **View combined results:**
   - Results page should show:
     - ✅ All completed parts
     - ✅ Each part has its own score card
     - ✅ Each part has separate scores and tips
     - ✅ Overall band calculated across all parts

### Expected Results
- ✅ Overall band score displayed prominently
- ✅ Per-criterion scores shown (Fluency, Vocab, Grammar, Pronunciation)
- ✅ Tips for improvement displayed as bullet points
- ✅ Results page polls and auto-updates
- ✅ Scores match eval_json in Django admin
- ✅ Multiple parts show separate score cards

### Troubleshooting
- **If scores don't appear:**
  - Check Celery worker logs: `docker compose logs worker --tail=100`
  - Look for errors in GPT evaluation
  - Verify `OPENAI_API_KEY` is set (if using real API)
  - Check EvaluationResult was created in Django admin

- **If polling doesn't work:**
  - Check browser console for errors
  - Verify API endpoint is accessible
  - Check network tab for failed requests

---

## P2-4: Knowledge Base (KBArticle)

**Status:** ✅ Backend Only - Not visible in UI yet

### What Was Implemented
- KBArticle model with part, criterion, band range, tags, and content fields
- PostgreSQL ArrayField for tags storage
- Django admin interface for managing KB articles
- SQL-based retrieval helper (no vectors, no embeddings)
- Tag-based article matching using ArrayField overlap

### How to Test

#### Via Django Admin

1. **Access Django admin:**
   - Go to `http://localhost:8000/admin/`
   - Log in as admin

2. **Navigate to KB Articles:**
   - Go to **Speaking** → **KB articles**
   - Click **"Add KB article"**

3. **Create a KB article:**
   - **Part:** Select "1", "2", "3", or "general"
   - **Criterion:** Select "fluency", "vocab", "grammar", "pronunciation", or "general"
   - **Band min:** Optional (e.g., 4.0)
   - **Band max:** Optional (e.g., 6.0)
   - **Tags:** Enter tags separated by commas (e.g., `frequent_fillers, long_pauses`)
     - Valid tags come from `evaluation_schema.py`:
       - Fluency: `short_answers`, `long_pauses`, `frequent_fillers`, `repetition`, `self_correction`, `slow_rate`, `uneven_rhythm`
       - Grammar: `tense_consistency`, `subject_verb_agreement`, `article_usage`, `preposition_errors`, `sentence_fragments`, `run_on_sentences`
       - Vocab: `limited_range`, `repetition_of_simple_words`, `incorrect_word_choice`, `weak_paraphrasing`, `limited_linking_phrases`, `topic_specific_vocab_missing`
       - Pronunciation: `word_stress`, `sentence_stress`, `intonation`, `consonant_sounds`, `vowel_sounds`, `connected_speech`
   - **Title:** Short title (e.g., "Reducing Filler Words")
   - **Body markdown:** Teaching content (e.g., "Practice pausing instead of using filler words like 'um' and 'uh'.")
   - Click **"Save"**

4. **Verify article appears:**
   - Article should appear in the list
   - Check that all fields are displayed correctly

#### Test KB Retrieval via Django Shell

1. **Open Django shell:**
   ```bash
   cd infra
   docker compose exec api python manage.py shell
   ```

2. **Import retrieval function:**
   ```python
   from speaking.kb_retrieval import get_kb_articles_for_issues
   ```

3. **Test retrieval:**
   ```python
   # Test 1: Match by part, criterion, and tags
   articles = get_kb_articles_for_issues(
       part="1",
       criterion="fluency",
       band=5.5,
       issues=["frequent_fillers"],
       limit=2
   )
   print([a.title for a in articles])
   # Should return articles with part=1 or general, criterion=fluency or general,
   # band in range, and tags overlapping with ["frequent_fillers"]
   
   # Test 2: Match with band range
   articles = get_kb_articles_for_issues(
       part="1",
       criterion="fluency",
       band=5.0,
       issues=["frequent_fillers"],
       limit=2
   )
   print([a.title for a in articles])
   # Should only return articles where band_min <= 5.0 <= band_max
   # (or where band_min/band_max are NULL)
   
   # Test 3: Empty issues list
   articles = get_kb_articles_for_issues(
       part="1",
       criterion="fluency",
       band=5.5,
       issues=[],  # Empty
       limit=2
   )
   print([a.title for a in articles])
   # Should return articles matching part/criterion/band, ignoring tags
   ```

4. **Expected results:**
   - ✅ Articles are returned based on matching criteria
   - ✅ More specific articles (part=1, criterion=fluency) come before general ones
   - ✅ Band range filtering works correctly
   - ✅ Tag overlap matching works
   - ✅ Limit is respected

### Expected Results
- ✅ Can create KB articles via Django admin
- ✅ Articles can be filtered by part, criterion, band range, and tags
- ✅ Retrieval function returns relevant articles
- ✅ Ordering prioritizes specific articles over general ones

### Troubleshooting
- **If tags don't save:**
  - Ensure PostgreSQL is running
  - Check ArrayField is properly configured
  - Verify tags are entered as comma-separated values

- **If retrieval doesn't work:**
  - Check Django shell for errors
  - Verify articles exist with matching criteria
  - Check band ranges are set correctly

---

## Quick Test Checklist

### P2-2: Transcript Statistics
- [ ] Record audio in Part 1 runner
- [ ] Submit recording
- [ ] Check Django admin → Part attempts
- [ ] Verify `transcript_json` is populated
- [ ] Check `stats` object contains all fields
- [ ] Verify statistics are reasonable

### P2-3: GPT Scoring
- [ ] Record audio in Part 1 runner
- [ ] Submit recording and see next question appear
- [ ] Complete all Part 1 questions
- [ ] View results page and see scores
- [ ] Verify scores match Django admin `eval_json`
- [ ] Check results page polling works
- [ ] Verify tips are displayed

### P2-4: Knowledge Base
- [ ] Create KB articles in Django admin
- [ ] Test KB retrieval via Django shell
- [ ] Verify articles are returned correctly
- [ ] Check ordering (specific before general)

---

## Notes

### What's Not Yet Visible in UI
1. **Transcript Statistics:**
   - Words per minute (WPM)
   - Filler word count
   - Pause duration
   - Word counts
   - *These are stored in `transcript_json` but not displayed yet*

2. **Issue Tags:**
   - Tags like "frequent_fillers", "tense_consistency", etc.
   - *These are stored in `eval_json.issues` but not displayed yet*

3. **KB Articles:**
   - *Not used in feedback generation yet (next step: P2-5)*
   - *Can be created/managed in Django admin*

### Next Steps
- P2-5 will integrate KB articles into feedback generation
- UI will display transcript statistics and issue tags
- Feedback will be generated using KB articles + eval_json

---

## Summary

| Feature | Where to Test | What You'll See |
|---------|---------------|-----------------|
| **P2-2 Transcript Parsing** | Django Admin → Part Attempts | `transcript_json` field with segments & stats |
| **P2-3 Band Scores** | Website → Results Page | Overall band + per-criterion scores |
| **P2-3 Tips** | Website → Results Page | Bullet-pointed improvement tips |
| **P2-3 Polling** | Website → Results Page | Auto-refresh while scoring |
| **P2-3 eval_json** | Django Admin → Evaluation Results | Full evaluation JSON with bands & issues |
| **P2-4 KB Articles** | Django Admin → KB Articles | Create/manage teaching tips |

---

*Last updated: After P2-4 implementation*

