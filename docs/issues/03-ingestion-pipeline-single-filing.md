# 03 — Ingestion pipeline (single filing)

Status: ready-for-agent

## Parent

docs/PRD.md — Document Copilot MVP

## What to build

An offline, script-driven pipeline that takes one SEC 10-K filing and makes it queryable: download the filing, normalize it to Markdown, chunk it while preserving page/section metadata, embed each chunk, and write the source document and chunks to the corpus tables. This is engineer-facing, not analyst-facing — verified by running the script and inspecting the resulting rows, not through the UI.

End-to-end path: engineer runs the ingestion script against one filing (the sample downloader in `data/download.py` already fetches raw filings) → pipeline normalizes the filing to Markdown → chunks it, recording page/section/offset metadata per chunk → calls the embeddings API for each chunk → writes one `source_documents` row and its `document_chunks` rows.

Scope for this slice:

- Database: `source_documents` and `document_chunks` tables with Alembic migrations, including explicit migration operations for the `vector` extension, the embedding column, a generated `tsvector` column for full-text search, and the associated HNSW/GIN indexes.
- Ingestion pipeline: normalize → chunk (with page/section metadata + token count) → embed → write, callable as a script for one filing at a time.
- Idempotency: re-running ingestion for a filing already in the corpus does not create duplicate rows or require manual cleanup.

Out of scope for this slice: running ingestion across the full pilot corpus (that's Slice 06) and any retrieval/search logic against these tables (that's Slice 04).

## Acceptance criteria

- [ ] Running the pipeline against one sample 10-K produces exactly one `source_documents` row with normalized Markdown and filing metadata (ticker, company, filing type, date, year, accession number).
- [ ] The same run produces `document_chunks` rows with chunk text, embedding, generated `tsvector`, token count, and page/section metadata populated.
- [ ] Re-running the pipeline for the same filing does not duplicate rows.
- [ ] `vector` extension, HNSW index, and GIN index exist via reviewed Alembic migrations.
- [ ] Backend fast test suite covers normalization and chunking logic against a seeded/test database, with only the embeddings API call stubbed.
- [ ] An integration-marked test (excluded from the fast suite) exercises the pipeline against a live embeddings call for at least one filing.

## Blocked by

- Slice 01 (auth walking skeleton) — for the shared config/Alembic scaffold this pipeline builds on.
