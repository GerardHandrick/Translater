from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import GlossaryTermCreate, GlossaryTermResponse, GlossaryTermUpdate
from app.db.repositories.glossary_repo import GlossaryRepository
from app.db.session import get_session
from app.models.glossary import GlossaryTerm

router = APIRouter(prefix="/api/glossary", tags=["glossary"])


async def _get_db():
    async for session in get_session():
        yield session


@router.get("", response_model=list[GlossaryTermResponse])
async def list_glossary_terms(
    source_lang: str = Query(...),
    target_lang: str = Query(...),
    status: str = Query(default=None),
    db: AsyncSession = Depends(_get_db),
):
    repo = GlossaryRepository(db)
    terms = await repo.list_by_language_pair(source_lang, target_lang, status)
    return terms


@router.post("", response_model=GlossaryTermResponse, status_code=201)
async def create_glossary_term(
    data: GlossaryTermCreate,
    db: AsyncSession = Depends(_get_db),
):
    repo = GlossaryRepository(db)
    term = GlossaryTerm(
        source_language=data.source_language,
        target_language=data.target_language,
        source_term=data.source_term,
        target_term=data.target_term,
        status="approved",
        context=data.context,
    )
    await repo.create(term)
    await db.commit()
    return term


@router.put("/{term_id}", response_model=GlossaryTermResponse)
async def update_glossary_term(
    term_id: str,
    data: GlossaryTermUpdate,
    db: AsyncSession = Depends(_get_db),
):
    repo = GlossaryRepository(db)
    update_data = data.model_dump(exclude_none=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")
    term = await repo.update(term_id, **update_data)
    if term is None:
        raise HTTPException(status_code=404, detail="Term not found")
    await db.commit()
    return term


@router.delete("/{term_id}", status_code=204)
async def delete_glossary_term(
    term_id: str,
    db: AsyncSession = Depends(_get_db),
):
    repo = GlossaryRepository(db)
    deleted = await repo.delete(term_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Term not found")
    await db.commit()
