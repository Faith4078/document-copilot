import uuid

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Profile

PROFILE_NAMESPACE = uuid.UUID("0a09db98-a82d-4f9c-990b-04f47c389c82")


def profile_id_for_subject(subject: str) -> uuid.UUID:
    return uuid.uuid5(PROFILE_NAMESPACE, subject)


async def upsert_profile(session: AsyncSession, subject: str, email: str) -> Profile:
    """Ensure a profile row exists for the authenticated user and keep its email current."""
    user_id = profile_id_for_subject(subject)
    stmt = pg_insert(Profile).values(id=user_id, email=email)
    stmt = stmt.on_conflict_do_update(index_elements=[Profile.id], set_={"email": stmt.excluded.email})
    await session.execute(stmt)
    await session.commit()

    profile = await session.get(Profile, user_id)
    assert profile is not None  # just written above
    return profile
