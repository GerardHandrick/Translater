from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import TranslationStatus
from app.db.repositories.translation_repo import TranslationRepository
from app.db.session import get_session

router = APIRouter(prefix="/api/history", tags=["history"])


async def _get_db():
    async for session in get_session():
        yield session


@router.get("", response_model=list[TranslationStatus])
async def list_translations(
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(_get_db),
):
    repo = TranslationRepository(db)
    translations = await repo.list_recent(limit=limit, offset=offset)
    return translations
