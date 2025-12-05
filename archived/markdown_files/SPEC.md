# BandSmith — SPEC (v2.1, Azure scoring, canonical)

## Scope (MVP+)

BandSmith simulates the IELTS Speaking test (Parts 1–3) and provides:

- End-to-end speaking runs for Parts 1–3 (question bank → recording → upload → evaluation → feedback).
- Scores for all four IELTS criteria:
  - Fluency & Coherence
  - Lexical Resource
  - Grammatical Range & Accuracy
  - Pronunciation
- Overall band score for the run (0.0–9.0, half-bands allowed).
- Async evaluation pipeline:
  - Audio upload via pre-signed URL (S3/MinIO).
  - Speech + low-level scoring via **Azure Pronunciation Assessment** (unscripted / language-learning mode).
  - Backend mapping from Azure 0–100 scores → IELTS bands (0–9).
  - Simple “Azure summary” JSON per part stored in the DB.
  - Optional SQL-based KB retrieval (no vectors).
  - GPT-generated final feedback that *explains* Azure’s scores and gives tips.

Azure is the **primary scoring engine**. GPT **does not invent scores**; it explains and teaches based on Azure’s numbers.

---

## Architecture (non-negotiable)

- Frontend: Next.js (runner + admin + profile).
- Backend: Django + DRF.
- DB: PostgreSQL.
- Storage: S3-compatible (MinIO in dev), private bucket; pre-signed PUT for upload, GET for internal access.
- Async: Celery + Redis.
- Auth: JWT.
- RBAC:
  - Roles = `ADMIN` | `LEARNER`.
  - JWT includes `role` claim.
  - Admin-only pages/APIs guarded on both client and server.
- Speech & scoring provider:
  - Azure Speech / Pronunciation Assessment (unscripted / language-learning mode, en-US).
- Evaluation:
  - Internal **Azure adapter** that calls Azure and stores raw JSON for each `PartAttempt`.
  - Internal **mapping layer** that turns Azure scores (0–100) into IELTS bands (0–9).
  - Internal **“Azure summary”** per part stored in `EvaluationResult.eval_json`.
  - GPT is used only for **final feedback**, not for primary scoring.

---

## Anti-goals (v2.1)

- **No vector database** (no embeddings, no similarity search).
- **No general RAG pipeline**; all retrieval uses SQL and human-designed tags.
- **No long-term conversational memory**:
  - Each run is evaluated independently with all context in one request.
- **No realtime streaming conversation**:
  - Audio is uploaded and evaluated offline/async.
- **No vendor lock-in to a single LLM as scorer**:
  - Primary scoring is Azure (numeric); GPT can be swapped for explaining those scores with minimal changes.
- **No “GPT-only scoring”**:
  - Band scores are not invented directly by GPT prompts.

---

## UX constraints

- **Login & Routing**:
  - After successful login:
    - `ADMIN` → `/admin/banks` (admin home).
    - `LEARNER` → `/runner/p1` (runner home).
  - Unauthorized access to admin routes redirects to `/login` or shows a Forbidden message.

- **Registration**:
  - Learner can self-register from `/register`.
  - Registered users are always `LEARNER`.
  - Admin accounts are created internally (e.g. Django admin / management command).

- **Runner experience**:
  - Part 1 & 3: record → stop → upload → **next question appears within ~1s**. Scoring continues in background.
  - Part 2: one cue card; candidate speaks 2–4 minutes; upload and evaluation are async.
  - Errors in upload or scoring show clear, non-technical messages.

- **Results page**:
  - Shows overall band, per-part bands, and per-criterion bands.
  - Shows short, human-readable feedback per part and one run-level summary.
  - May optionally show a small “stats” section (duration, WPM, etc.).
  - Does **not** overwhelm the learner with raw JSON or internal technical fields.

---

## Data model (high-level)

Core entities:

- `User`:
  - `id`, `username`, `password`, `role` (`ADMIN` | `LEARNER`).

- `Run`:
  - `id` (UUID), `user`, `created_at`, `updated_at`,
  - `status` (`PENDING` | `IN_PROGRESS` | `COMPLETED`).

