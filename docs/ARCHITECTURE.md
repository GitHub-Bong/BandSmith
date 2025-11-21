# Architecture (v1.1)

Components:
- Next.js app (runner + admin)
- DRF services: Auth, Runs/Parts, Upload signer, Submit, Results
- Celery worker: evaluation queue
- Postgres: Users, Runs, PartAttempts, EvaluationResults
- S3-compatible storage (MinIO in dev): private bucket

Auth & RBAC:
- JWT issued at /auth/login includes `role` claim.
- FE: AuthContext + ProtectedRoute + RoleGuard.
  - ADMIN-only routes: /admin/*
  - LEARNER default: /runner/p1
- BE: permission classes enforce ADMIN for /admin/* APIs; other APIs require authenticated user.

Sequence:
Runner → /upload-url → PUT Blob → /submit → Celery(score) → Responses API adapter → DB → Runner polls /result
 