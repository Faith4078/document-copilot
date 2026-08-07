import uuid
import asyncio
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from app.database.models import DocumentChunk, SourceDocument
from app.retrieval.retriever import HybridRetriever, reciprocal_rank_fusion


def test_reciprocal_rank_fusion_rewards_results_found_by_both_searches() -> None:
    shared, semantic_only, lexical_only = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    result = reciprocal_rank_fusion([[semantic_only, shared], [lexical_only, shared]])
    assert result[0] == shared
    assert set(result) == {shared, semantic_only, lexical_only}


def test_reciprocal_rank_fusion_is_stable_for_equal_scores() -> None:
    first, second = uuid.uuid4(), uuid.uuid4()
    assert reciprocal_rank_fusion([[first, second]], limit=2) == [first, second]


def test_hybrid_retriever_runs_both_rankings_and_returns_neighbor_context() -> None:
    document = SourceDocument(
        id=uuid.uuid4(), ticker="MSFT", company="Microsoft", filing_type="10-K",
        filing_date=date(2025, 7, 30), fiscal_year=2025, accession_number="test",
        source_url="https://sec.gov/test", normalized_markdown="text",
    )
    first = DocumentChunk(
        id=uuid.uuid4(), document_id=document.id, chunk_index=3, content="Cloud revenue grew.",
        embedding=[0.0] * 1536, token_count=3, page_number=1, section="MD&A",
        start_offset=0, end_offset=19, metadata_json={}, document=document,
    )
    neighbor = DocumentChunk(
        id=uuid.uuid4(), document_id=document.id, chunk_index=2, content="Prior context.",
        embedding=[0.0] * 1536, token_count=2, page_number=1, section="MD&A",
        start_offset=0, end_offset=14, metadata_json={}, document=document,
    )
    session = MagicMock()
    session.scalars = AsyncMock(side_effect=[[first.id], [first.id], [first], [neighbor]])
    gemini = MagicMock()
    gemini.aio.models.embed_content = AsyncMock(
        return_value=SimpleNamespace(embeddings=[SimpleNamespace(values=[0.1] * 1536)])
    )

    passages = asyncio.run(HybridRetriever(session, gemini).retrieve("cloud revenue"))

    assert [passage.chunk_id for passage in passages] == [neighbor.id, first.id]
    assert session.scalars.await_count == 4
