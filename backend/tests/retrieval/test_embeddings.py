import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from google.genai import types

import pytest

from app.retrieval.embeddings import EmbeddingResponseError, embed_documents, normalize_embedding


def test_normalize_embedding_produces_unit_vector() -> None:
    assert normalize_embedding([3.0, 4.0]) == [0.6, 0.8]


def test_embed_documents_uses_separate_content_objects_and_batches() -> None:
    gemini = MagicMock()
    vector = [1.0] + [0.0] * 1535
    first_batch = SimpleNamespace(embeddings=[SimpleNamespace(values=vector) for _ in range(50)])
    second_batch = SimpleNamespace(embeddings=[SimpleNamespace(values=vector)])
    gemini.aio.models.embed_content = AsyncMock(side_effect=[first_batch, second_batch])

    embeddings = asyncio.run(embed_documents(gemini, [f"document {index}" for index in range(51)]))

    assert len(embeddings) == 51
    assert embeddings[0] == vector
    assert gemini.aio.models.embed_content.await_count == 2
    first_contents = gemini.aio.models.embed_content.await_args_list[0].kwargs["contents"]
    assert len(first_contents) == 50
    assert all(isinstance(content, types.Content) for content in first_contents)


def test_embed_documents_rejects_wrong_vector_width() -> None:
    gemini = MagicMock()
    gemini.aio.models.embed_content = AsyncMock(
        return_value=SimpleNamespace(embeddings=[SimpleNamespace(values=[1.0, 2.0])])
    )
    with pytest.raises(EmbeddingResponseError, match="must contain 1536"):
        asyncio.run(embed_documents(gemini, ["document"]))
