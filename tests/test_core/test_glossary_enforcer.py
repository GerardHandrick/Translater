"""Tests for the glossary enforcer."""

import pytest

from app.core.glossary_enforcer import GlossaryEnforcer


class TestBuildPromptSection:
    def test_empty_glossary_returns_empty(self):
        enforcer = GlossaryEnforcer.__new__(GlossaryEnforcer)
        result = enforcer.build_prompt_section({})
        assert result == ""

    def test_includes_all_terms(self):
        enforcer = GlossaryEnforcer.__new__(GlossaryEnforcer)
        result = enforcer.build_prompt_section({
            "database": "base de datos",
            "server": "servidor",
        })
        assert "database -> base de datos" in result
        assert "server -> servidor" in result
        assert "MUST" in result


class TestValidateOutput:
    def test_no_violations_when_terms_applied(self):
        enforcer = GlossaryEnforcer.__new__(GlossaryEnforcer)
        violations = enforcer.validate_output(
            source_text="The database is connected",
            translated_text="La base de datos esta conectada",
            glossary={"database": "base de datos"},
        )
        assert len(violations) == 0

    def test_violation_when_term_missing(self):
        enforcer = GlossaryEnforcer.__new__(GlossaryEnforcer)
        violations = enforcer.validate_output(
            source_text="The database is connected",
            translated_text="La BD esta conectada",
            glossary={"database": "base de datos"},
        )
        assert len(violations) == 1
        assert violations[0]["source_term"] == "database"

    def test_no_violations_when_source_term_absent(self):
        enforcer = GlossaryEnforcer.__new__(GlossaryEnforcer)
        violations = enforcer.validate_output(
            source_text="Hello world",
            translated_text="Hola mundo",
            glossary={"database": "base de datos"},
        )
        assert len(violations) == 0

    def test_case_insensitive_matching(self):
        enforcer = GlossaryEnforcer.__new__(GlossaryEnforcer)
        violations = enforcer.validate_output(
            source_text="The Database is ready",
            translated_text="La Base de Datos esta lista",
            glossary={"database": "base de datos"},
        )
        assert len(violations) == 0
