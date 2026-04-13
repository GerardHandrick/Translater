from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Translation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "translations"

    source_filename: Mapped[str] = mapped_column(String(500), nullable=False)
    source_language: Mapped[str] = mapped_column(String(50), nullable=False)
    target_language: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="uploading"
    )
    progress: Mapped[float] = mapped_column(Float, default=0.0)
    ai_provider: Mapped[str] = mapped_column(String(20), nullable=False)
    ai_model: Mapped[str] = mapped_column(String(100), nullable=False)
    overall_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    source_path: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    output_path: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    segment_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    segments: Mapped[list["TranslationSegment"]] = relationship(
        back_populates="translation", cascade="all, delete-orphan"
    )
    quality_score: Mapped[Optional["QualityScore"]] = relationship(
        back_populates="translation", cascade="all, delete-orphan", uselist=False
    )


class TranslationSegment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "translation_segments"

    translation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("translations.id"), nullable=False, index=True
    )
    segment_key: Mapped[str] = mapped_column(String(500), nullable=False)
    source_text: Mapped[str] = mapped_column(Text, nullable=False)
    translated_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    back_translated_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    pass_number: Mapped[int] = mapped_column(Integer, default=1)

    translation: Mapped["Translation"] = relationship(back_populates="segments")


# Avoid circular import - import at module level for type resolution
from app.models.quality_score import QualityScore  # noqa: E402
