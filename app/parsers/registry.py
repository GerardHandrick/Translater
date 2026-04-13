"""Parser registry mapping file extensions to parser implementations."""

from __future__ import annotations

from pathlib import Path

from app.parsers.base import FileParser
from app.parsers.csv_parser import CsvParser
from app.parsers.docx_parser import DocxParser
from app.parsers.html_parser import HtmlParser
from app.parsers.json_parser import JsonParser
from app.parsers.markdown_parser import MarkdownParser
from app.parsers.pdf_parser import PdfParser
from app.parsers.plaintext_parser import PlainTextParser
from app.parsers.pptx_parser import PptxParser
from app.parsers.srt_parser import SrtParser
from app.parsers.xlsx_parser import XlsxParser
from app.parsers.xml_parser import XmlParser

# Lazy-loaded to avoid import errors if pytesseract is not installed
_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tiff", ".bmp"}

PARSER_REGISTRY: dict[str, type] = {
    ".txt": PlainTextParser,
    ".csv": CsvParser,
    ".json": JsonParser,
    ".docx": DocxParser,
    ".xlsx": XlsxParser,
    ".pptx": PptxParser,
    ".pdf": PdfParser,
    ".html": HtmlParser,
    ".htm": HtmlParser,
    ".xml": XmlParser,
    ".md": MarkdownParser,
    ".markdown": MarkdownParser,
    ".srt": SrtParser,
}


def get_parser(file_path: str | Path) -> FileParser:
    """Look up and instantiate the correct parser for a file.

    Args:
        file_path: Path to the file (used to determine extension).

    Returns:
        An instantiated FileParser for the file type.

    Raises:
        ValueError: If no parser supports the file extension.
    """
    ext = Path(file_path).suffix.lower()

    if ext in PARSER_REGISTRY:
        return PARSER_REGISTRY[ext]()

    if ext in _IMAGE_EXTENSIONS:
        from app.parsers.image_parser import ImageParser

        return ImageParser()

    raise ValueError(
        f"Unsupported file type: '{ext}'. "
        f"Supported formats: {', '.join(sorted(PARSER_REGISTRY.keys()))}"
    )


def get_supported_extensions() -> list[str]:
    """Return all supported file extensions."""
    return sorted(list(PARSER_REGISTRY.keys()) + list(_IMAGE_EXTENSIONS))
