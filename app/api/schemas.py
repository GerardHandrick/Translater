from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# --- Translation Schemas ---

class TranslationCreate(BaseModel):
    source_language: str = Field(..., min_length=2, max_length=50)
    target_language: str = Field(..., min_length=2, max_length=50)
    ai_provider: str = Field(default="claude", pattern="^(claude|openai)$")
    ai_model: Optional[str] = None
    compare_providers: bool = False


class TranslationStatus(BaseModel):
    id: str
    source_filename: str
    source_language: str
    target_language: str
    status: str
    progress: float
    ai_provider: str
    ai_model: str
    overall_score: Optional[float] = None
    error_message: Optional[str] = None
    segment_count: Optional[int] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class SegmentDetail(BaseModel):
    id: str
    segment_key: str
    source_text: str
    translated_text: Optional[str] = None
    back_translated_text: Optional[str] = None
    score: Optional[float] = None
    score_details: Optional[str] = None
    pass_number: int

    model_config = {"from_attributes": True}


# --- Glossary Schemas ---

class GlossaryTermCreate(BaseModel):
    source_language: str = Field(..., min_length=2, max_length=50)
    target_language: str = Field(..., min_length=2, max_length=50)
    source_term: str = Field(..., min_length=1, max_length=500)
    target_term: str = Field(..., min_length=1, max_length=500)
    context: Optional[str] = None


class GlossaryTermUpdate(BaseModel):
    target_term: Optional[str] = None
    status: Optional[str] = Field(None, pattern="^(approved|suggested|rejected)$")
    context: Optional[str] = None


class GlossaryTermResponse(BaseModel):
    id: str
    source_language: str
    target_language: str
    source_term: str
    target_term: str
    status: str
    context: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


# --- Quality Score Schemas ---

class QualityScoreResponse(BaseModel):
    back_translation_consistency: Optional[float] = None
    glossary_adherence: Optional[float] = None
    fluency_score: Optional[float] = None
    semantic_preservation: Optional[float] = None
    formatting_integrity: Optional[float] = None
    overall_score: Optional[float] = None

    model_config = {"from_attributes": True}


# --- Language Schemas ---

class LanguageInfo(BaseModel):
    code: str
    name: str
