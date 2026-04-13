"""Tests for the Markdown parser."""

import pytest
from pathlib import Path

from app.parsers.markdown_parser import MarkdownParser


@pytest.fixture
def parser():
    return MarkdownParser()


@pytest.fixture
def sample_md(tmp_path):
    content = "# Hello World\n\nThis is a paragraph.\n\n```python\nprint('hello')\n```\n\nAnother paragraph."
    file_path = tmp_path / "doc.md"
    file_path.write_text(content, encoding="utf-8")
    return file_path


class TestMarkdownExtract:
    def test_extracts_text_blocks(self, parser, sample_md):
        doc = parser.extract(sample_md)
        translatable = [s for s in doc.segments if s.translatable]
        texts = [s.text for s in translatable]
        assert "# Hello World" in texts
        assert "This is a paragraph." in texts
        assert "Another paragraph." in texts

    def test_code_blocks_not_translatable(self, parser, sample_md):
        doc = parser.extract(sample_md)
        code_blocks = [s for s in doc.segments if not s.translatable]
        assert len(code_blocks) >= 1
        assert any("print" in s.text for s in code_blocks)


class TestMarkdownReconstruct:
    def test_reconstruct_preserves_code_blocks(self, parser, sample_md, tmp_path):
        doc = parser.extract(sample_md)
        translations = {
            "block.0": "# Hola Mundo",
            "block.1": "Este es un parrafo.",
            "block.3": "Otro parrafo.",
        }
        output = tmp_path / "output.md"
        parser.reconstruct(doc, translations, output)

        content = output.read_text(encoding="utf-8")
        assert "# Hola Mundo" in content
        assert "print('hello')" in content  # Code preserved
