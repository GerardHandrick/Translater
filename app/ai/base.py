"""Abstract base for AI translation providers.

Defines the Protocol that Claude and OpenAI providers must implement,
plus the shared request/response data classes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


@dataclass
class TranslationRequest:
    text: str
    source_language: str
    target_language: str
    context: str = ""
    glossary_terms: dict[str, str] = field(default_factory=dict)
    instructions: str = ""


@dataclass
class TranslationResponse:
    translated_text: str
    provider: str
    model: str
    token_usage: dict[str, int] = field(default_factory=dict)
    raw_response: Any = None


@dataclass
class ScoreRequest:
    original: str
    translated: str
    back_translated: str
    source_language: str
    target_language: str


@dataclass
class ScoreResponse:
    fluency: float  # 0-10
    semantic_preservation: float  # 0-10
    raw_response: Any = None


@runtime_checkable
class AIProvider(Protocol):
    """Interface that every AI translation provider must satisfy."""

    async def translate(self, request: TranslationRequest) -> TranslationResponse:
        """Translate text from source to target language."""
        ...

    async def back_translate(self, request: TranslationRequest) -> TranslationResponse:
        """Translate text back to source language for verification."""
        ...

    async def score_translation(
        self, request: ScoreRequest
    ) -> ScoreResponse:
        """Ask the AI to evaluate translation quality."""
        ...
