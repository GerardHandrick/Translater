"""Tests for the JSON parser."""

import json
import pytest
from pathlib import Path

from app.parsers.json_parser import JsonParser


@pytest.fixture
def parser():
    return JsonParser()


@pytest.fixture
def sample_json(tmp_path):
    data = {
        "title": "Hello World",
        "description": "A sample document",
        "items": [
            {"name": "Item One", "value": 42},
            {"name": "Item Two", "value": 99},
        ],
    }
    file_path = tmp_path / "data.json"
    file_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return file_path


class TestJsonExtract:
    def test_extracts_string_values(self, parser, sample_json):
        doc = parser.extract(sample_json)
        texts = [s.text for s in doc.segments]
        assert "Hello World" in texts
        assert "A sample document" in texts

    def test_extracts_nested_strings(self, parser, sample_json):
        doc = parser.extract(sample_json)
        texts = [s.text for s in doc.segments]
        assert "Item One" in texts
        assert "Item Two" in texts

    def test_skips_numeric_values(self, parser, sample_json):
        doc = parser.extract(sample_json)
        texts = [s.text for s in doc.segments]
        assert "42" not in texts

    def test_segment_ids_use_json_paths(self, parser, sample_json):
        doc = parser.extract(sample_json)
        ids = [s.id for s in doc.segments]
        assert "title" in ids
        assert "description" in ids
        assert "items[0].name" in ids


class TestJsonReconstruct:
    def test_reconstruct_preserves_structure(self, parser, sample_json, tmp_path):
        doc = parser.extract(sample_json)
        translations = {
            "title": "Hola Mundo",
            "description": "Un documento de ejemplo",
            "items[0].name": "Articulo Uno",
            "items[1].name": "Articulo Dos",
        }
        output = tmp_path / "output.json"
        parser.reconstruct(doc, translations, output)

        result = json.loads(output.read_text(encoding="utf-8"))
        assert result["title"] == "Hola Mundo"
        assert result["items"][0]["name"] == "Articulo Uno"
        assert result["items"][0]["value"] == 42  # Preserved

    def test_partial_translations(self, parser, sample_json, tmp_path):
        doc = parser.extract(sample_json)
        translations = {"title": "Hola Mundo"}
        output = tmp_path / "output.json"
        parser.reconstruct(doc, translations, output)

        result = json.loads(output.read_text(encoding="utf-8"))
        assert result["title"] == "Hola Mundo"
        assert result["description"] == "A sample document"
