# Acceptance Criteria (v1.2)

##A0. RBAC & Login
- [ ] Learner registration:
      - POST /auth/register creates a LEARNER user and returns {token, role, user} on success.
      - FE /register page:
          - Shows username, password, confirmPassword.
          - On success, either auto-logs in OR redirects to /login with a success message.
      - Users created via /auth/register always have role=LEARNER (cannot self-create ADMIN).


## A1. Direct Upload E2E
- [ ] Backend issues pre-signed PUT with key: {userId}/{runId}/{part}.wav
- [ ] Client uploads Blob via PUT (content-type validated, max size enforced)
- [ ] On success, client calls /submit; server enqueues Celery task
- [ ] Unit tests for signer + controller; happy-path Cypress test in FE

## A2. Evaluation Worker
- [ ] Celery task downloads object via time-limited URL
- [ ] Calls Responses API adapter; persists 5 subscores + overall + tips
- [ ] Retries with exponential backoff and jitter; correlates logs by runId
