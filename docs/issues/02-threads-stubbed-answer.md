# 02 — Threads & message history (stubbed answer)

Status: ready-for-agent

## Parent

docs/PRD.md — Document Copilot MVP

## What to build

The second slice proves the full chat plumbing — thread creation, message persistence, and streaming — end-to-end, before real retrieval or the LLM agent exist. The assistant "answer" in this slice is a deterministic stub (e.g. echoes or a canned response), not a grounded one; the point is to validate the request/streaming/persistence path so the next slice can drop a real orchestrator in without also debugging plumbing.

End-to-end path: analyst opens the shell → creates a new thread → sends a message → backend persists the user message, runs a stubbed answer generator in place of the real orchestrator, streams the stub response back in AI-SDK-compatible message parts, persists the assistant message → frontend renders both messages in order → analyst can see the thread in a thread list and reopen it later with history intact.

Scope for this slice:

- Database: `chat_threads` and `chat_messages` tables with Alembic migrations, both scoped to the owning user.
- Backend: endpoints to create a thread, list a user's own threads, fetch a thread's message history, and a chat-streaming endpoint that persists the user message, invokes a stub answer generator, streams the response, and persists the assistant message. Authorization check that a user can only read/write their own threads (403 on cross-user access).
- Frontend: thread sidebar listing the signed-in user's threads, "new thread" action, message view rendering user/assistant messages in order, wired to the streaming endpoint.

The stub answer generator is a placeholder module with an interface shaped so Slice 4 can replace it with the real orchestrator without changing the endpoint contract.

## Acceptance criteria

- [ ] An analyst can create a new thread and see it appear in their thread list.
- [ ] An analyst can send a message and see a streamed stub response appear incrementally, not all at once.
- [ ] Both the user message and the stub assistant message are persisted and appear in order on reload.
- [ ] An analyst can see a list of their own past threads and reopen one to see its full message history.
- [ ] A user cannot read or post to another user's thread (403).
- [ ] Backend fast test suite covers: thread creation, message persistence order, cross-user thread access denial.
- [ ] Frontend manually verified in the browser: create thread → send message → see streamed response → reload → history intact.

## Blocked by

- Slice 01 (auth walking skeleton) — needs the verified-user dependency and shell to attach threads to.
