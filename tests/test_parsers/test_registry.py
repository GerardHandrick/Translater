"""Tests for the parser registry."""

import pytest

from app.parsers.registry import get_parser, get_supported_extensions
from app.parsers.plaintext_parser import PlainTextParser
from app.parsers.csv_parser import CsvParser
from app.parsers.json_parser import JsonParser
from app.parsers.docx_parser import DocxParser
from app.parsers.xlsx_parser import XlsxParser


class TestGetParser:
    def test_returns_plaintext_for_txt(self):
        parser = get_parser("document.txt")
        assert isinstance(parser, PlainTextParser)

    def test_returns_csv_for_csv(self):
        parser = get_parser("data.csv")
        assert isinstance(parser, CsvParser)

    def test_returns_json_for_json(self):
        parser = get_parser("config.json")
        assert isinstance(parser, JsonParser)

    def test_returns_docx_for_docx(self):
        parser = get_parser("letter.docx")
        assert isinstance(parser, DocxParser)

    def test_returns_xlsx_for_xlsx(self):
        parser = get_parser("spreadsheet.xlsx")
        assert isinstance(parser, XlsxParser)

    def test_case_insensitive_extension(self):
        parser = get_parser("FILE.TXT")
        # Falls through since .TXT != .txt
        # Registry uses .lower() in get_parser
        assert isinstance(parser, PlainTextParser)

    def test_raises_for_unsupported_type(self):
        with pytest.raises(ValueError, match="Unsupported file type"):
            get_parser("file.xyz")

    def test_pathlib_path_works(self):
        from pathlib import Path
        parser = get_parser(Path("/some/path/doc.txt"))
        assert isinstance(parser, PlainTextParser)


class TestGetSupportedExtensions:
    def test_returns_known_extensions(self):
        extensions = get_supported_extensions()
        assert ".txt" in extensions
        assert ".csv" in extensions
        assert ".json" in extensions
        assert ".docx" in extensions
        assert ".xlsx" in extensions
        assert ".pdf" in extensions

    def test_includes_image_extensions(self):
        extensions = get_supported_extensions()
        assert ".png" in extensions
        assert ".jpg" in extensions
