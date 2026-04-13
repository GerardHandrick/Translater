"""Tests for the quality scoring system."""

import pytest

from app.core.quality_scorer import QualityScorer, SegmentScore


class TestSegmentScore:
    def test_compute_overall_with_perfect_scores(self):
        score = SegmentScore(
            back_translation_consistency=100.0,
            glossary_adherence=100.0,
            fluency_score=100.0,
            semantic_preservation=100.0,
            formatting_integrity=100.0,
        )
        result = score.compute_overall()
        assert result == 100.0

    def test_compute_overall_with_zero_scores(self):
        score = SegmentScore()
        result = score.compute_overall()
        assert result == 0.0

    def test_weights_sum_to_one(self):
        score = SegmentScore()
        total = sum(score.WEIGHTS.values())
        assert abs(total - 1.0) < 0.001

    def test_to_dict_contains_all_fields(self):
        score = SegmentScore(
            back_translation_consistency=80.0,
            glossary_adherence=90.0,
            fluency_score=85.0,
            semantic_preservation=88.0,
            formatting_integrity=100.0,
        )
        score.compute_overall()
        d = score.to_dict()
        assert "back_translation_consistency" in d
        assert "glossary_adherence" in d
        assert "fluency_score" in d
        assert "semantic_preservation" in d
        assert "formatting_integrity" in d
        assert "overall" in d


class TestSimilarity:
    def test_identical_strings(self):
        result = QualityScorer._compute_similarity("hello world", "hello world")
        assert result == 1.0

    def test_completely_different_strings(self):
        result = QualityScorer._compute_similarity("abc", "xyz")
        assert result < 0.5

    def test_similar_strings(self):
        result = QualityScorer._compute_similarity(
            "The cat sat on the mat",
            "The cat sits on the mat"
        )
        assert result > 0.8

    def test_case_insensitive(self):
        result = QualityScorer._compute_similarity("Hello", "hello")
        assert result == 1.0

    def test_empty_strings(self):
        assert QualityScorer._compute_similarity("", "") == 1.0
        assert QualityScorer._compute_similarity("hello", "") == 0.0
        assert QualityScorer._compute_similarity("", "hello") == 0.0


class TestGlossaryCheck:
    def test_all_terms_applied(self):
        result = QualityScorer._check_glossary(
            original="The database connection is ready",
            translated="La conexion de base de datos esta lista",
            glossary={"database": "base de datos", "connection": "conexion"},
        )
        assert result == 100.0

    def test_no_terms_applied(self):
        result = QualityScorer._check_glossary(
            original="The database connection",
            translated="Something completely different",
            glossary={"database": "base de datos"},
        )
        assert result == 0.0

    def test_empty_glossary(self):
        result = QualityScorer._check_glossary(
            original="Hello", translated="Hola", glossary={}
        )
        assert result == 100.0

    def test_glossary_terms_not_in_source(self):
        result = QualityScorer._check_glossary(
            original="Hello world",
            translated="Hola mundo",
            glossary={"database": "base de datos"},
        )
        assert result == 100.0


class TestFormattingCheck:
    def test_numbers_preserved(self):
        result = QualityScorer._check_formatting(
            original="There are 42 items costing $19.99",
            translated="Hay 42 articulos que cuestan $19.99",
        )
        assert result == 100.0

    def test_numbers_lost(self):
        result = QualityScorer._check_formatting(
            original="There are 42 items",
            translated="Hay muchos articulos",
        )
        assert result < 100.0

    def test_urls_preserved(self):
        result = QualityScorer._check_formatting(
            original="Visit https://example.com for details",
            translated="Visite https://example.com para detalles",
        )
        assert result == 100.0

    def test_no_special_formatting(self):
        result = QualityScorer._check_formatting(
            original="Hello world",
            translated="Hola mundo",
        )
        assert result == 100.0


class TestAggregateScores:
    def test_aggregate_empty_list(self):
        scorer = QualityScorer.__new__(QualityScorer)
        result = scorer.aggregate_scores([])
        assert result.overall == 0.0

    def test_aggregate_single_score(self):
        scorer = QualityScorer.__new__(QualityScorer)
        score = SegmentScore(
            back_translation_consistency=80.0,
            glossary_adherence=90.0,
            fluency_score=85.0,
            semantic_preservation=88.0,
            formatting_integrity=100.0,
        )
        score.compute_overall()

        result = scorer.aggregate_scores([score])
        assert result.back_translation_consistency == 80.0
        assert result.glossary_adherence == 90.0

    def test_aggregate_averages_correctly(self):
        scorer = QualityScorer.__new__(QualityScorer)
        s1 = SegmentScore(back_translation_consistency=80.0)
        s2 = SegmentScore(back_translation_consistency=60.0)

        result = scorer.aggregate_scores([s1, s2])
        assert result.back_translation_consistency == 70.0
