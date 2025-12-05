# API Contracts (v2.0)

This file defines **public HTTP contracts** between the frontend and backend.
Internal calls to Azure Pronunciation Assessment and GPT are not exposed as HTTP endpoints.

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
  KBArticle is edited by admins (no public JSON API required for MVP).
  Retrieval for evaluation is entirely internal (no FE endpoint).
  A future version may add:
    GET /admin/kb listing articles,
    POST /admin/kb to create new ones,
    guarded by ADMIN and not required for v2.0.\

