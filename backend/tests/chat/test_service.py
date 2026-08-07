import asyncio
import uuid
from datetime import date
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from app.chat.service import (
    answer_question,
    delete_thread,
    rename_thread,
    require_thread,
    run_turn,
    turn_status,
)
from app.database.models import ChatMessage, ChatThread
from app.retrieval.types import Citation, GroundedAnswer, SourcePassage


def test_require_thread_denies_cross_user_access() -> None:
    owner_id, other_id = uuid.uuid4(), uuid.uuid4()
    session = MagicMock()
    session.get = AsyncMock(return_value=ChatThread(id=uuid.uuid4(), user_id=owner_id, title="Private"))
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(require_thread(session, uuid.uuid4(), other_id))
    assert exc_info.value.status_code == 403


def test_rename_thread_updates_owned_thread() -> None:
    user_id = uuid.uuid4()
    thread = ChatThread(id=uuid.uuid4(), user_id=user_id, title="Old title")
    session = MagicMock()
    session.get = AsyncMock(return_value=thread)
    session.commit = AsyncMock()

    result = asyncio.run(rename_thread(session, thread.id, user_id, "Annual report"))

    assert result is thread
    assert thread.title == "Annual report"
    session.commit.assert_awaited_once()


def test_delete_thread_removes_owned_thread() -> None:
    user_id = uuid.uuid4()
    thread = ChatThread(id=uuid.uuid4(), user_id=user_id, title="Delete me")
    session = MagicMock()
    session.get = AsyncMock(return_value=thread)
    session.delete = AsyncMock()
    session.commit = AsyncMock()

    asyncio.run(delete_thread(session, thread.id, user_id))

    session.delete.assert_awaited_once_with(thread)
    session.commit.assert_awaited_once()


def test_follow_up_passes_only_same_thread_history_to_generator() -> None:
    user_id, thread_id, chunk_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    thread = ChatThread(id=thread_id, user_id=user_id, title="Cloud")
    prior = [
        ChatMessage(id=uuid.uuid4(), thread_id=thread_id, role="user", content="How did cloud revenue change?"),
        ChatMessage(id=uuid.uuid4(), thread_id=thread_id, role="assistant", content="It grew. [1]"),
    ]
    source = SourcePassage(
        chunk_id=chunk_id, document_id=uuid.uuid4(), ticker="MSFT", company="Microsoft",
        filing_type="10-K", filing_date=date(2025, 7, 30), fiscal_year=2025,
        source_url="https://sec.gov/test", page_number=42, section="MD&A", content="Cloud revenue grew.",
    )
    generated = GroundedAnswer(
        answer="The prior year also grew. [1]",
        citations=[Citation(chunk_id=chunk_id, label="MSFT FY2025", excerpt="ignored")],
        cited_passages=[source],
    )
    captured_history: list[tuple[str, str]] = []

    async def generator(_question: str, _passages: list[SourcePassage], history: list[tuple[str, str]]) -> GroundedAnswer:
        captured_history.extend(history)
        return generated

    session = MagicMock()
    session.get = AsyncMock(return_value=thread)
    session.scalars = AsyncMock(return_value=prior)
    session.flush = AsyncMock()
    session.commit = AsyncMock()

    async def assign_ids() -> None:
        for call in session.add.call_args_list:
            item = call.args[0]
            if getattr(item, "id", None) is None:
                item.id = uuid.uuid4()

    session.flush.side_effect = assign_ids
    with patch("app.chat.service.HybridRetriever") as retriever_type:
        retriever_type.return_value.retrieve = AsyncMock(return_value=[source])
        asyncio.run(run_turn(session, MagicMock(), thread_id, user_id, "And the year before?", answer_generator=generator))

    assert captured_history == [(message.role, message.content) for message in prior]
    retriever_type.return_value.retrieve.assert_awaited_once()
    session.commit.assert_awaited_once()


def test_guest_follow_up_uses_supplied_history_without_persisting() -> None:
    chunk_id = uuid.uuid4()
    history = [("user", "What changed in revenue?"), ("assistant", "Revenue increased. [1]")]
    source = SourcePassage(
        chunk_id=chunk_id, document_id=uuid.uuid4(), ticker="ACME", company="Acme",
        filing_type="10-K", filing_date=date(2025, 2, 1), fiscal_year=2024,
        source_url="https://sec.gov/acme", page_number=8, section="Revenue",
        content="Revenue increased by ten percent.",
    )
    generated = GroundedAnswer(
        answer="The increase was ten percent. [1]",
        citations=[Citation(chunk_id=chunk_id, label="ignored", excerpt="ignored")],
        cited_passages=[source],
    )
    generator = AsyncMock(return_value=generated)
    session = MagicMock()

    with patch("app.chat.service.HybridRetriever") as retriever_type:
        retriever_type.return_value.retrieve = AsyncMock(return_value=[source])
        answer = asyncio.run(
            answer_question(
                session, MagicMock(), "By how much?", history, answer_generator=generator
            )
        )

    assert answer.answer == "The increase was ten percent. [1]"
    generator.assert_awaited_once_with("By how much?", [source], history)
    session.add.assert_not_called()
    session.commit.assert_not_called()


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        (
            "hi",
            "Hi! I can help you research the document corpus. What would you like to know?",
        ),
        (
            "Thank you!",
            "You're welcome! Ask me another question whenever you're ready.",
        ),
        (
            "What can you do?",
            "I can answer questions about the document corpus, compare disclosures, and cite "
            "the passages that support each answer. What would you like to research?",
        ),
    ],
)
def test_conversational_message_gets_controlled_reply_without_retrieval(
    question: str, expected: str
) -> None:
    with patch("app.chat.service.HybridRetriever") as retriever_type:
        answer = asyncio.run(
            answer_question(MagicMock(), MagicMock(), question, [])
        )

    assert answer.answer == expected
    assert answer.citations == []
    assert answer.cited_passages == []
    retriever_type.assert_not_called()
    assert turn_status(question) == "Responding…"
