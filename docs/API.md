# API Contracts (v1.2)

## Auth
POST /auth/login
-> { "username":"...", "password":"..." }
<- { "token":"<jwt>", "role":"ADMIN|LEARNER", "user":{"id":"...", "username":"..."} }

Notes:
- Registration ALWAYS creates a LEARNER account.
- ADMIN users are created via internal tools (Django admin/CLI), not via this endpoint.

GET /auth/me            # optional but recommended
<- { "user":{"id":"...","username":"...","role":"ADMIN|LEARNER"} }

## Runs
POST /runs
<- { "runId":"..." }

POST /runs/{id}/parts/{n}/upload-url
<- { "url":"https://s3...", "headers":{ "Content-Type":"audio/wav" }, "key":"u/{userId}/r/{runId}/p/{n}.wav" }

POST /runs/{id}/parts/{n}/submit
-> { "key":"..." }
<- { "status":"queued", "attemptId":"..." }

GET /runs/{id}/result
<- {
  "parts":[
    {"n":1,"scores":{"fc":7.0,"lr":6.5,"gra":6.0,"prn":6.5,"overall":6.5},"tips":["..."]}
  ],
  "updatedAt":"ISO8601"
}

## Admin (requires ADMIN)
GET   /admin/banks
POST  /admin/banks
GET   /admin/banks/{id}
PUT   /admin/banks/{id}
POST  /admin/banks/{id}/publish   # DRAFT → APPROVED
# All non-ADMIN calls → 403
