from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.db.session import get_session


async def get_db() -> AsyncSession:
    async for session in get_session():
        yield session


def get_app_settings() -> Settings:
    return get_settings()
