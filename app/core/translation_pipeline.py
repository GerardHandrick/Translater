"""
Translation pipeline orchestrator.

Manages the 10-step translation flow:
1. Receive & Validate -> 2. Parse & Extract -> 3. Load Glossary -> 4. Chunk Segments
5. Forward Translation -> 6. Back Translation -> 7. Scoring -> 8. Refinement
9. Glossary Suggestions -> 10. Reconstruct File
"""

import asyncio
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from app.config import OUTPUTS_DIR, get_settings
from app.db.session import _get_session_factory
from app.models.quality_score import QualityScore
from app.models.translation import Translation, TranslationSegment

logger = logging.getLogger(__name__)


class TranslationPipeline:
    @staticmethod
    async def run(
        translation_id: str,
        file_path: str,
        source_language: str,
        target_language: str,
        ai_provider: str,
        ai_model: str,
    ) -> None:
        """Execute the full translation pipeline as a background task."""
        settings = get_settings()
        session_factory = _get_session_factory()

        async with session_factory() as session:
            try:
                from app.db.repositories.translation_repo import TranslationRepository
                from app.db.repositories.glossary_repo import GlossaryRepository

                repo = TranslationRepository(session)
                glossary_repo = GlossaryRepository(session)

                # Step 1-2: Parse & Extract
                await repo.update_status(translation_id, "parsing")
                await session.commit()

                from app.parsers.registry import get_parser

                parser = get_parser(file_path)
                document = parser.extract(Path(file_path))

                segments = [
                    TranslationSegment(
                        translation_id=translation_id,
                        segment_key=seg.id,
                        source_text=seg.text,
                    )
                    for seg in document.segments
                    if seg.translatable
                ]

                await repo.add_segments(segments)
                await repo.update_status(
                    translation_id, "translating", segment_count=len(segments)
                )
                await session.commit()

                if not segments:
                    await repo.update_status(
                        translation_id,
                        "complete",
                        progress=1.0,
                        completed_at=datetime.now(timezone.utc),
                    )
                    await session.commit()
                    return

                # Step 3: Load Glossary
                glossary = await glossary_repo.get_approved_terms(
                    source_language, target_language
                )

                # Step 4: Chunk segments
                from app.core.chunker import chunk_segments

                chunks = chunk_segments(
                    [s for s in document.segments if s.translatable]
                )

                # Step 5: Forward Translation
                from app.ai.base import TranslationRequest
                from app.ai.provider_factory import create_provider

                provider = create_provider(ai_provider, ai_model)
                total_steps = len(chunks) * 3  # forward + back + scoring
                completed_steps = 0

                translations_map: dict[str, str] = {}

                sem = asyncio.Semaphore(settings.max_concurrent_chunks)

                async def translate_chunk(chunk_segments_list):
                    nonlocal completed_steps
                    async with sem:
                        for seg in chunk_segments_list:
                            context_parts = [
                                s.text
                                for s in chunk_segments_list
                                if s.id != seg.id
                            ]
                            context = " ".join(context_parts[:3])

                            request = TranslationRequest(
                                text=seg.text,
                                source_language=source_language,
                                target_language=target_language,
                                context=context,
                                glossary_terms=glossary,
                            )
                            response = await provider.translate(request)
                            translations_map[seg.id] = response.translated_text

                        completed_steps += 1
                        progress = completed_steps / total_steps
                        await repo.update_status(
                            translation_id, "translating", progress=progress
                        )
                        await session.commit()

                tasks = [translate_chunk(chunk) for chunk in chunks]
                await asyncio.gather(*tasks)

                # Update segments with translations
                translation = await repo.get_by_id(translation_id)
                for seg in translation.segments:
                    if seg.segment_key in translations_map:
                        seg.translated_text = translations_map[seg.segment_key]
                await session.commit()

                # Step 6: Back Translation
                back_translations_map: dict[str, str] = {}

                async def back_translate_chunk(chunk_segments_list):
                    nonlocal completed_steps
                    async with sem:
                        for seg in chunk_segments_list:
                            translated = translations_map.get(seg.id, "")
                            if not translated:
                                continue

                            request = TranslationRequest(
                                text=translated,
                                source_language=target_language,
                                target_language=source_language,
                                context="",
                                glossary_terms={},
                            )
                            response = await provider.back_translate(request)
                            back_translations_map[seg.id] = (
                                response.translated_text
                            )

                        completed_steps += 1
                        progress = completed_steps / total_steps
                        await repo.update_status(
                            translation_id, "translating", progress=progress
                        )
                        await session.commit()

                tasks = [back_translate_chunk(chunk) for chunk in chunks]
                await asyncio.gather(*tasks)

                # Update segments with back-translations
                translation = await repo.get_by_id(translation_id)
                for seg in translation.segments:
                    if seg.segment_key in back_translations_map:
                        seg.back_translated_text = back_translations_map[
                            seg.segment_key
                        ]
                await session.commit()

                # Step 7: Scoring
                await repo.update_status(translation_id, "scoring")
                await session.commit()

                from app.core.quality_scorer import QualityScorer

                scorer = QualityScorer(provider)
                segment_scores = []

                for seg in translation.segments:
                    if seg.translated_text and seg.source_text:
                        score = await scorer.score_segment(
                            original=seg.source_text,
                            translated=seg.translated_text,
                            back_translated=seg.back_translated_text or "",
                            glossary=glossary,
                        )
                        seg.score = score.overall
                        seg.score_details = json.dumps(score.to_dict())
                        segment_scores.append(score)

                completed_steps += len(chunks)
                await session.commit()

                # Aggregate scores
                doc_score = scorer.aggregate_scores(segment_scores)
                quality = QualityScore(
                    translation_id=translation_id,
                    back_translation_consistency=doc_score.back_translation_consistency,
                    glossary_adherence=doc_score.glossary_adherence,
                    fluency_score=doc_score.fluency_score,
                    semantic_preservation=doc_score.semantic_preservation,
                    formatting_integrity=doc_score.formatting_integrity,
                    overall_score=doc_score.overall,
                )
                session.add(quality)
                await session.commit()

                # Step 8: Refinement (conditional)
                low_score_segments = [
                    seg
                    for seg in translation.segments
                    if seg.score is not None
                    and seg.score < settings.quality_threshold
                ]

                for pass_num in range(settings.max_refinement_passes):
                    if not low_score_segments:
                        break

                    for seg in low_score_segments:
                        correction_context = (
                            f"Original: {seg.source_text}\n"
                            f"Previous translation: {seg.translated_text}\n"
                            f"Back-translation: {seg.back_translated_text}\n"
                            f"Score: {seg.score}/100\n"
                            f"Please improve this translation."
                        )

                        request = TranslationRequest(
                            text=seg.source_text,
                            source_language=source_language,
                            target_language=target_language,
                            context=correction_context,
                            glossary_terms=glossary,
                            instructions="This is a refinement pass. The previous translation scored poorly. Please provide an improved translation.",
                        )
                        response = await provider.translate(request)
                        seg.translated_text = response.translated_text
                        seg.pass_number = pass_num + 2

                        # Re-score
                        new_score = await scorer.score_segment(
                            original=seg.source_text,
                            translated=seg.translated_text,
                            back_translated=seg.back_translated_text or "",
                            glossary=glossary,
                        )
                        seg.score = new_score.overall
                        seg.score_details = json.dumps(new_score.to_dict())

                    await session.commit()

                    low_score_segments = [
                        seg
                        for seg in low_score_segments
                        if seg.score is not None
                        and seg.score < settings.quality_threshold
                    ]

                # Step 9: Glossary Suggestions
                from app.core.glossary_enforcer import GlossaryEnforcer

                enforcer = GlossaryEnforcer(provider)
                all_source = " ".join(
                    seg.source_text for seg in translation.segments
                )
                all_translated = " ".join(
                    seg.translated_text
                    for seg in translation.segments
                    if seg.translated_text
                )

                suggestions = await enforcer.suggest_terms(
                    source_text=all_source,
                    translated_text=all_translated,
                    source_language=source_language,
                    target_language=target_language,
                )

                from app.models.glossary import GlossaryTerm

                for suggestion in suggestions:
                    existing = await glossary_repo.list_by_language_pair(
                        source_language, target_language
                    )
                    existing_terms = {t.source_term.lower() for t in existing}
                    if suggestion["source_term"].lower() not in existing_terms:
                        term = GlossaryTerm(
                            source_language=source_language,
                            target_language=target_language,
                            source_term=suggestion["source_term"],
                            target_term=suggestion["target_term"],
                            status="suggested",
                            suggested_by=translation_id,
                            context=suggestion.get("context", ""),
                        )
                        session.add(term)

                await session.commit()

                # Step 10: Reconstruct File
                output_dir = OUTPUTS_DIR / translation_id
                output_dir.mkdir(parents=True, exist_ok=True)
                source_filename = Path(file_path).name
                output_path = output_dir / source_filename

                final_translations = {
                    seg.segment_key: seg.translated_text
                    for seg in translation.segments
                    if seg.translated_text
                }

                parser.reconstruct(document, final_translations, output_path)

                # Recalculate final overall score
                final_scores = [
                    seg.score
                    for seg in translation.segments
                    if seg.score is not None
                ]
                final_overall = (
                    sum(final_scores) / len(final_scores)
                    if final_scores
                    else None
                )

                await repo.update_status(
                    translation_id,
                    "complete",
                    progress=1.0,
                    overall_score=final_overall,
                    output_path=str(output_path),
                    completed_at=datetime.now(timezone.utc),
                )
                await session.commit()

                logger.info(
                    f"Translation {translation_id} complete. "
                    f"Score: {final_overall}"
                )

            except Exception as e:
                logger.exception(f"Translation {translation_id} failed: {e}")
                await repo.update_status(
                    translation_id, "failed", error_message=str(e)
                )
                await session.commit()
