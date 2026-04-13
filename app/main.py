from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import OUTPUTS_DIR, UPLOADS_DIR, get_settings
from app.db.session import create_tables


@asynccontextmanager
async def lifespan(app: FastAPI):
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    await create_tables()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="AI Document Translator",
        version="0.1.0",
        lifespan=lifespan,
    )

    templates_dir = Path(__file__).parent / "templates"
    static_dir = Path(__file__).parent / "static"

    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    from app.api.routes import glossary, history, languages, pages, translations

    # API routes
    app.include_router(translations.router)
    app.include_router(glossary.router)
    app.include_router(languages.router)
    app.include_router(history.router)

    # HTML page routes
    app.include_router(pages.router)

    return app


app = create_app()
