from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.translation import Translation, TranslationSegment


class TranslationRepository:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create(self, translation: Translation) -> Translation:
        self._session.add(translation)
        await self._session.flush()
        return translation

    async def get_by_id(self, translation_id: str) -> Optional[Translation]:
        stmt = (
            select(Translation)
            .where(Translation.id == translation_id)
            .options(selectinload(Translation.segments))
            .options(selectinload(Translation.quality_score))
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_recent(self, limit: int = 50, offset: int = 0) -> list[Translation]:
        stmt = (
            select(Translation)
            .order_by(Translation.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update_status(
        self, translation_id: str, status: str, **kwargs
    ) -> Optional[Translation]:
        translation = await self.get_by_id(translation_id)
        if translation is None:
            return None
        translation.status = status
        for key, value in kwargs.items():
            if hasattr(translation, key):
                setattr(translation, key, value)
        await self._session.flush()
        return translation

    async def add_segments(self, segments: list[TranslationSegment]) -> None:
        self._session.add_all(segments)
        await self._session.flush()
