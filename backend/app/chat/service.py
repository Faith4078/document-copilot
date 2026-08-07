import re
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime

from fastapi import HTTPException, status
from google import genai
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.assistant.agent import generate_answer
from app.database.models import ChatMessage, ChatThread, DocumentChunk, MessageCitation
from app.grounding.validator import (
    CAPABILITIES_RESPONSE,
    GREETING_RESPONSE,
    INSUFFICIENT_EVIDENCE,
    POLICY_REFUSAL,
    THANKS_RESPONSE,
    GroundingError,
    validate_grounded_answer,
)
from app.retrieval.retriever import HybridRetriever
from app.retrieval.types import GroundedAnswer, SourcePassage


class CitationView(BaseModel):
    label: str
    chunk_id: uuid.UUID
    excerpt: str
    ticker: str
    company: str
    filing_type: str
    fiscal_year: int
    source_url: str
    page_number: int | None
    section: str | None


class MessageView(BaseModel):
    id: uuid.UUID
    role: str
    content: str
    citations: list[CitationView]


class ThreadView(BaseModel):
    id: uuid.UUID
    title: str


_CONVERSATIONAL_REPLIES = (
    (
        re.compile(
            r"(?:hi|hello|hey)(?:\s+there)?|good\s+(?:morning|afternoon|evening)",
            re.IGNORECASE,
        ),
        GREETING_RESPONSE,
    ),
    (
        re.compile(
            r"(?:thanks|thank\s+you)(?:\s+(?:so|very)\s+much)?",
            re.IGNORECASE,
        ),
        THANKS_RESPONSE,
    ),
    (
        re.compile(
            r"(?:what\s+can\s+you\s+do|how\s+can\s+you\s+help(?:\s+me)?|help)",
            re.IGNORECASE,
        ),
        CAPABILITIES_RESPONSE,
    ),
)


def conversational_reply(question: str) -> str | None:
    normalized = question.strip().rstrip("!?.").strip()
    for pattern, reply in _CONVERSATIONAL_REPLIES:
        if pattern.fullmatch(normalized):
            return reply
    return None


def turn_status(question: str) -> str:
    if conversational_reply(question):
        return "Responding…"
    return "Searching the document corpus…"


async def require_thread(session: AsyncSession, thread_id: uuid.UUID, user_id: uuid.UUID) -> ChatThread:
    thread = await session.get(ChatThread, thread_id)
    if thread is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Thread not found")
    if thread.user_id != user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You do not have access to this thread")
    return thread


async def create_thread(session: AsyncSession, user_id: uuid.UUID) -> ChatThread:
    thread = ChatThread(user_id=user_id)
    session.add(thread)
    await session.commit()
    await session.refresh(thread)
    return thread


async def list_threads(session: AsyncSession, user_id: uuid.UUID) -> list[ChatThread]:
    result = await session.scalars(
        select(ChatThread).where(ChatThread.user_id == user_id).order_by(ChatThread.updated_at.desc())
    )
    return list(result)


async def rename_thread(
    session: AsyncSession,
    thread_id: uuid.UUID,
    user_id: uuid.UUID,
    title: str,
) -> ChatThread:
    thread = await require_thread(session, thread_id, user_id)
    thread.title = title
    thread.updated_at = datetime.now(UTC)
    await session.commit()
    return thread


async def delete_thread(
    session: AsyncSession, thread_id: uuid.UUID, user_id: uuid.UUID
) -> None:
    thread = await require_thread(session, thread_id, user_id)
    await session.delete(thread)
    await session.commit()


async def list_messages(session: AsyncSession, thread_id: uuid.UUID, user_id: uuid.UUID) -> list[MessageView]:
    await require_thread(session, thread_id, user_id)
    result = await session.scalars(
        select(ChatMessage)
        .options(
            selectinload(ChatMessage.citations)
            .joinedload(MessageCitation.chunk)
            .joinedload(DocumentChunk.document)
        )
        .where(ChatMessage.thread_id == thread_id)
        .order_by(ChatMessage.created_at, ChatMessage.id)
    )
    return [_message_view(message) for message in result]


def _message_view(message: ChatMessage) -> MessageView:
    citations = []
    for item in sorted(message.citations, key=lambda citation: citation.ordinal):
        chunk = item.chunk
        document = chunk.document
        citations.append(
            CitationView(
                label=item.label,
                chunk_id=item.chunk_id,
                excerpt=item.excerpt,
                ticker=document.ticker,
                company=document.company,
                filing_type=document.filing_type,
                fiscal_year=document.fiscal_year,
                source_url=document.source_url,
                page_number=chunk.page_number,
                section=chunk.section,
            )
        )
    return MessageView(id=message.id, role=message.role, content=message.content, citations=citations)


