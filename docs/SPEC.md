# BandSmith — SPEC (v1.2, canonical)

## Scope (MVP, must-have)
- BandSmith application for IELTS Speaking Parts 1–3.
- Scores returned: Fluency & Coherence, Lexical Resource, Grammar Range & Accuracy, Pronunciation, plus overall.
- Async evaluation; direct-to-storage (S3) uploads with pre-signed URLs.
- Learner self-registration via UI; admin accounts are created by staff (e.g. via Django admin or management commands).

## Architecture (non-negotiable)
- Frontend: Next.js
- Backend: Django + DRF
- DB: PostgreSQL
- Storage: S3 (private; pre-signed PUT/GET)
- Async: Celery + Redis
- Auth: JWT
- **RBAC:** Roles = `ADMIN` | `LEARNER`. JWT includes `role` claim. Admin-only pages/APIs guarded server- and client-side.

## Anti-goals (keep out of MVP)
- No realtime streaming stack.
- No full speech-to-text pipeline.
- No vendor lock-in: evaluation via model-agnostic adapter.

## UX constraints
- **Login & Routing:** After successful login:
  - `ADMIN` → `/admin/banks` (admin home)
  - `LEARNER` → `/runner/p1` (runner home)
  - Unauthorized access to admin routes redirects to `/login`.
- Part 1 & 3: record → stop → upload → **next question appears within ~1s** (scoring continues in background).
- Part 2: one cue card (2–4 min), evaluated asynchronously.

## Data model (high-level)
- User (`role: ADMIN|LEARNER`), Run, PartAttempt, EvaluationResult.
