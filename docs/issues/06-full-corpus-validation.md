# 06 — Full pilot corpus + cross-company/multi-year query validation

Status: ready-for-agent

## Parent

docs/PRD.md — Document Copilot MVP

## What to build

Run the Slice 03 ingestion pipeline across the full MVP pilot corpus — 10-K filings for Apple, Amazon, Alphabet, Microsoft, and NVIDIA, fiscal years 2021–2025 (25 filings) — then validate the Slice 04/05 pipeline against the shapes of question the pilot analysts will actually ask, tuning retrieval (chunking, top-k, RRF weighting) as needed.

This is a data-completeness and quality slice, not a new integration layer: no new schema or endpoints, just corpus scale-up plus a validation pass against representative queries covering:

- revenue-mix trend across years for one company (which category drove a mix shift)
- segment operating income/margin comparison across a company's segments and years
- descriptive-language tracking for a business line across years (demand drivers, customer concentration, supply constraints)
- narrative-change detection across consecutive filings for a strategic initiative
- revenue trend comparison across a company's reporting segments
- risk-factor addition/removal/rewording across companies and years
- supplier-concentration/manufacturing-dependence language and urgency change over time
- capital-expenditure and purchase-commitment comparison across multiple companies
- geographic revenue exposure summary plus year-over-year change
- a single query spanning multiple companies in the corpus

## Acceptance criteria

- [ ] All 25 filings (5 companies × FY2021–2025) are ingested with `source_documents` and `document_chunks` rows, idempotently re-runnable.
- [ ] For each of the 10 representative query shapes above, a scripted example question against the real corpus returns a grounded, cited answer that a reviewer confirms is accurate against the source filing (not just "an answer was returned").
- [ ] At least one cross-company query (spanning ≥2 companies in a single question) returns citations drawn from multiple companies' filings correctly attributed.
- [ ] At least one query intentionally designed to require inference beyond the filings (e.g. a causal claim about AI improving margins) is confirmed to trigger the refusal/insufficient-evidence path rather than a fabricated answer.
- [ ] Any retrieval tuning (chunk size, top-k, RRF weighting) made during this pass is captured as a decision in the retrieval module, not left as untracked trial-and-error.
- [ ] The 10 validation queries and their expected grounded-answer shape are captured as a durable eval fixture (e.g. a test or fixture file) so regressions in retrieval/grounding quality are caught going forward.

## Blocked by

- Slice 03 (ingestion pipeline) — this slice runs it at full corpus scale.
- Slice 04 (grounded answer with citations) — this slice validates that pipeline's output quality.
