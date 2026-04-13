import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile,
)
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import SegmentDetail, TranslationStatus
from app.config import OUTPUTS_DIR, UPLOADS_DIR, get_settings
from app.core.translation_pipeline import TranslationPipeline
from app.db.repositories.translation_repo import TranslationRepository
from app.db.session import get_session
from app.models.translation import Translation

router = APIRouter(prefix="/api/translations", tags=["translations"])


async def _get_db():
    async for session in get_session():
        yield session


@router.post("", status_code=202)
async def create_translation(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    source_language: str = Form(...),
    target_language: str = Form(...),
    ai_provider: str = Form(default="claude"),
    ai_model: str = Form(default=None),
    db: AsyncSession = Depends(_get_db),
):
    settings = get_settings()
    model = ai_model or settings.default_model
    translation_id = str(uuid.uuid4())

    upload_dir = UPLOADS_DIR / translation_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    file_path = upload_dir / file.filename

    content = await file.read()
    file_path.write_bytes(content)

    repo = TranslationRepository(db)
    translation = Translation(
        id=translation_id,
        source_filename=file.filename,
        source_language=source_language,
        target_language=target_language,
        status="uploading",
        ai_provider=ai_provider,
        ai_model=model,
        source_path=str(file_path),
    )
    await repo.create(translation)
    await db.commit()

    background_tasks.add_task(
        TranslationPipeline.run,
        translation_id=translation_id,
        file_path=str(file_path),
        source_language=source_language,
        target_language=target_language,
        ai_provider=ai_provider,
        ai_model=model,
    )

    return {"id": translation_id, "status": "uploading"}


@router.get("/{translation_id}", response_model=TranslationStatus)
async def get_translation(
    translation_id: str,
    db: AsyncSession = Depends(_get_db),
):
    repo = TranslationRepository(db)
    translation = await repo.get_by_id(translation_id)
    if translation is None:
        raise HTTPException(status_code=404, detail="Translation not found")
    return translation


@router.get("/{translation_id}/segments", response_model=list[SegmentDetail])
async def get_segments(
    translation_id: str,
    db: AsyncSession = Depends(_get_db),
):
    repo = TranslationRepository(db)
    translation = await repo.get_by_id(translation_id)
    if translation is None:
        raise HTTPException(status_code=404, detail="Translation not found")
    return translation.segments


@router.get("/{translation_id}/download")
async def download_translation(
    translation_id: str,
    db: AsyncSession = Depends(_get_db),
):
    repo = TranslationRepository(db)
    translation = await repo.get_by_id(translation_id)
    if translation is None:
        raise HTTPException(status_code=404, detail="Translation not found")
    if translation.status != "complete":
        raise HTTPException(status_code=400, detail="Translation not complete")
    if not translation.output_path:
        raise HTTPException(status_code=404, detail="Output file not found")

    output_path = Path(translation.output_path)
    if not output_path.exists():
        raise HTTPException(status_code=404, detail="Output file missing from disk")

    return FileResponse(
        path=str(output_path),
        filename=translation.source_filename,
        media_type="application/octet-stream",
    )


@router.post("/{translation_id}/retry", status_code=202)
async def retry_translation(
    translation_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(_get_db),
):
    repo = TranslationRepository(db)
    translation = await repo.get_by_id(translation_id)
    if translation is None:
        raise HTTPException(status_code=404, detail="Translation not found")

    await repo.update_status(translation_id, "translating", progress=0.0)
    await db.commit()

    background_tasks.add_task(
        TranslationPipeline.run,
        translation_id=translation_id,
        file_path=translation.source_path,
        source_language=translation.source_language,
        target_language=translation.target_language,
        ai_provider=translation.ai_provider,
        ai_model=translation.ai_model,
    )

    return {"id": translation_id, "status": "translating"}
