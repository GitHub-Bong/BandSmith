Context: We must be able to swap evaluators.
Decision: Single adapter interface `responses_api.score(audio_url)` → standardized scores/tips JSON.
Status: Accepted.
Consequence: Provider SDKs live only in infra/adapters; domain code is vendor-agnostic.
