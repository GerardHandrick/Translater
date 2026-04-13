from typing import Optional

from sqlalchemy import Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class QualityScore(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "quality_scores"

    translation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("translations.id"), nullable=False, unique=True
    )
    back_translation_consistency: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    glossary_adherence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    fluency_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    semantic_preservation: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    formatting_integrity: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    overall_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    translation: Mapped["Translation"] = relationship(back_populates="quality_score")


from app.models.translation import Translation  # noqa: E402
