# BandSmith — SPEC (v2.0, canonical)

## Scope (MVP+)

BandSmith simulates the IELTS Speaking test (Parts 1–3) and provides:

- End-to-end speaking runs for Parts 1–3 (question bank → recording → upload → evaluation → feedback).
- Scores for all four IELTS criteria:
  - Fluency & Coherence
  - Lexical Resource
  - Grammatical Range & Accuracy
  - Pronunciation
- Overall band score for the run (0.0–9.0, half-band allowed).
- Async evaluation pipeline:
  - Audio upload via pre-signed URL (S3/MinIO).
  - STT via Rev (SRT output).
  - SRT → transcript JSON + speech statistics.
  - GPT-based scoring (bands + issue tags).
  - SQL-based KB retrieval via tags (no vectors).
  - GPT-generated final feedback using KB + scores + tags.

Pronunciation from **text-only** is treated as approximate and labelled with this limitation. A later extension may add Azure Pronunciation Assessment using the original audio.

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
- STT provider: Rev (SRT output per audio part).
- Evaluation:
  - Internal “evaluation adapter” that calls GPT (Responses API) with transcript + stats + question.
  - Optional later pronunciation adapter for Azure (separate Celery task).

---

## Anti-goals (v2.0)

- **No vector database** (no embeddings, no similarity search).
- **No general RAG pipeline**; all retrieval uses SQL and human-designed tags.
- **No long-term conversational memory**:
  - Each run is evaluated independently with all context in one request.
- **No realtime streaming conversation**:
  - Audio is uploaded and evaluated offline/async.
- **No vendor lock-in**:
  - STT and evaluation adapters are modular (Rev/GPT/Azure can be swapped with minimal changes).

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
- **Results page**:
  - Shows overall band, per-part bands, and per-criterion bands.
  - Shows per-part issue tags and short feedback.
  - Shows a friendly, run-level summary (1–3 sentences).
  - Does **not** overwhelm the learner with raw JSON or internal tags.

---

## Data model (high-level)

Core entities:

- `User`:
  - `id`, `username`, `password`, `role` (`ADMIN` | `LEARNER`).
- `Run`:
  - `id` (UUID), `user`, `created_at`, `updated_at`, `status` (`PENDING` | `IN_PROGRESS` | `COMPLETED`).
- `PartAttempt`:
  - `id` (UUID), `run`, `part_number` (1, 2, 3),
  - `object_key` (audio file key in S3),
  - `status` (`UPLOADED` | `QUEUED` | `SCORING` | `DONE` | `FAILED`),
  - `transcript_json` (JSON: segments + stats),
  - `created_at`, `updated_at`.
- `EvaluationResult`:
  - `id` (UUID), `part_attempt` (OneToOne),
  - `eval_json` (JSON: bands + tags per criterion),
  - `final_feedback_json` (optional JSON: per-part/per-criterion feedback text),
  - `created_at`.
- `Topic`:
  - `id`, `name`, `description?`.
- `BankItem`:
  - `id`, `topic`, `type` (`PART1`|`PART2`|`PART3`),
  - `status` (`DRAFT`|`APPROVED`|`ARCHIVED`),
  - `text` (question or cue card),
  - `created_at`, `updated_at`.
- `KBArticle` (knowledge base):
  - `id`,
  - `part` (`'1'` | `'2'` | `'3'` | `'general'`),
  - `criterion` (`'fluency'` | `'vocab'` | `'grammar'` | `'pronunciation'` | `'general'`),
  - `band_min` (nullable),
  - `band_max` (nullable),
  - `tags` (array of issue tags),
  - `title`,
  - `body_markdown`,
  - `created_at`, `updated_at`.

---

## Evaluation pipeline (v2.0, conceptual)

For each `PartAttempt`:

