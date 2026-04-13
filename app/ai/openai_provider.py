"""OpenAI AI provider implementation."""

from __future__ import annotations

import json
import logging

import openai

from app.ai.base import (
    AIProvider,
    ScoreRequest,
    ScoreResponse,
    TranslationRequest,
    TranslationResponse,
)
from app.ai.prompts.translate import (
    build_back_translate_prompt,
    build_score_prompt,
    build_system_prompt,
)

logger = logging.getLogger(__name__)


class OpenAIProvider:
    """AIProvider implementation using OpenAI's API."""

    def __init__(self, api_key: str, model: str = "gpt-4o"):
        self._client = openai.AsyncOpenAI(api_key=api_key)
        self._model = model

    async def translate(self, request: TranslationRequest) -> TranslationResponse:
        system = build_system_prompt(
            source_language=request.source_language,
            target_language=request.target_language,
            glossary_terms=request.glossary_terms or None,
            instructions=request.instructions,
        )

        user_content = request.text
        if request.context:
            user_content = (
                f"[Context: {request.context}]\n\n"
                f"Translate the following text:\n{request.text}"
            )

        response = await self._client.chat.completions.create(
            model=self._model,
            max_tokens=4096,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user_content},
            ],
        )

        translated = response.choices[0].message.content.strip()

        return TranslationResponse(
            translated_text=translated,
            provider="openai",
            model=self._model,
            token_usage={
                "input": response.usage.prompt_tokens,
                "output": response.usage.completion_tokens,
            },
            raw_response=response,
        )

    async def back_translate(self, request: TranslationRequest) -> TranslationResponse:
        system = build_back_translate_prompt(
            source_language=request.source_language,
            target_language=request.target_language,
        )

        response = await self._client.chat.completions.create(
            model=self._model,
            max_tokens=4096,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": request.text},
            ],
        )

        translated = response.choices[0].message.content.strip()

        return TranslationResponse(
            translated_text=translated,
            provider="openai",
            model=self._model,
            token_usage={
                "input": response.usage.prompt_tokens,
                "output": response.usage.completion_tokens,
            },
            raw_response=response,
        )

    async def score_translation(self, request: ScoreRequest) -> ScoreResponse:
        system = build_score_prompt()
        user_content = (
            f"Original ({request.source_language}): {request.original}\n\n"
            f"Translation ({request.target_language}): {request.translated}\n\n"
            f"Back-translation ({request.source_language}): {request.back_translated}"
        )

        response = await self._client.chat.completions.create(
            model=self._model,
            max_tokens=256,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user_content},
            ],
        )

        try:
            result = json.loads(response.choices[0].message.content.strip())
            return ScoreResponse(
                fluency=float(result.get("fluency", 5.0)),
                semantic_preservation=float(
                    result.get("semantic_preservation", 5.0)
                ),
                raw_response=response,
            )
        except (json.JSONDecodeError, KeyError, TypeError):
            logger.warning("Failed to parse score response, using defaults")
            return ScoreResponse(
                fluency=5.0,
                semantic_preservation=5.0,
                raw_response=response,
            )
