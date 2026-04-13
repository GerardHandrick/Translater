"""Glossary enforcement and term suggestion logic."""

from __future__ import annotations

import json
import logging

from app.ai.base import AIProvider, TranslationRequest

logger = logging.getLogger(__name__)


class GlossaryEnforcer:
    """Handles glossary prompt injection, validation, and term suggestions."""

    def __init__(self, provider: AIProvider):
        self._provider = provider

    def build_prompt_section(self, glossary: dict[str, str]) -> str:
        """Format glossary terms as a prompt section for injection into the system prompt."""
        if not glossary:
            return ""

        lines = [
            "You MUST use these exact translations for the following terms:",
            "",
        ]
        for source, target in glossary.items():
            lines.append(f"  {source} -> {target}")

        return "\n".join(lines)

    def validate_output(
        self,
        source_text: str,
        translated_text: str,
        glossary: dict[str, str],
    ) -> list[dict]:
        """Check if all glossary source terms were translated using approved terms.

        Returns a list of violations, each with source_term, expected, and found info.
        """
        violations = []
        source_lower = source_text.lower()
        translated_lower = translated_text.lower()

        for source_term, target_term in glossary.items():
            if source_term.lower() in source_lower:
                if target_term.lower() not in translated_lower:
                    violations.append({
                        "source_term": source_term,
                        "expected_translation": target_term,
                        "found_in_source": True,
                        "found_in_translation": False,
                    })

        return violations

    async def suggest_terms(
        self,
        source_text: str,
        translated_text: str,
        source_language: str,
        target_language: str,
    ) -> list[dict]:
        """Ask AI to identify domain-specific terms that should be in the glossary.

        Returns list of dicts with source_term, target_term, context.
        """
        prompt = (
            f"Analyze this {source_language} text and its {target_language} translation. "
            f"Identify 3-10 domain-specific or technical terms that should be consistently "
            f"translated. For each term, provide the source term, the target translation used, "
            f"and a brief context note.\n\n"
            f"Respond in JSON format only:\n"
            f'[{{"source_term": "...", "target_term": "...", "context": "..."}}]\n\n'
            f"Source text ({source_language}):\n{source_text[:2000]}\n\n"
            f"Translation ({target_language}):\n{translated_text[:2000]}"
        )

        try:
            request = TranslationRequest(
                text=prompt,
                source_language=source_language,
                target_language=target_language,
            )
            response = await self._provider.translate(request)

            # Parse the JSON response
            text = response.translated_text.strip()
            # Handle markdown code blocks
            if text.startswith("```"):
                text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()

            suggestions = json.loads(text)
            if isinstance(suggestions, list):
                return [
                    s
                    for s in suggestions
                    if isinstance(s, dict)
                    and "source_term" in s
                    and "target_term" in s
                ]
        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f"Failed to parse glossary suggestions: {e}")

        return []
