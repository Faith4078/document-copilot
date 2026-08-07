from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from google import genai

from app.config import settings


def _async_url(database_url: str) -> str:
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return database_url


engine = create_async_engine(
    _async_url(settings.database_url_pooled), pool_pre_ping=True
)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    gemini = genai.Client(api_key=settings.gemini_api_key)
    try:
        async with SessionLocal() as session:
            session.info["gemini"] = gemini
            yield session
    finally:
        await gemini.aio.aclose()
