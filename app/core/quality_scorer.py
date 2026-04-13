"""Quality scoring system for translations.

Computes 5 weighted metrics per segment and aggregates to a document score.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.ai.base import AIProvider, ScoreRequest


@dataclass
class SegmentScore:
    back_translation_consistency: float = 0.0
    glossary_adherence: float = 0.0
    fluency_score: float = 0.0
    semantic_preservation: float = 0.0
    formatting_integrity: float = 0.0
    overall: float = 0.0

    # Weights for the weighted average
    WEIGHTS: dict[str, float] = field(
        default_factory=lambda: {
            "back_translation_consistency": 0.35,
            "glossary_adherence": 0.20,
            "fluency_score": 0.15,
            "semantic_preservation": 0.20,
            "formatting_integrity": 0.10,
        },
        repr=False,
    )

    def compute_overall(self) -> float:
        self.overall = (
            self.back_translation_consistency * self.WEIGHTS["back_translation_consistency"]
            + self.glossary_adherence * self.WEIGHTS["glossary_adherence"]
            + self.fluency_score * self.WEIGHTS["fluency_score"]
            + self.semantic_preservation * self.WEIGHTS["semantic_preservation"]
            + self.formatting_integrity * self.WEIGHTS["formatting_integrity"]
        )
        return self.overall

    def to_dict(self) -> dict:
        return {
            "back_translation_consistency": self.back_translation_consistency,
            "glossary_adherence": self.glossary_adherence,
            "fluency_score": self.fluency_score,
            "semantic_preservation": self.semantic_preservation,
            "formatting_integrity": self.formatting_integrity,
            "overall": self.overall,
        }


class QualityScorer:
    """Computes translation quality scores using multiple metrics."""

    def __init__(self, provider: AIProvider):
        self._provider = provider

    async def score_segment(
        self,
        original: str,
        translated: str,
        back_translated: str,
        glossary: dict[str, str],
    ) -> SegmentScore:
        score = SegmentScore()

        # 1. Back-translation consistency (Levenshtein-based)
        score.back_translation_consistency = (
            self._compute_similarity(original, back_translated) * 100
        )

        # 2. Glossary adherence
        score.glossary_adherence = self._check_glossary(
            original, translated, glossary
        )

        # 3 & 4. AI-based fluency and semantic scores
        ai_scores = await self._get_ai_scores(
            original, translated, back_translated
        )
        score.fluency_score = ai_scores.fluency * 10  # 0-10 -> 0-100
        score.semantic_preservation = ai_scores.semantic_preservation * 10

        # 5. Formatting integrity
        score.formatting_integrity = self._check_formatting(
            original, translated
        )

        score.compute_overall()
        return score

    def aggregate_scores(self, segment_scores: list[SegmentScore]) -> SegmentScore:
        if not segment_scores:
            return SegmentScore()

        n = len(segment_scores)
        aggregated = SegmentScore(
            back_translation_consistency=sum(
                s.back_translation_consistency for s in segment_scores
            ) / n,
            glossary_adherence=sum(
                s.glossary_adherence for s in segment_scores
            ) / n,
            fluency_score=sum(s.fluency_score for s in segment_scores) / n,
            semantic_preservation=sum(
                s.semantic_preservation for s in segment_scores
            ) / n,
            formatting_integrity=sum(
                s.formatting_integrity for s in segment_scores
            ) / n,
        )
        aggregated.compute_overall()
        return aggregated

    @staticmethod
    def _compute_similarity(text_a: str, text_b: str) -> float:
        """Compute normalized Levenshtein similarity between two strings."""
        if not text_a and not text_b:
            return 1.0
        if not text_a or not text_b:
            return 0.0

        a_lower = text_a.lower().strip()
        b_lower = text_b.lower().strip()

        if a_lower == b_lower:
            return 1.0

        len_a = len(a_lower)
        len_b = len(b_lower)

        # Use two-row approach for memory efficiency
        prev = list(range(len_b + 1))
        curr = [0] * (len_b + 1)

        for i in range(1, len_a + 1):
            curr[0] = i
            for j in range(1, len_b + 1):
                cost = 0 if a_lower[i - 1] == b_lower[j - 1] else 1
                curr[j] = min(
                    prev[j] + 1,       # deletion
                    curr[j - 1] + 1,   # insertion
                    prev[j - 1] + cost  # substitution
                )
            prev, curr = curr, prev

        distance = prev[len_b]
        max_len = max(len_a, len_b)
        return 1.0 - (distance / max_len)

    @staticmethod
    def _check_glossary(
        original: str,
        translated: str,
        glossary: dict[str, str],
    ) -> float:
        """Check what percentage of glossary terms were correctly applied."""
        if not glossary:
            return 100.0

        applicable = 0
        correct = 0

        original_lower = original.lower()
        translated_lower = translated.lower()

        for source_term, target_term in glossary.items():
            if source_term.lower() in original_lower:
                applicable += 1
                if target_term.lower() in translated_lower:
                    correct += 1

        if applicable == 0:
            return 100.0

        return (correct / applicable) * 100

    async def _get_ai_scores(
        self,
        original: str,
        translated: str,
        back_translated: str,
    ) -> "ScoreResponse":
        """Get AI-evaluated fluency and semantic preservation scores."""
        from app.ai.base import ScoreRequest, ScoreResponse

        request = ScoreRequest(
            original=original,
            translated=translated,
            back_translated=back_translated,
            source_language="",  # Not needed for scoring prompt
            target_language="",
        )
        return await self._provider.score_translation(request)

    @staticmethod
    def _check_formatting(original: str, translated: str) -> float:
        """Check if numbers, dates, URLs, and special formatting survived."""
        checks_passed = 0
        total_checks = 0

        # Check numbers are preserved
        original_numbers = set(re.findall(r'\d+(?:\.\d+)?', original))
        translated_numbers = set(re.findall(r'\d+(?:\.\d+)?', translated))
        if original_numbers:
            total_checks += 1
            if original_numbers.issubset(translated_numbers):
                checks_passed += 1

        # Check URLs are preserved
        url_pattern = r'https?://\S+'
        original_urls = set(re.findall(url_pattern, original))
        translated_urls = set(re.findall(url_pattern, translated))
        if original_urls:
            total_checks += 1
            if original_urls == translated_urls:
                checks_passed += 1

        # Check email addresses are preserved
        email_pattern = r'[\w.-]+@[\w.-]+\.\w+'
        original_emails = set(re.findall(email_pattern, original))
        translated_emails = set(re.findall(email_pattern, translated))
        if original_emails:
            total_checks += 1
            if original_emails == translated_emails:
                checks_passed += 1

        if total_checks == 0:
            return 100.0

        return (checks_passed / total_checks) * 100
