POST /runs/{id}/parts/{n}/upload-url
-> { "url": "https://s3...", "headers": { "Content-Type": "audio/wav" }, "key":"..." }

POST /runs/{id}/parts/{n}/submit
<- { "status":"queued", "attemptId":"..." }

GET /runs/{id}/result
<- {
  "parts": [
    {"n":1,"scores":{"fc":..., "lr":..., "gra":..., "prn":..., "overall":...}, "tips":["..."]}
  ],
  "updatedAt":"..."
}
