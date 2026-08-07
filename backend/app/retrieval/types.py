import uuid
from datetime import date

from pydantic import BaseModel


class SourcePassage(BaseModel):
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    ticker: str
    company: str
    filing_type: str
    filing_date: date
    fiscal_year: int
    source_url: str
    page_number: int | None
    section: str | None
    content: str


class Citation(BaseModel):
    chunk_id: uuid.UUID
    label: str
    excerpt: str


class GroundedAnswer(BaseModel):
    answer: str
    citations: list[Citation]
    cited_passages: list[SourcePassage]