- `PartAttempt`:
  - `id` (UUID), `run`, `part_number` (1, 2, 3),
  - `object_key` (audio file key in S3/MinIO),
  - `status` (`UPLOADED` | `QUEUED` | `SCORING` | `DONE` | `FAILED`),
  - `transcript_json` (JSON from Azure + derived stats), e.g.:
    - `full_transcript_raw`: string (Azure transcript; may include minor errors/disfluencies),
    - `stats`: at minimum:
      - `duration_seconds`,
      - `word_count_total`,
      - `words_per_minute`,
      - optionally `word_count_proper`, `filler_count`, `pause_longest_seconds`, etc.
  - `created_at`, `updated_at`.

- `EvaluationResult`:
  - `id` (UUID), `part_attempt` (OneToOne),
  - `eval_json`: **Azure summary JSON** for this part (see “Evaluation pipeline” below),
  - `final_feedback_json` (optional JSON: per-part/per-criterion feedback text + run-level comment),
  - `created_at`.

- `Topic`:
  - `id`, `name`, `description?`.

- `BankItem`:
  - `id`, `topic`, `type` (`PART1` | `PART2` | `PART3`),
  - `status` (`DRAFT` | `APPROVED` | `ARCHIVED`),
  - `text` (question or cue card),
  - `created_at`, `updated_at`.

- `KBArticle` (knowledge base, optional but recommended):
  - `id`,
  - `part` (`'1'` | `'2'` | `'3'` | `'general'`),
  - `criterion` (`'fluency'` | `'vocab'` | `'grammar'` | `'pronunciation'` | `'general'`),
  - `band_min` (nullable),
  - `band_max` (nullable),
  - `tags` (array of issue tags, e.g. `["fluency_low", "monotone"]`),
  - `title`,
  - `body_markdown`,
  - `created_at`, `updated_at`.

---

## Evaluation pipeline (v2.1, conceptual)

For each `PartAttempt`:

1. **Audio Upload**

   - Frontend calls `/runs/{id}/parts/{n}/upload-url` to get a presigned PUT URL.
   - Frontend PUTs the WAV blob to S3/MinIO with required headers.
   - Frontend calls `/runs/{id}/parts/{n}/submit` with the `key` of the uploaded audio.
   - Backend sets `PartAttempt.status = QUEUED` and enqueues a Celery task.

2. **Azure call (speech + scoring)**

   - Celery worker resolves a temporary URL to the audio object.
   - Worker calls Azure Speech / Pronunciation Assessment (unscripted / language learning mode, en-US).
   - Azure returns raw JSON with:
     - Recognised transcript (e.g. `NBest[0].Display`),
     - Pronunciation / delivery scores:
       - `PronScore`, `AccuracyScore`, `FluencyScore`, `ProsodyScore` (0–100),
     - Content-related scores (language learning):
       - `VocabularyScore`, `GrammarScore`, `TopicScore` (0–100),
     - Word-level and prosody error info:
       - `ErrorType` such as `Mispronunciation`, `UnexpectedBreak`, `MissingBreak`, `Monotone`,
       - Associated confidences.

   - Worker stores the raw Azure JSON temporarily in memory (or optionally in a debug field / log).

3. **Azure summary + stats**

   - Backend builds an **Azure summary** dict for this part, with shape (conceptual):

     ```json
     {
       "transcript": "string",
       "overall_scores": {
         "pronunciation": 73,
         "accuracy": 78,
         "fluency": 61,
         "prosody": 55,
         "vocabulary": 65,
         "grammar": 52,
         "topic": 80
       },
       "ielts_bands": {
         "fluency_coherence": 6.0,
         "lexical_resource": 6.5,
         "grammatical_range_accuracy": 5.5,
         "pronunciation": 6.0,
         "overall": 6.0
       },
       "problem_words": [
         {
           "word": "fascinating",
           "issue": "mispronunciation",
           "accuracy": 44.5
         },
         {
           "word": "am",
           "issue": "unexpected_break_before",
           "confidence": 0.82
         }
       ],
       "meta": {
         "question": "Describe a fun day you recently had.",
         "duration_seconds": 58.0
       }
     }
     ```

   - Steps:

     - Extract transcript → store in both:
       - `EvaluationResult.eval_json["transcript"]`,
       - `PartAttempt.transcript_json["full_transcript_raw"]`.
     - Compute simple stats (duration, word counts, WPM, etc.) and store under `PartAttempt.transcript_json["stats"]`.
     - Use mapping helpers to convert 0–100 scores into IELTS bands (see “Band scoring behaviour”).
     - Identify key `problem_words` from word-level / prosody info above a chosen confidence threshold.
     - Validate this summary with a dedicated helper (e.g. `validate_azure_summary`).
     - Persist the summary into `EvaluationResult.eval_json`.

