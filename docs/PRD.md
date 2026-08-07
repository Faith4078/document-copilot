# PRD — Document Copilot MVP

Status: ready-for-agent

## Problem Statement

Driftwood Capital analysts each cover ~15 US public companies and are paid for original, differentiated research — but roughly half of every analyst-week goes to source-document intake instead: opening 10-Ks and 10-Qs, scanning for risk factors, MD&A, and segment disclosures, copy-pasting passages, and diffing year-over-year language by hand. This work is repetitive across analysts (many analysts read the same company's filing every filing season), it's a hard bottleneck that doesn't improve by hiring more analysts, and it delays the moment an analyst can start producing the one-page thesis a portfolio manager actually pays for.

Because Driftwood's entire franchise rests on being right, analysts can't shortcut this intake by trusting an ungrounded summary — a confident but wrong answer is worse than no answer at all. They need a way to query filings in plain English and get an answer they can act on without re-reading the source themselves, which today doesn't exist.

## Solution

Document Copilot is a chat application where a researcher asks a plain-English question about any filing in the curated SEC corpus and receives a streamed, grounded answer. Every factual claim is cited to a specific filing and page/section, and every citation is backed by a retrieved passage. Guests can use the complete research flow without creating an account; their conversation remains in browser memory only. Neon-authenticated users can return to their saved, private conversations.

The MVP pilot corpus is 10-K filings for Apple, Amazon, Alphabet, Microsoft, and NVIDIA, fiscal years 2021–2025, sourced from SEC EDGAR. The broader constraint (10-Ks and 10-Qs for the S&P 500, 2020–2025) is the target end state for the ingestion pipeline, not a requirement of this PRD — see Out of Scope.

## User Stories

**Authentication & access**

1. As a researcher, I want to use the copilot immediately as a guest, so that authentication is not a barrier to getting an answer.
2. As an authenticated researcher, I want my Neon Auth session and chat history to persist across browser reloads.
3. As a Driftwood analyst, I want to sign out, so that I can secure my session on a shared machine.
4. As a Driftwood analyst, I want to be blocked from viewing another analyst's conversation threads, so that my research process stays private until I choose to share it.

**Asking questions and getting grounded answers**

5. As a Driftwood analyst, I want to ask a question about a filing in plain English, so that I don't have to manually search the document myself.
6. As a Driftwood analyst, I want immediate research-progress feedback and the answer to appear as soon as grounding validation succeeds, so that I am never left waiting without weakening the citation guarantee.
7. As a Driftwood analyst, I want every factual claim in the answer to carry a citation to the specific filing and page or section, so that I can trace the claim back to its source.
8. As a Driftwood analyst, I want to view the underlying source passage behind a citation in one click, so that I can verify the claim without leaving the chat.
9. As a Driftwood analyst, I want the assistant to tell me explicitly when the corpus doesn't contain enough evidence to answer my question, so that I never mistake silence or a hedge for a real answer.
10. As a Driftwood analyst, I want the assistant to refuse to infer causal claims the filings don't support (e.g. "did generative AI improve margins?"), so that I'm not misled into treating speculation as sourced fact.
11. As a Driftwood analyst, I want the assistant to never fabricate a citation, so that every source I'm pointed to is real and checkable.

**Multi-document and multi-year analysis**

12. As a Driftwood analyst, I want to ask about how a single company's revenue mix changed across multiple fiscal years' 10-Ks, so that I can identify which product or segment drove a mix shift without reading every filing myself.
13. As a Driftwood analyst, I want to compare a business segment's operating income and margin against other segments across years, so that I can see whether one segment is subsidizing another.
14. As a Driftwood analyst, I want to ask how a company described demand drivers, customer concentration, or supply constraints for a specific business line across several fiscal years, so that I can track how management's narrative evolved.
15. As a Driftwood analyst, I want to ask what changed in how a company describes a strategic initiative (e.g. cloud capacity, AI infrastructure) across consecutive filings, so that I can spot shifts in tone or emphasis without diffing the documents by hand.
16. As a Driftwood analyst, I want to compare revenue trends across a company's disclosed reporting segments over multiple years, so that I can see which segments are growing or shrinking relative to each other.
17. As a Driftwood analyst, I want to ask which risk factors were added, removed, or materially reworded across companies and years, so that I can flag emerging risks (AI, export controls, supply chain, regulation) before they become consensus.
18. As a Driftwood analyst, I want to ask about supplier concentration or manufacturing dependence for a company and whether the filing language became more or less urgent over time, so that I can gauge whether a known risk is intensifying.
19. As a Driftwood analyst, I want to compare capital expenditure and purchase-commitment disclosures across multiple companies, so that I can gauge the scale and timing of an industry-wide investment cycle.
20. As a Driftwood analyst, I want a summary of a company's geographic revenue exposure from its latest filing plus any year-over-year change, so that I can assess concentration risk quickly.
21. As a Driftwood analyst, I want to ask a question that spans multiple companies in the corpus in a single query, so that I can do cross-company comparisons without running separate searches per company.

**Conversation management**

22. As a Driftwood analyst, I want to have a multi-turn conversation where follow-up questions use prior context, so that I can drill into an answer without repeating context every time.
23. As a Driftwood analyst, I want to start a new conversation thread, so that I can keep unrelated research questions separated.
24. As a Driftwood analyst, I want to see a list of my past conversation threads, so that I can return to earlier research without re-asking the same questions.
25. As a Driftwood analyst, I want to reopen a past thread and see the full message history with its original citations intact, so that I can trust a past answer without re-verifying it from scratch.

**Trust, errors, and edge cases**

26. As a Driftwood analyst, I want to see a clear error message if the assistant can't reach the corpus or the LLM, so that I know to retry rather than assume the corpus lacks the answer.
27. As a Driftwood analyst, I want a clear message if my session has expired, so that I know to sign in again rather than think the app is broken.
28. As a Driftwood analyst, I want assurance that the assistant only draws on Driftwood's curated SEC filing corpus and never on general web knowledge or news, so that every answer stays inside the firm's trusted source set.
29. As a Driftwood analyst, I want the assistant to never offer a trade recommendation or stock pick, so that the tool stays within Driftwood's research (not advisory) mandate.

**Corpus and ingestion (internal/operational)**

30. As a Driftwood engineer, I want to run an ingestion pipeline that downloads a filing, normalizes it to Markdown, chunks it, embeds it, and writes it to the corpus, so that new filings become queryable without manual data entry.
31. As a Driftwood engineer, I want ingestion to record page/section metadata per chunk, so that citations can point analysts to a specific location in the source filing, not just the document as a whole.
32. As a Driftwood engineer, I want to re-run ingestion idempotently for a filing that's already in the corpus, so that fixing an ingestion bug doesn't require a manual cleanup pass.

**Outcome**

33. As a Driftwood analyst in the pilot group, I want the intake work I used to do by hand to be materially faster through the assistant, so that I save at least a few hours a week that I can redirect to original analysis.

## Implementation Decisions

This PRD builds against the target architecture already specified in the architecture document (`docs/architecture.md`) and the repo's stack lock (`AGENTS.md`, `backend/AGENTS.md`, `frontend/AGENTS.md`). Below are the decisions specific to this build; anything not restated here defers to that architecture document.

**Test seam.** The primary seam for the live chat path is the chat orchestrator — the module that coordinates one chat turn end-to-end (retrieval → agent run → grounding validation → persistence). Tests exercise this seam with the LLM call stubbed deterministically (PydanticAI's test/function model support) while retrieval runs against a real, seeded test database. This means the trust contract — retrieval finds the right chunks, the agent cites only what was retrieved, grounding rejects uncited claims — is verified as observable behavior at one boundary, not scattered across mocks of every internal collaborator. Ingestion (download → normalize → chunk → embed → write) is a separate offline pipeline invoked by script rather than by a live request, so it gets its own seam: tests exercise the full ingestion pipeline for a single filing against a seeded/test database, stubbing only the embeddings API call.

**Agent boundary and typed output.** The assistant is a PydanticAI agent with explicit, injected dependencies (authenticated user, thread id, a retriever, a grounding validator) rather than reaching into globals. Its output is a typed answer shape rather than free text the backend has to parse:

```python
class GroundedAnswer(BaseModel):
    answer: str
    citations: list[Citation]
    cited_passages: list[SourcePassage]
```

(This shape is carried over from the architecture document's design, not newly prototyped here — it's restated because it's the contract the orchestrator and grounding validator are built against.) A citation is only valid if it maps to a chunk that was actually retrieved for that request; the agent has no path to cite a document it wasn't given.

**Retrieval.** Hybrid retrieval: embed the query, run a semantic `pgvector` search and a Postgres full-text search over document chunks independently, fuse the two ranked lists with Reciprocal Rank Fusion in application code, then fetch the selected chunks plus neighboring chunks for grounding context. Retrieval and grounding logic are independent of the PydanticAI agent so they're callable and testable without an LLM in the loop.

**Grounding enforcement.** Enforced as an architectural invariant, not a prompt preference: every answer has at least one citation unless it explicitly states the corpus lacks sufficient evidence; every citation maps to a retrieved passage; if citation validation fails, the backend returns a controlled failure rather than serving an unsupported answer.

**Data model.** Six Neon Postgres tables: `profiles` (one row per authenticated user), `chat_threads` (thread metadata/ownership), `chat_messages` (ordered user/assistant messages), `message_citations` (normalized citations linked to assistant messages), `source_documents` (filing metadata, source URL, normalized Markdown), `document_chunks` (chunk text, embedding, generated full-text search vector, token count, and filing metadata). Schema changes go through SQLAlchemy models with reviewed Alembic migrations; Postgres-specific vector and full-text features are explicit migration operations.

**Streaming contract.** The frontend never talks to Gemini or privileged data directly. Authenticated calls carry a Neon Auth JWT and thread id; guest calls carry only the current message and recent in-memory turns. The backend runs the same retrieval, grounding, and streaming pipeline for both. Only authenticated thread runs persist messages and citations.

**Auth model.** Neon Auth with email/password. FastAPI verifies bearer JWTs against Neon’s branch JWKS. Authentication is optional for answering and required for persisted thread endpoints; every persisted chat query enforces the verified user's ownership.

**Ingestion.** A standalone pipeline (not a user-facing feature) that downloads a filing from SEC EDGAR, normalizes it to Markdown (stored on the source document record so re-chunking never has to reach back into raw HTML), chunks it with page/section metadata preserved, embeds each chunk, and writes documents/chunks to the corpus tables. Re-running ingestion for a filing already in the corpus must be idempotent.

**Deployment.** Two Railway services (frontend static build and FastAPI/Uvicorn), with Neon providing Postgres and Auth. The backend stays stateless.

## Testing Decisions

A good test here verifies the trust contract as externally observable behavior — "given these retrieved passages, does the returned answer cite only what was retrieved, and does it refuse when evidence is thin" — not internal call counts or prompt string contents. Per the repo's backend conventions, mocking the LLM without also exercising grounding is explicitly called out as an anti-pattern, because the prompt/grounding contract *is* the product here.

- **Orchestrator tests** (primary seam): full chat-turn behavior with a stubbed/deterministic LLM response and a real seeded test database for retrieval. Cases include: answer with valid citations passes through; an ungrounded/uncited claim from the LLM is rejected before reaching the user; a query with no relevant chunks retrieved produces an explicit "not enough evidence" response rather than a fabricated one; multi-turn context is passed correctly on a follow-up turn.
- **Retrieval tests**: hybrid search returns semantically and lexically relevant chunks for known seeded queries; Reciprocal Rank Fusion produces stable, sensible ordering; neighboring-chunk fetch returns correct adjacent context.
- **Grounding validator tests**: citation-to-retrieved-passage mapping is enforced in isolation, independent of the LLM, including the failure path where the backend must return a controlled error rather than serve an ungrounded answer.
- **Ingestion tests**: for a single seeded filing, the pipeline produces the expected normalized Markdown, chunk boundaries, page/section metadata, and idempotent re-run behavior, with only the embeddings API call stubbed.
- **Auth dependency tests**: valid/expired/missing bearer tokens are accepted/rejected correctly at the FastAPI boundary, and cross-user thread access is denied.

Fast suite stays free of network and live-DB dependencies per `backend/AGENTS.md`; anything needing a live database or live Gemini call is marked integration and excluded from the default run. Prior art for structure: tests live alongside the module they exercise, matching the existing repo convention.

No frontend test suite. Per `frontend/AGENTS.md`, frontend correctness is verified manually in the browser plus `pnpm tsc --noEmit` and `pnpm lint` — do not introduce vitest, Playwright, or Cypress for this feature.

## Out of Scope

- Trading recommendations, stock picks, or any output framed as investment advice.
- External data sources: no news, no social data, no alternative data — the corpus is SEC filings only.
- Any generated analysis not grounded in a retrieved passage.
- Multi-tenant support. This is Driftwood-internal only; no client-facing surface.
- Billing, plans, or paywalls.
- Mobile app.
- SSO or non-email auth providers.
- Expanding the pilot corpus beyond the sample five companies' 10-Ks (FY2021–2025). Full S&P 500 coverage and 10-Q ingestion (2020–2025) is the architecture's stated target state but is not required for this PRD's pilot.
- Thread renaming, deletion, sharing, or export.
- Any usage analytics/telemetry dashboard — the pilot's success measure (≥3 hours/analyst/week saved) is a qualitative self-report from the 5-analyst pilot group, not an instrumented metric.
- An admin UI for ingestion. Ingestion is script-driven for the MVP.
- Frontend automated tests of any kind.

## Further Notes

- Definition of done: the 5-senior-analyst pilot group uses the tool for a week; if they report ≥3 hours/analyst/week saved on intake work, Driftwood rolls it out firm-wide. This PRD covers building the tool to pilot-readiness, not the rollout decision itself.
- `docs/architecture.md` is the authoritative architecture reference for module boundaries, guest/authenticated request flow, and memory behavior.
- The stack is locked per `AGENTS.md` (FastAPI, Vite/React/TS, Neon Postgres + Auth + pgvector + full-text, SQLAlchemy/Alembic, Railway, Gemini).
- A wrong-but-confident answer is treated as a worse failure mode than a refusal — when in doubt during implementation, bias toward the assistant declining to answer over relaxing the grounding/citation invariants.
