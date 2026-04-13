"""Parser for HTML files.

Extracts text nodes from HTML while preserving all tags, attributes, and structure.
"""

from __future__ import annotations

from pathlib import Path

from bs4 import BeautifulSoup, NavigableString

from app.parsers.base import FileParser, TextSegment, TranslatableDocument

# Tags whose text content should not be translated
SKIP_TAGS = {"script", "style", "code", "pre", "svg", "math"}


class HtmlParser:
    """Parses HTML files, extracting text nodes for translation."""

    def extract(self, file_path: Path) -> TranslatableDocument:
        content = file_path.read_text(encoding="utf-8")
        soup = BeautifulSoup(content, "lxml")
        segments = []
        node_index = 0

        for text_node in soup.find_all(string=True):
            if text_node.parent and text_node.parent.name in SKIP_TAGS:
                continue

            text = text_node.strip()
            if not text:
                continue

            segments.append(
                TextSegment(
                    id=f"node.{node_index}",
                    text=text,
                    metadata={
                        "parent_tag": text_node.parent.name if text_node.parent else None,
                        "node_index": node_index,
                    },
                    translatable=True,
                )
            )
            node_index += 1

        return TranslatableDocument(
            segments=segments,
            file_metadata={"encoding": "utf-8"},
            raw_handle=content,
        )

    def reconstruct(
        self,
        document: TranslatableDocument,
        translations: dict[str, str],
        output_path: Path,
    ) -> Path:
        soup = BeautifulSoup(document.raw_handle, "lxml")
        node_index = 0

        for text_node in soup.find_all(string=True):
            if text_node.parent and text_node.parent.name in SKIP_TAGS:
                continue

            text = text_node.strip()
            if not text:
                continue

            seg_id = f"node.{node_index}"
            if seg_id in translations:
                text_node.replace_with(NavigableString(translations[seg_id]))

            node_index += 1

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(str(soup), encoding="utf-8")
        return output_path

    def supported_extensions(self) -> list[str]:
        return [".html", ".htm"]
