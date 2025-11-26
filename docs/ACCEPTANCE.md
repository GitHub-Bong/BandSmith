## 3. `docs/ACCEPTANCE.md` — **v2.0**

This file defines when BandSmith v2.0 is considered “functionally complete”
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

## A2. Transcription & Stats (Rev SRT)

- [ ] For each submitted PartAttempt:
      - Worker calls Rev with the audio URL and obtains an SRT file.
      - On success, PartAttempt.transcript_json is populated with:
          - segments: [{index, start, end, text}, ...]
          - full_transcript_raw: string (all text joined, fillers included).
          - stats: {
                duration_seconds,
                word_count_total,
                word_count_proper,
                words_per_minute,
                filler_count,
                fillers_breakdown,
                pause_longest_seconds,
                pause_over_threshold_count
            }
- [ ] Failure modes (Rev error, timeout) are logged and set PartAttempt.status to FAILED or retried with backoff.
- [ ] At least one unit test validates SRT parsing into segments + stats.

---

## A3. GPT Scoring (Bands + Tags JSON)

- [ ] There is a single evaluation adapter function that:
      - Takes question text, transcript_json (including stats), and part metadata.
      - Calls GPT (Responses API) with a clear system prompt as IELTS examiner.
      - Includes Band 9 and low-band (2–3) reference snippets in the prompt.
      - Explicitly asks to use the full 0–9 IELTS scale, not cluster around 5–6.5.
- [ ] GPT returns strictly-typed JSON with:
      - overall_band (0.0–9.0).
      - per-part entries with, at minimum:
            {
              "fluency": { "band": number, "issues": [tags...] },
              "vocab":   { "band": number, "issues": [tags...] },
              "grammar": { "band": number, "issues": [tags...] },
              "pronunciation": { "band": number, "issues": [tags...] }
            }
- [ ] The adapter validates JSON shape; on malformed output:
      - It retries with a clarifying prompt OR logs and marks part as FAILED, but never crashes the worker.
- [ ] EvaluationResult.eval_json stores this JSON exactly (for each PartAttempt).
- [ ] A small tag vocabulary is documented for each criterion (fluency, vocab, grammar, pronunciation) and actually used in prompts.

---

## A4. Knowledge Base (KB) & SQL Retrieval

- [ ] KBArticle model exists with:
      - part, criterion, band_min, band_max, tags[], title, body_markdown, created_at, updated_at.
- [ ] Admin can create/edit KBArticle via Django admin or an internal admin UI.
- [ ] Retrieval logic:
      - Given (part, criterion, band, issues[]), the backend queries DB using only SQL/ORM:
            - criterion = criterion OR 'general'
            - part = part OR 'general'
            - band_min <= band <= band_max when set
            - tags overlap issues[]
      - No vector DB, no embeddings, no similarity search.
- [ ] Retrieval returns a small capped list (e.g. ≤ 2 articles per criterion per part).
- [ ] At least one unit test or integration test confirms:
      - Given a known eval_json with tags, retrieval returns expected KB articles.

---

## A5. GPT Final Feedback (Using KB + Scores + Tags)

- [ ] There is a second GPT call that generates final feedback text for the run.
      - Input includes:
          - run-level and part-level bands,
          - issue tags per criterion,
          - a small selection of KBArticle snippets (title + body),
          - optionally high-level stats (WPM, fillers, longest pause).
      - System prompt instructs:
          - Write short, encouraging, personalised feedback.
          - Mention which part had which issue.
          - Use KB ideas but do NOT copy text verbatim.
          - Focus on concrete, actionable advice.
- [ ] Output is a compact JSON structure, e.g.:
      - runFeedback.overallComment
      - per-part feedback by criterion.
- [ ] EvaluationResult.final_feedback_json (or equivalent) stores this output.
- [ ] Errors in this step are handled gracefully (logged, but do not break /result).

---

## A6. Runner & Results UI (v2.0)

- [ ] Runner (at least Part 1):
      - Works end-to-end in REAL mode:
          - Login as LEARNER → /runner/p1.
          - Record, stop, upload, submit part.
          - Next question appears quickly (≤ ~1s after submit).
- [ ] Results page `/runs/{id}/result`:
      - Shows overallBand.
      - Shows per-part `bands` for all four criteria + per-part overall.
      - Shows per-part `issues` tags (user-friendly labels).
      - Shows a short per-part feedback message (1–2 sentences).
      - Shows an overall runFeedback comment.
      - Optionally shows a small “stats” section (e.g. “You spoke for 92s at 137 wpm with 18 fillers.”).
- [ ] UI remains simple and motivating; no raw JSON is shown.

---

## A7. Admin & Security

- [ ] Admin banks:
      - ADMIN user can create/update/publish BankItem records for Part 1 (and optionally Parts 2–3).
      - Runner only sees APPROVED bank items.
- [ ] RBAC:
      - All /admin/* APIs require ADMIN.
      - All learner-facing APIs require authenticated user.
- [ ] Storage & privacy:
      - Audio is stored in a private bucket.
      - The app uses pre-signed URLs for PUT/GET.
      - No unauthenticated direct access to audio or transcripts.
- [ ] Local dev stack:
      - docker-compose starts api, web (optional), worker, redis, postgres, minio.
      - /health endpoint for API returns {"status":"ok"}.
