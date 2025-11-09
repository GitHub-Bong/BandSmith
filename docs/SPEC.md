# Project SPEC (MVP Guardrails)

## Scope (Must-have)
- IELTS Speaking Parts 1–3 runner.
- Scores: Fluency/Coherence, Lexical Resource, Grammar Range & Accuracy, Pronunciation, plus overall.
- Async evaluation; direct-to-storage uploads.

## Architecture (Non-negotiable)
- FE: Next.js  •  BE: Django + DRF  •  DB: Postgres
- Storage: S3 (pre-signed PUT)  •  Async: Celery + Redis
- Auth: JWT  •  Private buckets, time-limited playback URLs.

## Anti-goals (Out of scope for MVP)
- No realtime streaming, no full STT engine.
- No vendor-locked evaluator; Responses API must be swappable.

## UX Notes
- P1/P3: record → stop → upload → show next question within 1s (scoring continues in background).
- P2: single cue card (2–4 min), evaluated asynchronously.
