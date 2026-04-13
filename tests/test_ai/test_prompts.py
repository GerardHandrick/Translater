"""Tests for prompt templates."""

import pytest

from app.ai.prompts.translate import (
    build_system_prompt,
    build_back_translate_prompt,
    build_score_prompt,
)


class TestBuildSystemPrompt:
    def test_includes_languages(self):
        result = build_system_prompt("English", "Spanish")
        assert "English" in result
        assert "Spanish" in result

    def test_includes_glossary_terms(self):
        result = build_system_prompt(
            "English", "Spanish",
            glossary_terms={"database": "base de datos"},
        )
        assert "database -> base de datos" in result
        assert "MUST" in result

    def test_no_glossary_section_when_empty(self):
        result = build_system_prompt("English", "Spanish", glossary_terms=None)
        assert "MUST" not in result

    def test_includes_instructions(self):
        result = build_system_prompt(
            "English", "Spanish",
            instructions="Use formal register",
        )
        assert "Use formal register" in result


class TestBuildBackTranslatePrompt:
    def test_includes_languages(self):
        result = build_back_translate_prompt("Spanish", "English")
        assert "Spanish" in result
        assert "English" in result


class TestBuildScorePrompt:
    def test_mentions_fluency(self):
        result = build_score_prompt()
        assert "Fluency" in result

    def test_mentions_semantic(self):
        result = build_score_prompt()
        assert "Semantic" in result

    def test_requests_json(self):
        result = build_score_prompt()
        assert "JSON" in result
