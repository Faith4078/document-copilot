import uuid
from datetime import date

import pytest

from app.grounding.validator import INSUFFICIENT_EVIDENCE, GroundingError, validate_grounded_answer
from app.retrieval.types import Citation, GroundedAnswer, SourcePassage


def passage(chunk_id: uuid.UUID) -> SourcePassage:
    return SourcePassage(
        chunk_id=chunk_id, document_id=uuid.uuid4(), ticker="AAPL", company="Apple Inc.",
        filing_type="10-K", filing_date=date(2025, 9, 27), fiscal_year=2025,
        source_url="https://www.sec.gov/example", page_number=None, section="Business", content="Revenue increased.",
    )


def test_valid_cited_answer_passes() -> None:
    source = passage(uuid.uuid4())
    answer = GroundedAnswer(
        answer="Revenue increased. [1]",
        citations=[Citation(chunk_id=source.chunk_id, label="AAPL 2025 10-K", excerpt=source.content)],
        cited_passages=[source],
    )
    validate_grounded_answer(answer, [source])


def test_unretrieved_citation_is_rejected() -> None:
    source, other = passage(uuid.uuid4()), passage(uuid.uuid4())
    answer = GroundedAnswer(
        answer="Revenue increased. [1]",
        citations=[Citation(chunk_id=other.chunk_id, label="Source", excerpt=other.content)],
        cited_passages=[other],
    )
    with pytest.raises(GroundingError, match="not retrieved"):
        validate_grounded_answer(answer, [source])


def test_uncited_claim_is_rejected_but_exact_refusal_passes() -> None:
    with pytest.raises(GroundingError, match="without citations"):
        validate_grounded_answer(GroundedAnswer(answer="Probably yes.", citations=[], cited_passages=[]), [])
    validate_grounded_answer(GroundedAnswer(answer=INSUFFICIENT_EVIDENCE, citations=[], cited_passages=[]), [])


def test_mixed_cited_and_uncited_claims_are_rejected() -> None:
    source = passage(uuid.uuid4())
    answer = GroundedAnswer(
        answer="This unsupported sentence has no marker. Revenue increased. [1]",
        citations=[Citation(chunk_id=source.chunk_id, label="Source", excerpt=source.content)],
        cited_passages=[source],
    )
    with pytest.raises(GroundingError, match="Every answer sentence"):
        validate_grounded_answer(answer, [source])
