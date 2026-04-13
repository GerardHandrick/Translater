"""Server-rendered HTML page routes."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.routes.languages import SUPPORTED_LANGUAGES
from app.db.repositories.translation_repo import TranslationRepository
from app.db.session import get_session

router = APIRouter(tags=["pages"])
templates = Jinja2Templates(directory=str(Path(__file__).parent.parent.parent / "templates"))


async def _get_db():
    async for session in get_session():
        yield session


@router.get("/", response_class=HTMLResponse)
async def upload_page(request: Request):
    return templates.TemplateResponse(
        request, "index.html", {"languages": SUPPORTED_LANGUAGES}
    )


@router.get("/translations/{translation_id}", response_class=HTMLResponse)
async def translation_status_page(
    request: Request,
    translation_id: str,
    db: AsyncSession = Depends(_get_db),
):
    repo = TranslationRepository(db)
    translation = await repo.get_by_id(translation_id)
    if translation is None:
        return HTMLResponse(content="Translation not found", status_code=404)

    translation_data = {
        "id": translation.id,
        "source_filename": translation.source_filename,
        "source_language": translation.source_language,
        "target_language": translation.target_language,
        "status": translation.status,
        "progress": translation.progress,
        "ai_provider": translation.ai_provider,
        "ai_model": translation.ai_model,
        "overall_score": translation.overall_score,
        "error_message": translation.error_message,
        "segment_count": translation.segment_count,
    }

    return templates.TemplateResponse(
        request,
        "status.html",
        {
            "translation": translation,
            "translation_json": json.dumps(translation_data),
        },
    )


@router.get("/history", response_class=HTMLResponse)
async def history_page(
    request: Request,
    db: AsyncSession = Depends(_get_db),
):
    repo = TranslationRepository(db)
    translations = await repo.list_recent(limit=50)
    return templates.TemplateResponse(
        request, "history.html", {"translations": translations}
    )


@router.get("/glossary", response_class=HTMLResponse)
async def glossary_page(request: Request):
    return templates.TemplateResponse(
        request, "glossary.html", {"languages": SUPPORTED_LANGUAGES}
    )
