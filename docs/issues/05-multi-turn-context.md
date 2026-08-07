# 05 — Multi-turn conversation context

Status: ready-for-agent

## Parent

docs/PRD.md — Document Copilot MVP

## What to build

Extend the orchestrator built in Slice 04 so a follow-up question in an existing thread is answered with awareness of the prior turns in that thread, not just the latest message in isolation.

End-to-end path: analyst asks an initial question, gets a grounded answer, then asks a follow-up that only makes sense in light of the first turn (e.g. "and how did that change the year before?") → orchestrator includes prior thread messages as context for the agent run → retrieval and the agent's answer reflect that context → the follow-up answer is still fully grounded and cited under the same invariants as Slice 04.

This slice does not change the grounding/citation contract — it only changes what context the orchestrator hands the agent.

## Acceptance criteria

- [ ] A follow-up question in the same thread produces an answer that correctly uses context from the prior turn (verified with a concrete scripted example, e.g. asking about a company generically then a follow-up using "it"/"that year" without repeating the subject).
- [ ] The follow-up answer still carries citations and is still subject to the same grounding validation as a first-turn answer.
- [ ] Starting a new thread does not leak context from a different thread.
- [ ] Backend fast test suite covers: a two-turn scenario where the second turn's stubbed LLM call receives the expected prior-context input; a new-thread scenario confirming no cross-thread leakage.

## Blocked by

- Slice 04 (grounded answer with citations) — extends its orchestrator.
