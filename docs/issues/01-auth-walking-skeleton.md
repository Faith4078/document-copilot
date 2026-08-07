# 01 — Walking skeleton: sign-in + protected shell

Status: ready-for-agent

## Parent

docs/PRD.md — Document Copilot MVP

## What to build

The first end-to-end slice through every layer, with no chat functionality yet: an analyst can sign in with their Driftwood email, land on a gated shell page, and sign out. This slice also stands up the shared scaffolding (backend settings module, frontend env module, base FastAPI app, base Vite app) that every later slice builds on.

End-to-end path: browser sign-in form → Neon Auth → session stored in the browser → an authenticated request from the frontend to a protected backend endpoint → backend verifies the bearer JWT against Neon’s JWKS → backend returns a response tied to the verified user. The chat shell itself remains available to guests.

Scope for this slice:

- Backend: settings/config module, Neon JWT verification dependencies, one protected "who am I" endpoint, and an optional-user boundary for public chat.
- Frontend: env validation module, Neon Auth client, sign-in/sign-up/sign-out UI, and a public shell that clearly distinguishes guest from saved conversations.
- Database: the `profiles` table only (one row per authenticated user), with its Alembic migration.
- Session persists across a browser reload without re-prompting for login.

No chat, no threads, no LLM, no retrieval in this slice.

## Acceptance criteria

- [ ] A researcher can sign up and sign in with email/password via Neon Auth.
- [ ] A signed-in session persists across a full browser reload.
- [ ] A researcher can sign out and continue in guest mode; saved history is hidden while guest chat still works.
- [ ] A request to the protected backend endpoint without a valid bearer token is rejected (401).
- [ ] A request to the protected backend endpoint with a valid token returns data tied to that specific verified user.
- [ ] `profiles` table exists via a reviewed Alembic migration.
- [ ] Backend fast test suite covers: valid token accepted, expired/invalid token rejected, missing token rejected.
- [ ] `pnpm tsc --noEmit` and `pnpm lint` pass on the frontend; no `import.meta.env` reads outside the env module; no `os.getenv`/`load_dotenv` outside the backend settings module.

## Blocked by

None — can start immediately.
