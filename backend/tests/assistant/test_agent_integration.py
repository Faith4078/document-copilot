import asyncio
import uuid
from datetime import date

import pytest

from app.assistant.agent import generate_answer
from app.config import settings
from app.grounding.validator import validate_grounded_answer
from app.retrieval.types import SourcePassage


@pytest.mark.integration
def test_gemini_returns_typed_grounded_answer() -> None:
    if settings.gemini_api_key == "test-gemini-key":
        pytest.skip("Set GEMINI_API_KEY before the live Gemini chat test")
    passage = SourcePassage(
        chunk_id=uuid.uuid4(), document_id=uuid.uuid4(), ticker="TEST", company="Test Company",
        filing_type="10-K", filing_date=date(2025, 12, 31), fiscal_year=2025,
        source_url="https://www.sec.gov/test", page_number=1, section="Revenue",
        content="Test Company reported revenue of $10 million in fiscal year 2025.",
    )
    answer = asyncio.run(generate_answer("What revenue did Test Company report?", [passage], []))
    validate_grounded_answer(answer, [passage])
    assert answer.citations[0].chunk_id == passage.chunk_id
