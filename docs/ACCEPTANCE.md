# Acceptance Criteria (v1.2)

## A0. RBAC, Login & Registration
- [ ] POST /auth/login returns { token, role } with role ∈ {ADMIN, LEARNER}, and user info.
- [ ] JWT contains `role` claim; /auth/me echoes role.
- [ ] FE:
      - Admin login → /admin/banks.
      - Learner login → /runner/p1.
      - Learner is blocked from /admin/* and redirected (or shown Forbidden).
- [ ] Learner registration:
      - POST /auth/register creates a LEARNER user and returns {token, role, user}.
      - /register page: username, password, confirmPassword.
      - On success, auto-log in LEARNER and redirect to /runner/p1 (or as you decided).

## A1. Direct Upload E2E
- [ ] Backend issues pre-signed PUT with key: {userId}/{runId}/{part}.wav
- [ ] Client uploads Blob via PUT (content-type validated, max size enforced)
- [ ] On success, client calls /submit; server enqueues Celery task
- [ ] Unit tests for signer + controller; happy-path Cypress test in FE

## A2. Evaluation Worker
- [ ] Celery task downloads object via time-limited URL
- [ ] Calls Responses API adapter; persists 5 subscores + overall + tips
- [ ] Retries with exponential backoff and jitter; correlates logs by runId

## A3. Runner P1 Vertical Slice
- [ ] UI: single question view, Record/Stop, status (Recording/Uploading/Queued)
- [ ] Next question within ~1s after submit
- [ ] Retry on upload fail; no page reload

## A4. Admin Banks (P1 for MVP)
- [ ] CRUD Topic + BankItem(P1) with validations
- [ ] Publish DRAFT→APPROVED; runner uses APPROVED

## A5. Security & Ops
- [ ] JWT-protected APIs; private bucket; presigned GET for playback
- [ ] docker-compose local stack (api, web, worker, redis, pg, minio)
- [ ] Health endpoints (api, worker)