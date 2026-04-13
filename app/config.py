from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = BASE_DIR / "storage"
UPLOADS_DIR = STORAGE_DIR / "uploads"
OUTPUTS_DIR = STORAGE_DIR / "outputs"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # AI Providers
    claude_api_key: str = ""
    openai_api_key: str = ""
    default_provider: Literal["claude", "openai"] = "claude"
    default_model: str = "claude-sonnet-4-20250514"

    # Database
    sqlite_url: str = f"sqlite+aiosqlite:///{STORAGE_DIR / 'translator.db'}"

    # Translation settings
    max_concurrent_chunks: int = 5
    quality_threshold: float = 70.0
    max_refinement_passes: int = 2

    # Server
    host: str = "0.0.0.0"
    port: int = 8000


def get_settings() -> Settings:
    return Settings()