1. **Audio Upload**  
   - Frontend calls `/runs/{id}/parts/{n}/upload-url` to get a presigned PUT URL.  
   - Frontend PUTs the WAV blob to S3/MinIO with required headers.  
   - Frontend calls `/runs/{id}/parts/{n}/submit` with the `key` of the uploaded audio.  
   - Backend sets `PartAttempt.status = QUEUED` and enqueues Celery task.

2. **Transcription (Rev SRT)**  
   - Celery calls Rev with the audio file URL.  
   - When ready, Rev returns an SRT file for the part.  
   - Backend parses SRT into `transcript_json`:
     - `segments[]` with `{ index, start, end, text }`,
     - `full_transcript_raw` (all text joined, including fillers/stutters),
     - `stats` (see next section).

3. **Stats computation (from transcript)**  
   - Compute speech statistics, for example:
     - `duration_seconds` (last end – first start),
     - `word_count_total`,
     - `word_count_proper` (excluding fillers + obvious stutter fragments),
     - `words_per_minute`,
     - `filler_count` and `fillers_breakdown`,
     - `pause_longest_seconds`,
     - `pause_over_threshold_count` (e.g. >1s).
   - Store these under `transcript_json["stats"]`.

4. **GPT scoring (bands + tags)**  
   - Evaluation adapter loads:
     - BankItem text (the question/cue card),
     - `full_transcript_raw`,
     - `stats`.
   - Calls GPT with:
     - Clear instructions to act as an IELTS Speaking examiner.
     - Explicit band descriptors / examples for Band 9 and low bands (2–3).
     - A fixed tag vocabulary for each criterion (fluency, grammar, vocab, pronunciation).
     - A requirement to output **strictly-typed JSON** with:
       - Overall band (0–9),
       - Per-part per-criterion band and tags.
   - The adapter validates JSON shape and stores it in `EvaluationResult.eval_json`.

5. **KB retrieval (SQL, tags only)**  
   - Backend uses `eval_json` to get issues per part/criterion (e.g. `["frequent_fillers", "short_answers"]`).  
   - For each `(part, criterion, band, tags)`:
     - Query `KBArticle` with:
       - `criterion` = criterion or `general`,
       - `part` = part or `general`,
       - band range (`band_min`/`band_max`) if set,
       - tags overlap with the issue tags.
     - Limit to a small number (e.g. up to 2 articles per criterion per part).
   - These KB snippets are not shown raw; they are used as teaching material for GPT.

6. **GPT final feedback**  
   - Second GPT call per **Run** (not per part):
     - Input:
       - run-level and part-level bands,
       - issue tags,
       - a small set of KB articles (title + body),
       - optionally high-level stats (WPM, fillers, longest pause).
     - Prompt:
       - Write short, encouraging, personalised feedback (1–2 sentences per part + 1 overall).
       - Clearly mention which part had which issues.
       - Use KB ideas but do **not** copy them verbatim.
       - Focus on actionable advice (what to do in the next attempt).
   - Output stored in `EvaluationResult.final_feedback_json` (or run-level JSON).

7. **Result endpoint & UI**  
   - `/runs/{id}/result` aggregates:
     - Overall band.
     - Per-part bands & tags.
     - High-level stats.
     - Final feedback text.
   - The frontend presents this in a simple, motivating way.

---

## Band scoring behaviour (IELTS alignment)

- Band range: **0.0 to 9.0**, half bands allowed (e.g. 6.5).  
- GPT is explicitly told to:
  - Use the **full scale**, not cluster everything around 5.0–6.5.
  - Treat Band 9 and Band 2–3 reference snippets as anchors.
- Criteria:
  - `fluency`: uses transcript structure + stats (WPM, pauses, fillers).
  - `vocab`: uses variety, appropriateness, paraphrasing.
  - `grammar`: uses range and accuracy of structures.
  - `pronunciation`:
    - From text-only scoring is approximate and must be labelled as such.
    - A later Azure-based pronunciation score may replace or supplement it.
