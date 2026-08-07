# 04 — Grounded answer with citations (core feature)

Status: ready-for-agent

## Parent

docs/PRD.md — Document Copilot MVP

## What to build

This is the core trust-critical slice: replace the stub answer generator from Slice 02 with a real chat orchestrator that retrieves from the real corpus, runs a typed PydanticAI agent, enforces the grounding/citation contract, and surfaces citations all the way to the UI.

End-to-end path: analyst asks a question in an existing thread → orchestrator embeds the query and runs hybrid retrieval (pgvector semantic search + Postgres full-text search over `document_chunks`, fused with Reciprocal Rank Fusion) → retrieved chunks (plus neighboring context) are passed to a PydanticAI agent as bounded context → the agent returns a typed `GroundedAnswer` (answer text, citations, cited passages) → a grounding validator rejects the run if any citation doesn't map to a retrieved chunk, or if the answer makes claims without a citation and doesn't explicitly say evidence is insufficient → backend streams the answer text followed by citation/source metadata → frontend renders the citations inline and lets the analyst click one to view the underlying passage → user message, assistant message, and normalized citation records are persisted.

Decision carried over from the architecture document (restated here as the contract this slice implements against):

```python
class GroundedAnswer(BaseModel):
    answer: str
    citations: list[Citation]
    cited_passages: list[SourcePassage]
```

Scope for this slice:

- Backend: retrieval module (semantic query, full-text query, RRF fusion, neighboring-chunk fetch), PydanticAI agent with injected dependencies (user, thread, retriever, grounding validator), grounding validator enforcing the citation invariants, orchestrator wiring these together in place of the Slice 02 stub, `message_citations` table + migration, streaming of citation metadata alongside text.
- Frontend: render citations attached to an assistant message, click-through to view the cited source passage (filing, page/section, excerpt), and a distinct rendering for the "not enough evidence in the corpus" refusal case.
- The assistant never offers trade recommendations or stock picks — enforced via the agent's instructions and spot-checked in tests.

## Acceptance criteria

- [ ] Asking a question answerable from an ingested filing returns a streamed answer with at least one citation per factual claim.
- [ ] Every returned citation maps to a chunk that was actually retrieved for that request; the agent cannot cite anything else.
- [ ] Asking a question the corpus has no evidence for returns an explicit "not enough evidence" response rather than a fabricated answer.
- [ ] If the agent's output fails grounding validation (uncited claim), the backend returns a controlled failure instead of serving the answer.
- [ ] The frontend renders citations inline and shows the underlying source passage (filing, page/section, excerpt) in one click.
- [ ] Reopening a past thread shows its assistant messages with their original citations intact.
- [ ] The assistant declines to give trading recommendations or stock picks when asked directly.
- [ ] Backend fast test suite (orchestrator-seam tests, LLM stubbed via PydanticAI test/function model, real seeded test DB for retrieval) covers: valid cited answer passes through; uncited claim is rejected; no-relevant-chunks case produces explicit refusal.
- [ ] Retrieval and grounding validator each have unit tests independent of the LLM.

## Blocked by

- Slice 02 (threads & message history) — needs the streaming/persistence pipeline this slice's orchestrator plugs into.
- Slice 03 (ingestion pipeline) — needs real ingested chunks to retrieve against.
