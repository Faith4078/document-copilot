# 07 — Error handling & failure UX

Status: ready-for-agent

## Parent

docs/PRD.md — Document Copilot MVP

## What to build

Give every expected failure mode a distinct, typed backend error and a clear, distinguishable frontend message, so an analyst never mistakes a system failure (expired session, unreachable LLM, retrieval failure, controlled grounding failure) for "the corpus doesn't have this."

Error classes surfaced by the backend:

- `401 Unauthorized` — expired or invalid Neon Auth token on a protected history endpoint.
- `403 Forbidden` — authenticated user tries to access another user's thread.
- `404 Not Found` — thread or source document does not exist.
- `422 Unprocessable Entity` — invalid request payload.
- `502 Bad Gateway` — upstream Gemini, Neon Auth JWKS, or database failure.
- `500 Internal Server Error` — unexpected backend failure.

The frontend's shared API client already distinguishes network/CORS failures from HTTP failures (per `frontend/AGENTS.md`); this slice wires each backend error class to a specific, human-readable UI treatment rather than one generic "something went wrong" toast, and specifically separates the Slice 04 grounding-failure/insufficient-evidence path (a controlled, expected outcome — not an error) from genuine system failures.

## Acceptance criteria

- [ ] An expired/invalid session produces a distinct UI message prompting re-sign-in, not a generic error.
- [ ] A simulated upstream Gemini/Neon failure (502) shows a "try again" message distinct from an auth failure.
- [ ] Attempting to access another user's thread (403) shows a distinct message from a not-found thread (404).
- [ ] An invalid request payload (422) is surfaced clearly during development/testing, not silently swallowed.
- [ ] The Slice 04 "not enough evidence in the corpus" response is visually and textually distinct from a genuine error state — an analyst can tell at a glance which one they're looking at.
- [ ] Backend fast test suite covers each error class being raised under its triggering condition.
- [ ] Frontend manually verified for each error class by triggering it (e.g. expiring a token, disconnecting the backend) and confirming the distinct message appears.

## Blocked by

- Slice 04 (grounded answer with citations) — needs the real failure paths (retrieval, LLM, grounding) to exist before they can be surfaced distinctly.
