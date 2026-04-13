from typing import Optional

from sqlalchemy import and_, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.glossary import GlossaryTerm


class GlossaryRepository:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create(self, term: GlossaryTerm) -> GlossaryTerm:
        self._session.add(term)
        await self._session.flush()
        return term

    async def get_by_id(self, term_id: str) -> Optional[GlossaryTerm]:
        stmt = select(GlossaryTerm).where(GlossaryTerm.id == term_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_language_pair(
        self,
        source_language: str,
        target_language: str,
        status: Optional[str] = None,
    ) -> list[GlossaryTerm]:
        conditions = [
            GlossaryTerm.source_language == source_language,
            GlossaryTerm.target_language == target_language,
        ]
        if status:
            conditions.append(GlossaryTerm.status == status)
        stmt = select(GlossaryTerm).where(and_(*conditions))
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_approved_terms(
        self, source_language: str, target_language: str
    ) -> dict[str, str]:
        terms = await self.list_by_language_pair(
            source_language, target_language, status="approved"
        )
        return {t.source_term: t.target_term for t in terms}

    async def update(self, term_id: str, **kwargs) -> Optional[GlossaryTerm]:
        term = await self.get_by_id(term_id)
        if term is None:
            return None
        for key, value in kwargs.items():
            if hasattr(term, key):
                setattr(term, key, value)
        await self._session.flush()
        return term

    async def delete(self, term_id: str) -> bool:
        stmt = delete(GlossaryTerm).where(GlossaryTerm.id == term_id)
        result = await self._session.execute(stmt)
        return result.rowcount > 0
