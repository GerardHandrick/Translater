"""Tests for the CSV parser."""

import pytest
from pathlib import Path

from app.parsers.csv_parser import CsvParser


@pytest.fixture
def parser():
    return CsvParser()


@pytest.fixture
def sample_csv(tmp_path):
    file_path = tmp_path / "data.csv"
    file_path.write_text(
        "Name,Description,Value\nAlice,A developer,100\nBob,A designer,200\n",
        encoding="utf-8",
    )
    return file_path


class TestCsvExtract:
    def test_extracts_text_cells(self, parser, sample_csv):
        doc = parser.extract(sample_csv)
        texts = [s.text for s in doc.segments]
        assert "Name" in texts
        assert "Alice" in texts
        assert "A developer" in texts

    def test_skips_numeric_cells(self, parser, sample_csv):
        doc = parser.extract(sample_csv)
        texts = [s.text for s in doc.segments]
        assert "100" not in texts
        assert "200" not in texts

    def test_segment_ids_contain_row_col(self, parser, sample_csv):
        doc = parser.extract(sample_csv)
        assert any("row" in s.id and "col" in s.id for s in doc.segments)

    def test_metadata_has_row_col(self, parser, sample_csv):
        doc = parser.extract(sample_csv)
        for seg in doc.segments:
            assert "row" in seg.metadata
            assert "col" in seg.metadata


class TestCsvReconstruct:
    def test_reconstruct_preserves_structure(self, parser, sample_csv, tmp_path):
        doc = parser.extract(sample_csv)
        translations = {"row0.col0": "Nombre", "row0.col1": "Descripcion"}
        output = tmp_path / "output.csv"
        parser.reconstruct(doc, translations, output)

        content = output.read_text(encoding="utf-8")
        assert "Nombre" in content
        assert "Descripcion" in content

    def test_numeric_columns_unchanged(self, parser, sample_csv, tmp_path):
        doc = parser.extract(sample_csv)
        output = tmp_path / "output.csv"
        parser.reconstruct(doc, {}, output)

        content = output.read_text(encoding="utf-8")
        assert "100" in content
        assert "200" in content
