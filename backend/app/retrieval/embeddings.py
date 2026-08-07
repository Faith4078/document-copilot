import math

from google import genai
from google.genai import types

from app.config import settings


class EmbeddingResponseError(ValueError):
    pass


def normalize_embedding(values: list[float]) -> list[float]:
    magnitude = math.sqrt(sum(value * value for value in values))
    return [value / magnitude for value in values] if magnitude else values


def validated_embeddings(response: types.EmbedContentResponse, expected_count: int) -> list[list[float]]:
    items = response.embeddings
    if items is None or len(items) != expected_count:
        raise EmbeddingResponseError(f"Gemini returned {len(items or [])} embeddings; expected {expected_count}")
    values: list[list[float]] = []
    for item in items:
        if item.values is None or len(item.values) != settings.gemini_embedding_dimensions:
            raise EmbeddingResponseError(
                f"Gemini embeddings must contain {settings.gemini_embedding_dimensions} values"
            )
        values.append(item.values)
    return values


async def embed_query(gemini: genai.Client, query: str) -> list[float]:
    response = await gemini.aio.models.embed_content(
        model=settings.gemini_embedding_model,
        contents=query,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY",
            output_dimensionality=settings.gemini_embedding_dimensions,
        ),
    )
    return normalize_embedding(validated_embeddings(response, 1)[0])


async def embed_documents(gemini: genai.Client, documents: list[str]) -> list[list[float]]:
    embeddings: list[list[float]] = []
    for start in range(0, len(documents), 50):
        contents = [types.Content(parts=[types.Part(text=text)]) for text in documents[start:start + 50]]
        response = await gemini.aio.models.embed_content(
            model=settings.gemini_embedding_model,
            contents=contents,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_DOCUMENT",
                output_dimensionality=settings.gemini_embedding_dimensions,
            ),
        )
        embeddings.extend(normalize_embedding(values) for values in validated_embeddings(response, len(contents)))
    return embeddings
