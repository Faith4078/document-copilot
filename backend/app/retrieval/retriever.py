import uuid
from collections.abc import Sequence

from google import genai
from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.config import settings
from app.database.models import DocumentChunk, SourceDocument
from app.retrieval.embeddings import embed_query
from app.retrieval.types import SourcePassage


def reciprocal_rank_fusion(
    rankings: Sequence[Sequence[uuid.UUID]], *, limit: int = 8, rank_constant: int = 60
) -> list[uuid.UUID]:
    scores: dict[uuid.UUID, float] = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (rank_constant + rank)
    return sorted(scores, key=lambda chunk_id: scores[chunk_id], reverse=True)[:limit]


def _passage(chunk: DocumentChunk) -> SourcePassage:
    document = chunk.document
    return SourcePassage(
        chunk_id=chunk.id,
        document_id=document.id,
        ticker=document.ticker,
        company=document.company,
        filing_type=document.filing_type,
        filing_date=document.filing_date,
        fiscal_year=document.fiscal_year,
        source_url=document.source_url,
        page_number=chunk.page_number,
        section=chunk.section,
        content=chunk.content,
    )


class HybridRetriever:
    def __init__(self, session: AsyncSession, gemini: genai.Client, *, top_k: int = 8) -> None:
        self.session = session
        self.gemini = gemini
        self.top_k = top_k

    async def retrieve(self, query: str) -> list[SourcePassage]:
        query_embedding = await embed_query(self.gemini, query)
        candidate_limit = self.top_k * 3
        distance = DocumentChunk.embedding.cosine_distance(query_embedding)
        semantic = await self.session.scalars(
            select(DocumentChunk.id)
            .join(SourceDocument)
            .where(distance <= settings.retrieval_max_cosine_distance)
            .where(
                SourceDocument.embedding_model == settings.gemini_embedding_model,
                SourceDocument.embedding_dimensions == settings.gemini_embedding_dimensions,
            )
            .order_by(distance)
            .limit(candidate_limit)
        )
        query_ts = func.websearch_to_tsquery("english", query)
        lexical = await self.session.scalars(
            select(DocumentChunk.id)
            .where(DocumentChunk.search_vector.op("@@")(query_ts))
            .order_by(func.ts_rank_cd(DocumentChunk.search_vector, query_ts).desc())
            .limit(candidate_limit)
        )
        selected_ids = reciprocal_rank_fusion([list(semantic), list(lexical)], limit=self.top_k)
        if not selected_ids:
            return []
        chunks = await self._load_chunks(selected_ids)
        by_id = {chunk.id: chunk for chunk in chunks}
        ranked = [by_id[chunk_id] for chunk_id in selected_ids if chunk_id in by_id]
        neighbors = await self._load_neighbors(ranked)
        neighbor_map = {(chunk.document_id, chunk.chunk_index): chunk for chunk in neighbors}
        contextual: list[DocumentChunk] = []
        seen: set[uuid.UUID] = set()
        for chunk in ranked:
            for index in (chunk.chunk_index - 1, chunk.chunk_index, chunk.chunk_index + 1):
                item = chunk if index == chunk.chunk_index else neighbor_map.get((chunk.document_id, index))
                if item is not None and item.id not in seen:
                    contextual.append(item)
                    seen.add(item.id)
        return [_passage(chunk) for chunk in contextual]

    async def _load_chunks(self, ids: list[uuid.UUID]) -> list[DocumentChunk]:
        statement: Select[tuple[DocumentChunk]] = (
            select(DocumentChunk).options(joinedload(DocumentChunk.document)).where(DocumentChunk.id.in_(ids))
        )
        return list(await self.session.scalars(statement))

    async def _load_neighbors(self, chunks: list[DocumentChunk]) -> list[DocumentChunk]:
        conditions = [
            and_(
                DocumentChunk.document_id == chunk.document_id,
                DocumentChunk.chunk_index.in_([chunk.chunk_index - 1, chunk.chunk_index + 1]),
            )
            for chunk in chunks
        ]
        if not conditions:
            return []
        return list(
            await self.session.scalars(
                select(DocumentChunk).options(joinedload(DocumentChunk.document)).where(or_(*conditions))
            )
        )
