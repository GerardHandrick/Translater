"""Tests for the plain text parser."""

import pytest
from pathlib import Path

from app.parsers.plaintext_parser import PlainTextParser


@pytest.fixture
def parser():
    return PlainTextParser()


@pytest.fixture
def sample_file(tmp_path):
    file_path = tmp_path / "sample.txt"
    file_path.write_text(
        "Hello world.\n\nThis is a test document.\n\nIt has three paragraphs.",
        encoding="utf-8",
    )
    return file_path


class TestPlainTextExtract:
    def test_extracts_paragraphs(self, parser, sample_file):
        doc = parser.extract(sample_file)
        assert len(doc.segments) == 3

    def test_segment_ids_are_sequential(self, parser, sample_file):
        doc = parser.extract(sample_file)
        ids = [s.id for s in doc.segments]
        assert ids == ["para.0", "para.1", "para.2"]

    def test_segment_text_content(self, parser, sample_file):
        doc = parser.extract(sample_file)
        assert doc.segments[0].text == "Hello world."
        assert doc.segments[1].text == "This is a test document."
        assert doc.segments[2].text == "It has three paragraphs."

    def test_all_segments_are_translatable(self, parser, sample_file):
        doc = parser.extract(sample_file)
        assert all(s.translatable for s in doc.segments)

    def test_empty_file_returns_no_segments(self, parser, tmp_path):
        file_path = tmp_path / "empty.txt"
        file_path.write_text("", encoding="utf-8")
        doc = parser.extract(file_path)
        assert len(doc.segments) == 0

    def test_blank_paragraphs_are_skipped(self, parser, tmp_path):
        file_path = tmp_path / "blanks.txt"
        file_path.write_text("Hello\n\n\n\nWorld", encoding="utf-8")
        doc = parser.extract(file_path)
        texts = [s.text for s in doc.segments]
        assert "Hello" in texts
        assert "World" in texts

    def test_raw_handle_holds_original_content(self, parser, sample_file):
        doc = parser.extract(sample_file)
        assert "Hello world." in doc.raw_handle


class TestPlainTextReconstruct:
    def test_reconstruct_with_translations(self, parser, sample_file, tmp_path):
        doc = parser.extract(sample_file)
        translations = {
            "para.0": "Hola mundo.",
            "para.1": "Este es un documento de prueba.",
            "para.2": "Tiene tres parrafos.",
        }
        output = tmp_path / "output.txt"
        result = parser.reconstruct(doc, translations, output)

        assert result.exists()
        content = result.read_text(encoding="utf-8")
        assert "Hola mundo." in content
        assert "Este es un documento de prueba." in content

    def test_partial_translations_preserve_originals(self, parser, sample_file, tmp_path):
        doc = parser.extract(sample_file)
        translations = {"para.0": "Hola mundo."}
        output = tmp_path / "output.txt"
        result = parser.reconstruct(doc, translations, output)

        content = result.read_text(encoding="utf-8")
        assert "Hola mundo." in content
        assert "This is a test document." in content

    def test_empty_translations_returns_original(self, parser, sample_file, tmp_path):
        doc = parser.extract(sample_file)
        output = tmp_path / "output.txt"
        parser.reconstruct(doc, {}, output)
        content = output.read_text(encoding="utf-8")
        assert "Hello world." in content


class TestPlainTextSupportedExtensions:
    def test_supports_txt(self, parser):
        assert ".txt" in parser.supported_extensions()
