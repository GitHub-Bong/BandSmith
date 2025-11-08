# BandSmith — Engineering SPEC (MVP Guardrails)

## Scope (must-have)
- IELTS Speaking runner for Parts 1–3:
  - P1/P3: one question → record → press Stop → upload → next question ≤ 1s after upload
  - P2: single cue card (3–4 bullets), 2–4 min clip, async evaluation (≤ 5 min typical)
- Scores returned for F&C, LR, GRA, Pronunciation + one overall band; short, actionable tips.
- Admin can curate topics + three banks (P1 questions, P2 cue cards, P3 follow-ups) with validators: schema, taboo filter, near-duplicate embeddings.
- Model-agnostic Responses API; **no realtime stack** and **no full STT** in MVP.

## Architecture (must keep)
- Frontend: Next.js
- Backend: Django + DRF
- DB: PostgreSQL
- Storage: S3 (pre-signed upload + time-limited playback)
- Async: Celery + Redis (retries, backoff)
- Security: JWT, private buckets
