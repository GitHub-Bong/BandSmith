# Acceptance Criteria (v2.1 – Azure-based scoring)

This file defines when BandSmith v2.1 is considered “functionally complete”
for the Final Year Project demo and report.

---

## A0. Auth, RBAC & Registration

- [ ] POST /auth/login:
      - Returns { token, role, user } as per API.md.
      - role ∈ {ADMIN, LEARNER}, and `user.role` matches.
- [ ] JWT includes `role` claim; /auth/me returns the same role.
- [ ] FE:
      - ADMIN login → /admin/banks.
      - LEARNER login → /runner/p1.
      - Learner is blocked from /admin/* and redirected to /login or shown Forbidden.
- [ ] POST /auth/register:
      - Creates a LEARNER user and returns {token, role, user}.
      - Learner is auto-logged in or can log in immediately.
      - Cannot create ADMIN via this endpoint.

---

## A1. Direct Upload E2E (per part)

- [ ] Backend issues pre-signed PUT with key: u/{userId}/r/{runId}/p/{n}.wav.
- [ ] Client uploads Blob via PUT (content-type validated, max size enforced).
- [ ] On success, client calls /runs/{id}/parts/{n}/submit; server enqueues Celery task.
- [ ] Unit tests for signer + submit controller.
- [ ] In REAL mode, at least one manual E2E test confirms:
      - Audio appears in MinIO/S3 with correct key.
      - Celery job for that part is queued.

---

## A2. Azure Transcription & Stats

- [ ] For each submitted PartAttempt, the worker:
      - Calls Azure Pronunciation Assessment (unscripted / language-learning mode) with the audio URL.
      - Receives a raw Azure JSON response.
- [ ] On success, `PartAttempt.transcript_json` is populated with at least:
      - `full_transcript_raw`: the main recognised transcript (e.g. NBest[0].Display).
      - `stats`:
            - `duration_seconds`,
            - `word_count_total`,
            - `words_per_minute`.
      - Additional stats (e.g. `word_count_proper`, `filler_count`, `pause_longest_seconds`) are allowed but not mandatory.
- [ ] Failure modes (Azure error, timeout) are logged and set `PartAttempt.status` to FAILED or retried with backoff.
- [ ] At least one unit test validates parsing a sample Azure JSON fixture into:
      - `full_transcript_raw`,
      - `stats`.

---

## A3. Azure Summary & Band Mapping

- [ ] There is a single **mapping helper** that:
      - Takes Azure raw JSON + question text + part metadata.
      - Computes an **Azure summary** dict with:
            - `transcript` (string),
            - `overall_scores` (pronunciation, accuracy, fluency, prosody, vocabulary, grammar, topic),
            - `ielts_bands` (fluency_coherence, lexical_resource, grammatical_range_accuracy, pronunciation, overall),
            - `problem_words` (list of key mispronunciation / break issues),
            - `meta` (question, duration_seconds).
      - Uses pure Python helpers to map 0–100 scores → IELTS bands 0–9.
- [ ] Mapping helpers are covered by unit tests:
      - Edge values (e.g. 39, 40, 49, 50, 59, 60, 79, 80, 90, 96) produce expected bands.
      - Overall IELTS band is averaged and rounded to nearest 0.5.
- [ ] A validator (e.g. `validate_azure_summary`) checks the summary shape and ranges.
- [ ] `EvaluationResult.eval_json` stores this Azure summary JSON exactly (per PartAttempt).

---

## A4. Knowledge Base (KB) & SQL Retrieval

- [ ] `KBArticle` model exists with:
      - part, criterion, band_min, band_max, tags[], title, body_markdown, created_at, updated_at.
- [ ] Admin can create/edit `KBArticle` via Django admin or an internal admin UI.
- [ ] Retrieval logic:
      - Given (part, criterion, band, and optionally derived issue tags), the backend queries DB using only SQL/ORM:
            - criterion = criterion OR 'general'
            - part = part OR 'general'
            - band_min <= band <= band_max when set
            - tags overlap derived tags (e.g. ["fluency_low", "monotone"]).
      - No vector DB, no embeddings, no similarity search.
- [ ] Retrieval returns a small capped list (e.g. ≤ 2 articles per criterion per part).
- [ ] At least one unit or integration test confirms:
      - Given a known Azure summary and derived tags, retrieval returns expected KB articles.

---

## A5. GPT Final Feedback (Using Azure Summary + Optional KB)

- [ ] There is a second GPT call that generates final feedback text for the **run**.
      - Input includes:
            - Per-part `ielts_bands` from the Azure summary.
            - Per-part transcripts.
            - Per-part `problem_words` and key scores from `overall_scores`.
            - A small selection of `KBArticle` snippets (title + body_markdown).
            - Optionally high-level stats (e.g. “duration_seconds”, “words_per_minute”).
      - System prompt instructs:
            - Azure’s scores and bands are the **ground truth**; do not change the numbers.
            - Do not invent specific mispronounced words that are not clearly supported by `problem_words` or transcript.
            - Write short, encouraging, personalised feedback.
            - Mention which part had which issue or strength.
            - Use KB ideas but do NOT copy text verbatim.
            - Focus on concrete, actionable advice.
- [ ] Output is a compact JSON structure, e.g.:
      - `runFeedback.overallComment`,
      - per-part feedback by criterion (fluency, vocab, grammar, pronunciation).
- [ ] `EvaluationResult.final_feedback_json` (or run-level JSON) stores this output.
- [ ] Errors in this step are handled gracefully (logged, but do not break `/runs/{id}/result`).

---

## A6. Runner & Results UI (v2.1)

- [ ] Runner (at least Part 1):
      - Works end-to-end in REAL mode:
            - Login as LEARNER → `/runner/p1`.
            - Record, stop, upload, submit part.
            - Next question appears quickly (≤ ~1s after submit).
- [ ] Results page `/runs/{id}/result`:
      - Shows `overallBand` (run-level).
      - Shows per-part `bands` for all four criteria + per-part overall (from Azure `ielts_bands`).
      - Shows a short per-part feedback message (1–2 sentences per criterion or part).
      - Shows an overall `runFeedback` comment.
      - Optionally shows a small “stats” section (e.g. “You spoke for 92s at 137 wpm.”).
- [ ] UI remains simple and motivating; no raw JSON is shown.

---

## A7. Admin & Security

- [ ] Admin banks:
      - ADMIN user can create/update/publish `BankItem` records for Part 1 (and optionally Parts 2–3).
      - Runner only sees APPROVED bank items.
- [ ] RBAC:
      - All `/admin/*` APIs require ADMIN.
      - All learner-facing APIs require authenticated user.
- [ ] Storage & privacy:
      - Audio is stored in a private bucket.
      - The app uses pre-signed URLs for PUT/GET.
      - No unauthenticated direct access to audio or transcripts.
- [ ] Local dev stack:
      - `docker-compose` starts api, web (optional), worker, redis, postgres, minio.
      - `/health` endpoint for API returns `{"status":"ok"}`.