async def run_turn(
    session: AsyncSession,
    gemini: genai.Client,
    thread_id: uuid.UUID,
    user_id: uuid.UUID,
    question: str,
    *,
    answer_generator: Callable[
        [str, list[SourcePassage], list[tuple[str, str]]], Awaitable[GroundedAnswer]
    ] = generate_answer,
) -> tuple[ChatMessage, GroundedAnswer]:
    thread = await require_thread(session, thread_id, user_id)
    prior = list(
        await session.scalars(
            select(ChatMessage).where(ChatMessage.thread_id == thread_id).order_by(ChatMessage.created_at)
        )
    )
    user_message = ChatMessage(thread_id=thread_id, role="user", content=question)
    session.add(user_message)
    if not prior:
        thread.title = question.strip()[:157] + ("..." if len(question.strip()) > 157 else "")
    thread.updated_at = datetime.now(UTC)
    await session.flush()

    history = [(message.role, message.content) for message in prior[-20:]]
    answer = await answer_question(
        session, gemini, question, history, answer_generator=answer_generator
    )

    assistant_message = ChatMessage(thread_id=thread_id, role="assistant", content=answer.answer)
    session.add(assistant_message)
    await session.flush()
    by_id = {passage.chunk_id: passage for passage in answer.cited_passages}
    for ordinal, citation in enumerate(answer.citations, start=1):
        session.add(
            MessageCitation(
                message_id=assistant_message.id,
                chunk_id=citation.chunk_id,
                ordinal=ordinal,
                label=citation.label,
                excerpt=by_id[citation.chunk_id].content[:800],
            )
        )
    await session.commit()
    return assistant_message, answer


async def answer_question(
    session: AsyncSession,
    gemini: genai.Client,
    question: str,
    history: list[tuple[str, str]],
    *,
    answer_generator: Callable[
        [str, list[SourcePassage], list[tuple[str, str]]], Awaitable[GroundedAnswer]
    ] = generate_answer,
) -> GroundedAnswer:
    """Answer from the corpus without deciding whether the conversation is persisted."""

    if re.search(r"\b(?:buy|sell|short|stock pick|trade recommendation|investment recommendation)\b", question, re.I):
        passages = []
        answer = GroundedAnswer(answer=POLICY_REFUSAL, citations=[], cited_passages=[])
    elif reply := conversational_reply(question):
        passages = []
        answer = GroundedAnswer(
            answer=reply, citations=[], cited_passages=[]
        )
    else:
        retrieval_query = "\n".join(
            [content for role, content in history[-8:] if role == "user"] + [question]
        )
        passages = await HybridRetriever(session, gemini).retrieve(retrieval_query)
        if passages:
            answer = await answer_generator(question, passages, history)
            retrieved_by_id = {passage.chunk_id: passage for passage in passages}
            if any(citation.chunk_id not in retrieved_by_id for citation in answer.citations):
                raise GroundingError("The answer cited a passage that was not retrieved")
            answer = answer.model_copy(update={
                "citations": [
                    citation.model_copy(update={
                        "label": f"{retrieved_by_id[citation.chunk_id].ticker} FY{retrieved_by_id[citation.chunk_id].fiscal_year} {retrieved_by_id[citation.chunk_id].filing_type}",
                        "excerpt": retrieved_by_id[citation.chunk_id].content[:800],
                    })
                    for citation in answer.citations
                ],
                "cited_passages": [retrieved_by_id[citation.chunk_id] for citation in answer.citations],
            })
        else:
            answer = GroundedAnswer(answer=INSUFFICIENT_EVIDENCE, citations=[], cited_passages=[])
    validate_grounded_answer(answer, passages)
    return answer


def citation_views(answer: GroundedAnswer) -> list[dict[str, object]]:
    passages = {passage.chunk_id: passage for passage in answer.cited_passages}
    views = []
    for citation in answer.citations:
        passage = passages[citation.chunk_id]
        views.append(CitationView(
            label=citation.label, chunk_id=citation.chunk_id, excerpt=citation.excerpt,
            ticker=passage.ticker, company=passage.company, filing_type=passage.filing_type,
            fiscal_year=passage.fiscal_year, source_url=passage.source_url,
            page_number=passage.page_number, section=passage.section,
        ).model_dump(mode="json"))
    return views
