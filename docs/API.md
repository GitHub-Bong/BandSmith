# API Contracts (v2.0)

This file defines **public HTTP contracts** between the frontend and backend.
Internal calls to Rev, GPT, or Azure are not exposed as HTTP endpoints.

---

## Auth

POST /auth/login

Request:
```json
{ "username": "string", "password": "string" }

Response:
{
  "token": "<jwt>",
  "role": "ADMIN" | "LEARNER",
  "user": {
    "id": "string",
    "username": "string",
    "role": "ADMIN" | "LEARNER"
  }
}

Notes:
- JWT includes the role claim.
- On the frontend, role is used for routing and guards.

### POST /auth/register (Learner only)

Request:
{
  "username": "string",
  "password": "string",
  "confirmPassword": "string"
}

Response (on success):
{
  "token": "<jwt>",
  "role": "LEARNER",
  "user": {
    "id": "string",
    "username": "string",
    "role": "LEARNER"
  }
}
Notes:
- Always creates a LEARNER user.
- ADMIN users are created via internal tools (not via this endpoint).


GET /auth/me
Response:
{
  "user": {
    "id": "string",
    "username": "string",
    "role": "ADMIN" | "LEARNER"
  }
}


Runs
POST /runs
Creates a new speaking run for the current user.
Response:
{ "runId": "string" }

POST /runs/{id}/parts/{n}/upload-url
Returns a pre-signed PUT URL for uploading audio for part n of run {id}.
Response:
{
  "url": "https://s3-or-minio-presigned-put-url",
  "headers": {
    "Content-Type": "audio/wav"
  },
  "key": "u/{userId}/r/{runId}/p/{n}.wav"
}
Notes:
- Content-Type is always audio/wav.
- Backend may enforce max size via presigned conditions.

POST /runs/{id}/parts/{n}/submit
Marks a part’s audio as uploaded and enqueues scoring.

Request:
{
  "key": "u/{userId}/r/{runId}/p/{n}.wav"
}
Response:
{
  "status": "queued",
  "attemptId": "string"
}

GET /runs/{id}/result

Returns evaluation results for a run.

Response (v2.0 shape):
{
  "overallBand": 6.5,
  "parts": [
    {
      "n": 1,
      "bands": {
        "fluency": 6.0,
        "vocab": 6.5,
        "grammar": 6.0,
        "pronunciation": 5.5,
        "overall": 6.0
      },
      "issues": {
        "fluency": ["frequent_fillers", "short_answers"],
        "vocab": ["limited_range"],
        "grammar": ["tense_consistency"],
        "pronunciation": []
      },
      "stats": {
        "durationSeconds": 92,
        "wordCountTotal": 210,
        "wordCountProper": 192,
        "wordsPerMinute": 137,
        "fillerCount": 18,
        "longestPauseSeconds": 2.3
      },
      "feedback": {
        "fluency": "In Part 1, your answers were often quite short and contained many fillers. Try to give 2–3 sentence answers with fewer 'um's.",
        "vocab": "You used some suitable everyday words, but there was limited variety. Practice adding more descriptive adjectives.",
        "grammar": "You occasionally shifted tenses in the middle of your stories. Focus on keeping past stories mostly in the past tense.",
        "pronunciation": "Estimated from text only: some words may be unclear, but this is approximate. A real pronunciation analysis would need the audio."
      }
    }
  ],
  "runFeedback": {
    "overallComment": "You have good ideas and can speak at a reasonable pace, but frequent fillers and tense shifts make it harder to follow your answers."
  },
  "updatedAt": "ISO8601"
}

Notes:
- overallBand is a run-level band (0.0–9.0).
- parts array has one entry per part number that was attempted and scored.
- bands and issues come from EvaluationResult.eval_json.
- stats come from PartAttempt.transcript_json["stats"].
- feedback and runFeedback come from the final GPT feedback step and should be short and encouraging.
- If a part has not yet been scored:
- It may be omitted from parts, OR included with bands/feedback set to null — behaviour must be consistent and documented in code comments.


Admin (requires ADMIN)
GET /admin/banks
List bank items.
POST /admin/banks
Create a new bank item.
GET /admin/banks/{id}
Get a specific bank item.
PUT /admin/banks/{id}
Update a bank item.
POST /admin/banks/{id}/publish
Transition a bank item from DRAFT → APPROVED.

Notes:
- All /admin/banks* endpoints require role ADMIN.
- Non-ADMIN receives HTTP 403 with a JSON error body.


Knowledge Base (KB) (API usage in v2.0)

For v2.0, KB is mainly managed via Django admin or internal tools:
# KBArticle is edited by admins (no public JSON API required for MVP).
# Retrieval for evaluation is entirely internal (no FE endpoint).
# A future version may add:
## GET /admin/kb listing articles,
## POST /admin/kb to create new ones,
## guarded by ADMIN and not required for v2.0.\


---

## 3. `docs/ACCEPTANCE.md` — **v2.0**

Replace the whole file with:

```md
# Acceptance Criteria (v2.0)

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
      - Learner is blocked from /admin/'* and redirected to /login or shown Forbidden.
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
      - All /admin/'* APIs require ADMIN.
      - All learner-facing APIs require authenticated user.
- [ ] Storage & privacy:
      - Audio is stored in a private bucket.
      - The app uses pre-signed URLs for PUT/GET.
      - No unauthenticated direct access to audio or transcripts.
- [ ] Local dev stack:
      - docker-compose starts api, web (optional), worker, redis, postgres, minio.
      - /health endpoint for API returns {"status":"ok"}.
