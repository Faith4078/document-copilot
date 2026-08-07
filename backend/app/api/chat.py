import asyncio
import json
import uuid
from collections.abc import AsyncIterator
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from google.genai.errors import APIError as GeminiAPIError
from pydantic_ai.exceptions import ModelHTTPError, UnexpectedModelBehavior
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError
from starlette.responses import StreamingResponse

from app.auth.dependencies import CurrentUser, get_current_user
from app.chat.service import (
    MessageView,
    ThreadView,
    answer_question,
    citation_views,
    create_thread,
    delete_thread,
    list_messages,
    list_threads,
    rename_thread,
    run_turn,
    turn_status,
)
from app.database.db import get_session
from app.database.profiles import upsert_profile
from app.database.profiles import profile_id_for_subject
from app.grounding.validator import GroundingError
from app.retrieval.embeddings import EmbeddingResponseError
from app.retrieval.types import GroundedAnswer
from app.rate_limit import enforce_guest_rate_limit

router = APIRouter(prefix="/threads", tags=["chat"])
guest_router = APIRouter(tags=["chat"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=10_000)


class RenameThreadRequest(BaseModel):
    title: str = Field(min_length=1, max_length=160)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        title = value.strip()
        if not title:
            raise ValueError("Title cannot be empty")
        return title


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=10_000)


class GuestChatRequest(ChatRequest):
    history: list[HistoryMessage] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def validate_history_size(self) -> "GuestChatRequest":
        if sum(len(message.content) for message in self.history) > 24_000:
            raise ValueError("Conversation history is too large")
        return self


def _user_uuid(current_user: CurrentUser) -> uuid.UUID:
    return profile_id_for_subject(current_user.id)


@router.post("", response_model=ThreadView, status_code=status.HTTP_201_CREATED)
async def new_thread(
    current_user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ThreadView:
    user_id = _user_uuid(current_user)
    await upsert_profile(session, current_user.id, current_user.email)
    thread = await create_thread(session, user_id)
    return ThreadView(id=thread.id, title=thread.title)


@router.get("", response_model=list[ThreadView])
async def threads(
    current_user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[ThreadView]:
    return [ThreadView(id=item.id, title=item.title) for item in await list_threads(session, _user_uuid(current_user))]


@router.patch("/{thread_id}", response_model=ThreadView)
async def update_thread(
    thread_id: uuid.UUID,
    body: RenameThreadRequest,
    current_user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ThreadView:
    thread = await rename_thread(
        session, thread_id, _user_uuid(current_user), body.title
    )
    return ThreadView(id=thread.id, title=thread.title)


@router.delete("/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_thread(
    thread_id: uuid.UUID,
    current_user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> None:
    await delete_thread(session, thread_id, _user_uuid(current_user))


@router.get("/{thread_id}/messages", response_model=list[MessageView])
async def messages(
    thread_id: uuid.UUID,
    current_user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[MessageView]:
    return await list_messages(session, thread_id, _user_uuid(current_user))


@router.post("/{thread_id}/chat")
async def chat(
    thread_id: uuid.UUID,
    body: ChatRequest,
    current_user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> StreamingResponse:
    async def events() -> AsyncIterator[bytes]:
        yield _event({"type": "status", "message": turn_status(body.message)})
        try:
            message, answer = await run_turn(
                session,
                session.info["gemini"],
                thread_id,
                _user_uuid(current_user),
                body.message.strip(),
            )
        except GroundingError:
            await session.rollback()
            yield _stream_error(502, "The answer failed grounding validation.")
            return
        except (GeminiAPIError, ModelHTTPError, UnexpectedModelBehavior, EmbeddingResponseError):
            await session.rollback()
            yield _stream_error(502, "The language model is temporarily unavailable.")
            return
        except HTTPException as exc:
            await session.rollback()
            yield _stream_error(exc.status_code, str(exc.detail))
            return
        except SQLAlchemyError:
            await session.rollback()
            yield _stream_error(502, "The document database is temporarily unavailable.")
            return
        async for item in _answer_events(message.id, answer):
            yield item

    return StreamingResponse(events(), media_type="application/x-ndjson")


@guest_router.post("/chat")
async def guest_chat(
    body: GuestChatRequest,
    _rate_limit: None = Depends(enforce_guest_rate_limit),
    session: AsyncSession = Depends(get_session),
) -> StreamingResponse:
    async def events() -> AsyncIterator[bytes]:
        yield _event({"type": "status", "message": turn_status(body.message)})
        try:
            answer = await answer_question(
                session,
                session.info["gemini"],
                body.message.strip(),
                [(message.role, message.content) for message in body.history],
            )
        except GroundingError:
            yield _stream_error(502, "The answer failed grounding validation.")
            return
        except (GeminiAPIError, ModelHTTPError, UnexpectedModelBehavior, EmbeddingResponseError):
            yield _stream_error(502, "The language model is temporarily unavailable.")
            return
        except SQLAlchemyError:
            yield _stream_error(502, "The document database is temporarily unavailable.")
            return
        async for item in _answer_events(uuid.uuid4(), answer):
            yield item

    return StreamingResponse(events(), media_type="application/x-ndjson")


def _event(payload: dict[str, object]) -> bytes:
    return (json.dumps(payload) + "\n").encode()


def _stream_error(status_code: int, detail: str) -> bytes:
    return _event({"type": "error", "status": status_code, "detail": detail})


async def _answer_events(
    message_id: uuid.UUID, answer: GroundedAnswer
) -> AsyncIterator[bytes]:
    for start in range(0, len(answer.answer), 24):
        yield _event(
            {"type": "text-delta", "delta": answer.answer[start : start + 24]}
        )
        await asyncio.sleep(0.012)
    yield _event(
        {
            "type": "citations",
            "message_id": str(message_id),
            "citations": citation_views(answer),
        }
    )
    yield _event({"type": "done"})
