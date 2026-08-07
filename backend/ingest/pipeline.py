import argparse
import asyncio
import re
import uuid
from dataclasses import dataclass
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

from google import genai
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database.db import SessionLocal
from app.database.models import DocumentChunk, SourceDocument
from app.retrieval.embeddings import embed_documents


class _TextExtractor(HTMLParser):
    block_tags = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "table"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if "page-break" in (attributes.get("style") or "").lower():
            self.parts.append("\n<!-- page -->\n")
        if tag.lower() in self.block_tags:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def normalize_filing(raw: str) -> str:
    extractor = _TextExtractor()
    extractor.feed(raw)
    text = "".join(extractor.parts)
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    lines = [line.strip() for line in text.splitlines()]
    return "\n\n".join(line for line in lines if line)


@dataclass(frozen=True)
class Chunk:
    content: str
    token_count: int
    page_number: int | None
    section: str | None
    start_offset: int
    end_offset: int


_SECTION = re.compile(r"^(?:item\s+\d+[a-z]?\.?|[A-Z][A-Z0-9 &,'()\-/]{12,})", re.IGNORECASE)


def chunk_markdown(markdown: str, *, max_words: int = 420, overlap_words: int = 60) -> list[Chunk]:
    words = list(re.finditer(r"\S+", markdown))
    chunks: list[Chunk] = []
    section: str | None = None
    start_word = 0
    while start_word < len(words):
        end_word = min(start_word + max_words, len(words))
        start_offset = words[start_word].start()
        end_offset = words[end_word - 1].end()
        content = markdown[start_offset:end_offset]
        for line in content.splitlines():
            stripped = line.strip()
            if stripped and _SECTION.match(stripped):
                section = stripped[:300]
                break
        chunks.append(
            Chunk(
                content=content,
                token_count=len(content.split()),
                page_number=markdown[:start_offset].count("<!-- page -->") + 1 if "<!-- page -->" in markdown else None,
                section=section,
                start_offset=start_offset,
                end_offset=end_offset,
            )
        )
        if end_word == len(words):
            break
        start_word = end_word - overlap_words
    return chunks


@dataclass(frozen=True)
class FilingMetadata:
    ticker: str
    company: str
    filing_type: str
    filing_date: date
    fiscal_year: int
    accession_number: str
    source_url: str


async def ingest_filing(
    session: AsyncSession,
    gemini: genai.Client,
    raw: str,
    metadata: FilingMetadata,
) -> uuid.UUID:
    markdown = normalize_filing(raw)
    chunks = chunk_markdown(markdown)
    embeddings = await embed_documents(gemini, [chunk.content for chunk in chunks])
    document = await session.scalar(
        select(SourceDocument).where(SourceDocument.accession_number == metadata.accession_number)
    )
    if document is None:
        document = SourceDocument(
            **metadata.__dict__,
            normalized_markdown=markdown,
            embedding_model=settings.gemini_embedding_model,
            embedding_dimensions=settings.gemini_embedding_dimensions,
        )
        session.add(document)
        await session.flush()
    else:
        for field, value in metadata.__dict__.items():
            setattr(document, field, value)
        document.normalized_markdown = markdown
        document.embedding_model = settings.gemini_embedding_model
        document.embedding_dimensions = settings.gemini_embedding_dimensions
        await session.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document.id))
    for index, (chunk, embedding) in enumerate(zip(chunks, embeddings, strict=True)):
        session.add(
            DocumentChunk(
                document_id=document.id,
                chunk_index=index,
                content=chunk.content,
                embedding=embedding,
                token_count=chunk.token_count,
                page_number=chunk.page_number,
                section=chunk.section,
                start_offset=chunk.start_offset,
                end_offset=chunk.end_offset,
                metadata_json={"ticker": metadata.ticker, "fiscal_year": metadata.fiscal_year},
            )
        )
    await session.commit()
    return document.id


async def _main(args: argparse.Namespace) -> None:
    metadata = FilingMetadata(
        ticker=args.ticker.upper(), company=args.company, filing_type=args.filing_type,
        filing_date=date.fromisoformat(args.filing_date), fiscal_year=args.fiscal_year,
        accession_number=args.accession_number, source_url=args.source_url,
    )
    raw = args.file.read_text(encoding="utf-8", errors="replace")
    gemini = genai.Client(api_key=settings.gemini_api_key)
    try:
        async with SessionLocal() as session:
            document_id = await ingest_filing(session, gemini, raw, metadata)
    finally:
        await gemini.aio.aclose()
    print(f"Ingested {metadata.ticker} {metadata.fiscal_year}: {document_id}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest one SEC filing into Neon Postgres")
    parser.add_argument("file", type=Path)
    parser.add_argument("--ticker", required=True)
    parser.add_argument("--company", required=True)
    parser.add_argument("--filing-type", default="10-K")
    parser.add_argument("--filing-date", required=True)
    parser.add_argument("--fiscal-year", required=True, type=int)
    parser.add_argument("--accession-number", required=True)
    parser.add_argument("--source-url", required=True)
    asyncio.run(_main(parser.parse_args()))


if __name__ == "__main__":
    main()
