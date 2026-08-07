from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import CurrentUser, get_current_user
from app.database.db import get_session
from app.database.profiles import upsert_profile

router = APIRouter()


class MeResponse(BaseModel):
    id: str
    email: str


@router.get("/me", response_model=MeResponse)
async def read_me(
    current_user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> MeResponse:
    profile = await upsert_profile(session, current_user.id, current_user.email)
    return MeResponse(id=str(profile.id), email=profile.email)
