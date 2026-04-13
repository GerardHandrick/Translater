"""Base types for the file parser abstraction.

Defines the core data structures (TextSegment, TranslatableDocument) and the
FileParser protocol that every format handler must implement.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol, runtime_checkable


@dataclass
class TextSegment:
    """One translatable piece of text with its location metadata.

    Attributes:
        id: Unique identifier within the document (e.g., "sheet1.B4", "para.3").
        text: The source text content.
        context: Surrounding text for providing AI context.
        metadata: Format-specific data (font, style, cell ref, bbox, etc.).
        translatable: False for formulas, code blocks, etc.
    """

    id: str
    text: str
    context: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    translatable: bool = True


@dataclass
class TranslatableDocument:
    """Format-agnostic intermediate representation of a document.

    Holds all text segments extracted from a file along with metadata
    needed to reconstruct the file after translation.

    Attributes:
        segments: List of all text segments in document order.
        file_metadata: Global document properties (author, page size, etc.).
        raw_handle: Opaque reference to the loaded library object for reconstruction.
    """

    segments: list[TextSegment] = field(default_factory=list)
    file_metadata: dict[str, Any] = field(default_factory=dict)
    raw_handle: Any = None


@runtime_checkable
class FileParser(Protocol):
    """Interface that every file format parser must implement."""

    def extract(self, file_path: Path) -> TranslatableDocument:
        """Extract translatable text segments from the file.

        Args:
            file_path: Path to the source file.

        Returns:
            A TranslatableDocument with all extractable text segments.
        """
        ...

    def reconstruct(
        self,
        document: TranslatableDocument,
        translations: dict[str, str],
        output_path: Path,
    ) -> Path:
        """Rebuild the file with translated text, preserving original formatting.

        Args:
            document: The TranslatableDocument from extract().
            translations: Mapping of segment ID -> translated text.
            output_path: Where to write the output file.

        Returns:
            Path to the reconstructed output file.
        """
        ...

    def supported_extensions(self) -> list[str]:
        """Return the file extensions this parser handles (e.g., ['.docx'])."""
        ...
