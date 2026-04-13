"""Parser for XML files.

Extracts text content from XML elements while preserving structure and attributes.
"""

from __future__ import annotations

from pathlib import Path

from lxml import etree

from app.parsers.base import FileParser, TextSegment, TranslatableDocument


class XmlParser:
    """Parses XML files, extracting element text content."""

    def extract(self, file_path: Path) -> TranslatableDocument:
        content = file_path.read_bytes()
        tree = etree.fromstring(content)
        segments = []
        self._extract_text(tree, "", segments, 0)

        return TranslatableDocument(
            segments=segments,
            file_metadata={"encoding": "utf-8"},
            raw_handle=content,
        )

    def _extract_text(
        self,
        element: etree._Element,
        path: str,
        segments: list[TextSegment],
        counter: int,
    ) -> int:
        tag = etree.QName(element.tag).localname if isinstance(element.tag, str) else str(element.tag)
        current_path = f"{path}/{tag}" if path else tag

        # Extract element text
        if element.text and element.text.strip():
            segments.append(
                TextSegment(
                    id=f"elem.{counter}",
                    text=element.text.strip(),
                    metadata={
                        "xpath": current_path,
                        "type": "text",
                        "element_index": counter,
                    },
                    translatable=True,
                )
            )
            counter += 1

        # Extract tail text (text after closing tag)
        if element.tail and element.tail.strip():
            segments.append(
                TextSegment(
                    id=f"elem.{counter}",
                    text=element.tail.strip(),
                    metadata={
                        "xpath": current_path,
                        "type": "tail",
                        "element_index": counter,
                    },
                    translatable=True,
                )
            )
            counter += 1

        # Recurse into children
        for child in element:
            counter = self._extract_text(child, current_path, segments, counter)

        return counter

    def reconstruct(
        self,
        document: TranslatableDocument,
        translations: dict[str, str],
        output_path: Path,
    ) -> Path:
        tree = etree.fromstring(document.raw_handle)
        elem_map: dict[int, tuple[etree._Element, str]] = {}

        self._build_elem_map(tree, elem_map, 0)

        for seg in document.segments:
            if seg.id not in translations:
                continue
            idx = seg.metadata["element_index"]
            text_type = seg.metadata["type"]
            if idx in elem_map:
                element, _ = elem_map[idx]
                if text_type == "text":
                    element.text = translations[seg.id]
                elif text_type == "tail":
                    element.tail = translations[seg.id]

        output_path.parent.mkdir(parents=True, exist_ok=True)
        result = etree.tostring(
            tree, pretty_print=True, xml_declaration=True, encoding="UTF-8"
        )
        output_path.write_bytes(result)
        return output_path

    def _build_elem_map(
        self,
        element: etree._Element,
        elem_map: dict,
        counter: int,
    ) -> int:
        if element.text and element.text.strip():
            elem_map[counter] = (element, "text")
            counter += 1

        if element.tail and element.tail.strip():
            elem_map[counter] = (element, "tail")
            counter += 1

        for child in element:
            counter = self._build_elem_map(child, elem_map, counter)

        return counter

    def supported_extensions(self) -> list[str]:
        return [".xml"]
