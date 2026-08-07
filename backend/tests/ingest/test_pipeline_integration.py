import uuid
import asyncio
from datetime import date
from pathlib import Path

import pytest
from google import genai
from sqlalchemy import delete

from app.config import settings
from app.database.db import SessionLocal
from app.database.models import SourceDocument
from ingest.pipeline import FilingMetadata, ingest_filing


@pytest.mark.integration
def test_real_filing_ingestion_against_neon_and_gemini() -> None:
    if settings.gemini_api_key == "test-gemini-key":
        pytest.skip("Set GEMINI_API_KEY before the live ingestion test")
    downloads = Path(__file__).parents[3] / "data" / "downloads"
    filing_path = next(downloads.rglob("*.htm*"), None)
    if filing_path is None:
        pytest.skip("Run data/download.py before the live ingestion test")
    accession = f"integration-{uuid.uuid4()}"
    metadata = FilingMetadata(
        ticker="TEST", company="Integration Test Filing", filing_type="10-K",
        filing_date=date.today(), fiscal_year=date.today().year,
        accession_number=accession, source_url="https://www.sec.gov/",
    )
    async def run() -> None:
        gemini = genai.Client(api_key=settings.gemini_api_key)
        try:
            async with SessionLocal() as session:
                document_id = await ingest_filing(
                    session, gemini, filing_path.read_text(encoding="utf-8", errors="replace"), metadata
                )
                assert await session.get(SourceDocument, document_id) is not None
                await session.execute(delete(SourceDocument).where(SourceDocument.id == document_id))
                await session.commit()
        finally:
            await gemini.aio.aclose()

    asyncio.run(run())
