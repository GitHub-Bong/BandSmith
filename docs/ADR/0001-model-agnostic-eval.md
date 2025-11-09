Context: We must be able to swap evaluators.
Decision: A single `responses_api.score(audio_url)` interface returns standardized scores/tips.
Status: Accepted.
Consequences: No vendor SDKs leak into domain code; only adapter layer knows provider details.
