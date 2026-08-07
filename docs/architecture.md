# Document Copilot architecture

## Purpose

Document Copilot answers questions against a curated SEC filing corpus. It combines semantic and full-text retrieval, asks Gemini for a typed grounded answer, validates every citation against retrieved passages, and streams the result to a React client.

## System boundaries

```text
React SPA ── Neon Auth ── JWT
    │
    ├── guest POST /chat ─────────────┐
    └── authenticated /threads/* ─────┤
                                      ▼
                              FastAPI orchestrator
                               │      │       │
                               │      │       └── Gemini
                               │      └── grounding validator
                               └── Neon Postgres
                                   ├── app chat/history tables
                                   ├── document/chunk tables
                                   ├── pgvector + full-text indexes
                                   └── neon_auth schema (managed by Neon)
```

Neon is the system of record for both application data and authentication. The browser never receives a database connection string and never calls Gemini directly.

## Identity and persistence

Neon Auth is Better Auth–based and issues a signed JWT for an authenticated session. The frontend gets that JWT through the SDK's dedicated token accessor (not the opaque session token) and the shared HTTP client adds it as a bearer token. FastAPI verifies the signature, expiry, issuer, audience, and required identity claims against the branch JWKS.

There are two explicit chat modes:

- Authenticated: `/threads`, `/threads/{id}/messages`, and `/threads/{id}/chat` are protected. Every query enforces thread ownership. User messages, assistant messages, citations, and thread titles persist in Neon and are restored on future visits. Users can rename or permanently delete their own threads from the conversation sidebar.
- Guest: `/chat` is public and rate-limited per client. The client sends at most the latest 20 local messages under a total history-size limit so Gemini can understand follow-up questions without exposing an unbounded model-cost surface. The backend retrieves and answers normally but performs no chat write. Closing or refreshing the browser discards guest history.

Authentication controls persistence, not access to answers. A guest receives the same retrieval, grounding, safety, and citation behavior as a signed-in user.

## Conversation memory

Conversation memory is scoped to one thread. For authenticated threads the backend loads ordered messages from Neon. For guests the browser supplies recent ordered messages from the current in-memory conversation. The orchestrator:

1. Adds recent user turns to the retrieval query so references such as “that year” or “the second company” retrieve useful passages.
2. Supplies the conversation history to the Gemini agent with the current question and retrieved passages.
3. Still requires all factual claims to be supported by the current retrieved passages; history is context, not evidence.

Cross-thread memory is intentionally excluded so unrelated research does not contaminate the current answer.

## Backend modules

- `app/auth/dependencies.py`: cached Neon JWKS lookup, JWT verification, optional-user and required-user dependencies.
- `app/api/chat.py`: guest and authenticated streaming HTTP contracts.
- `app/chat/service.py`: thread ownership, persistence, shared answer orchestration, and history handling.
- `app/retrieval/`: Gemini embeddings, vector search, full-text search, and reciprocal-rank fusion.
- `app/assistant/agent.py`: PydanticAI Gemini agent with a typed grounded answer.
- `app/grounding/validator.py`: citation and refusal enforcement.
- `app/database/`: SQLAlchemy models, request sessions, and profile mapping.
- `ingest/`: normalized filing chunking, Gemini embeddings, and idempotent Neon writes.

The `profiles.id` remains an application UUID. `profile_id_for_subject` deterministically maps Neon Auth’s string subject to that UUID, so the chat schema does not depend on the auth provider’s identifier format.

## Frontend modules and layout

- `src/lib/auth.ts`: one Neon Auth client.
- `src/hooks/useSession.ts`: reactive session/user state.
- `src/lib/http.ts`: native fetch wrapper and optional bearer-token injection.
- `src/lib/api.ts`: guest and persisted chat APIs plus NDJSON stream parsing.
- `src/pages/ShellPage.tsx`: mode-aware chat state, responsive Copilot workspace, and floating composer.
- `src/components/ThreadSidebar.tsx`: collapsible desktop rail and mobile drawer. Saved history is visible only when authenticated.
- `src/pages/SignInPage.tsx`: Neon email/password sign-in and sign-up.

Sonner is used for transient action feedback and failures. The application shell renders immediately in guest mode while Neon Auth restores a session in the background. The NDJSON stream opens with research status, validates the complete grounded answer, and then sends that safe answer in small text deltas before its citations. This preserves incremental chat feedback without exposing partial, unvalidated model claims. Guest-mode disclosure and citations remain visible in the page rather than being duplicated as toasts.

## Data model

- `profiles`: application identity mapped from a verified Neon Auth subject.
- `chat_threads`: authenticated user ownership and titles.
- `chat_messages`: ordered user/assistant turns.
- `message_citations`: immutable citation snapshots linked to assistant messages.
- `source_documents`: filing metadata, source content, and embedding-provider metadata.
- `document_chunks`: text, Gemini vectors, generated search vectors, offsets, and section/page metadata.

Guest data has no table by design.

## Configuration

Frontend:

- `VITE_API_BASE_URL`
- `VITE_NEON_AUTH_URL`

Backend:

- `DATABASE_URL_POOLED` (FastAPI runtime)
- `DATABASE_URL_UNPOOLED` (Alembic migrations)
- `NEON_AUTH_JWKS_URL`
- `NEON_AUTH_ISSUER`
- `GEMINI_API_KEY`
- `GEMINI_CHAT_MODEL`
- `GEMINI_EMBEDDING_MODEL`
- `GEMINI_EMBEDDING_DIMENSIONS`
- `RETRIEVAL_MAX_COSINE_DISTANCE`
- `GUEST_REQUESTS_PER_MINUTE`
- `ALLOWED_ORIGINS`
- optional `ALLOWED_EMAIL_DOMAIN`

All schema changes go through reviewed Alembic migrations. Neon owns the `neon_auth` schema; application migrations must not modify it.
