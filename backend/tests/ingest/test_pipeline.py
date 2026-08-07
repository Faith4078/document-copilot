import asyncio
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from ingest.pipeline import FilingMetadata, chunk_markdown, ingest_filing, normalize_filing
from app.database.models import DocumentChunk, SourceDocument


def test_normalize_filing_removes_markup_and_collapses_whitespace() -> None:
    raw = "<html><h1>ITEM 1. Business</h1><p>Cloud   revenue grew.</p></html>"
    assert normalize_filing(raw) == "ITEM 1. Business\n\nCloud revenue grew."


def test_chunk_markdown_preserves_offsets_overlap_and_section() -> None:
    markdown = "ITEM 1. BUSINESS\n\n" + " ".join(f"word{index}" for index in range(20))
    chunks = chunk_markdown(markdown, max_words=10, overlap_words=2)
    assert len(chunks) == 3
    assert chunks[0].section == "ITEM 1. BUSINESS"
    assert chunks[0].content == markdown[chunks[0].start_offset:chunks[0].end_offset]
    assert chunks[0].content.split()[-2:] == chunks[1].content.split()[:2]


def test_page_break_markup_becomes_page_metadata() -> None:
    raw = '<p>First page</p><div style="page-break-after: always"></div><p>Second page details</p>'
    markdown = normalize_filing(raw)
    chunks = chunk_markdown(markdown, max_words=3, overlap_words=0)
    assert "<!-- page -->" in markdown
    assert chunks[-1].page_number == 2


def test_ingest_filing_embeds_and_persists_document_and_chunks() -> None:
    session = MagicMock()
    session.scalar = AsyncMock(return_value=None)
    session.flush = AsyncMock()
    session.commit = AsyncMock()
    added: list[object] = []
    session.add.side_effect = added.append
    gemini = MagicMock()
    gemini.aio.models.embed_content = AsyncMock(
        return_value=SimpleNamespace(embeddings=[SimpleNamespace(values=[0.1] * 1536)])
    )
    metadata = FilingMetadata(
        ticker="AAPL", company="Apple", filing_type="10-K", filing_date=date(2025, 9, 27),
        fiscal_year=2025, accession_number="000-test", source_url="https://sec.gov/test",
    )

    asyncio.run(ingest_filing(session, gemini, "<p>Short filing text.</p>", metadata))

    assert sum(isinstance(item, SourceDocument) for item in added) == 1
    assert sum(isinstance(item, DocumentChunk) for item in added) == 1
    gemini.aio.models.embed_content.assert_awaited_once()
    session.commit.assert_awaited_once()
