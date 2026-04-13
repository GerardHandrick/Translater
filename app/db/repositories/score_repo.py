from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.quality_score import QualityScore


class ScoreRepository:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create(self, score: QualityScore) -> QualityScore:
        self._session.add(score)
        await self._session.flush()
        return score

    async def get_by_translation_id(self, translation_id: str) -> Optional[QualityScore]:
        stmt = select(QualityScore).where(
            QualityScore.translation_id == translation_id
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def update(self, score: QualityScore) -> QualityScore:
        await self._session.flush()
        return score