4. **KB retrieval (optional)**

   - Backend can derive **issue tags** from the Azure summary, for example:
     - If `ielts_bands.fluency_coherence < 6.0` → tag `fluency_low`.
     - If many `UnexpectedBreak` entries → tag `frequent_breaks`.
     - If pronunciation band < 6.0 → tag `pronunciation_low`.
   - For each `(part, criterion, band, tags)`:
     - Query `KBArticle` with:
       - `criterion` = that criterion OR `'general'`,
       - `part` = that part OR `'general'`,
       - `band_min`/`band_max` when set,
       - `tags` overlapping the derived tags.
     - Limit to a small number (e.g. up to 2 articles per criterion per part).
   - These KB snippets are **not** shown raw; they are used as teaching material for GPT.

5. **GPT final feedback**

   - A single GPT call per **Run** (not per part).
   - Input:
     - The Azure summary per part (transcript, overall_scores, ielts_bands, problem_words, meta).
     - Optional KBArticle snippets (title + body_markdown).
     - Optionally a compact, human-readable summary of stats (duration, WPM).
   - System prompt (conceptual):
     - GPT acts as an IELTS Speaking tutor.
     - Azure’s `ielts_bands` are **ground truth**; GPT must not change the numbers.
     - GPT may explain *why* the scores make sense and highlight concrete issues.
     - GPT must not invent specific mispronounced words that Azure did not flag, unless clearly obvious from transcript.
     - Tone is encouraging, with 3–5 actionable tips.
   - Output (stored in `Run.final_feedback_json`), e.g.:
     - `runFeedback.overallComment`,
     - `perPart[1].feedback[criterion]` short text,
     - etc.

6. **Result endpoint & UI**

   - `/runs/{id}/result` aggregates for a run:
     - Overall band (derived from per-part `ielts_bands`),
     - Per-part bands per criterion (from Azure summary),
     - Per-part small stats (duration, WPM, etc.),
     - Per-part feedback (from `final_feedback_json`),
     - Run-level overall comment.
   - Frontend displays these fields in a **simple, motivating** layout.

---

## Band scoring behaviour (IELTS alignment)

- Band range: **0.0 to 9.0**, half bands allowed (e.g. 6.5).
- Back-end mapping:
  - Pronunciation:
    - Uses Azure pronunciation-related scores (e.g. PronScore, AccuracyScore, ProsodyScore).
  - Fluency & Coherence:
    - Uses Azure `FluencyScore` (+ optionally prosody / break errors).
  - Lexical Resource:
    - Uses Azure `VocabularyScore`.
  - Grammatical Range & Accuracy:
    - Uses Azure `GrammarScore`.
- Mapping from 0–100 → IELTS bands is implemented in pure Python helpers, e.g.:

  - Example (conceptual, to be tuned):

    - 0–39   → Band 4.0
    - 40–49  → Band 5.0
    - 50–59  → Band 5.5–6.0
    - 60–69  → Band 6.0–6.5
    - 70–79  → Band 7.0
    - 80–89  → Band 7.5–8.0
    - 90–100 → Band 8.5–9.0

- Overall band:
  - Computed as an average (or weighted average) of the four criteria,
  - Rounded to the nearest 0.5.

- GPT’s role:
  - GPT does **not** decide the numeric bands.
  - GPT uses `ielts_bands` and `problem_words` to explain and advise.
  - GPT may use short rubric text / KB articles to phrase feedback in IELTS style.
