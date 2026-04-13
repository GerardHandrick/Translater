"""Parser for plain text files (.txt)."""

from __future__ import annotations

from pathlib import Path

from app.parsers.base import FileParser, TextSegment, TranslatableDocument


class PlainTextParser:
    """Parses plain text files, splitting by paragraphs."""

    def extract(self, file_path: Path) -> TranslatableDocument:
        content = file_path.read_text(encoding="utf-8")
        paragraphs = content.split("\n\n")

        segments = []
        for i, para in enumerate(paragraphs):
            text = para.strip()
            if not text:
                continue
            segments.append(
                TextSegment(
                    id=f"para.{i}",
                    text=text,
                    context="",
                    metadata={"paragraph_index": i},
                    translatable=True,
                )
            )

        return TranslatableDocument(
            segments=segments,
            file_metadata={"original_content": content, "encoding": "utf-8"},
            raw_handle=content,
        )

    def reconstruct(
        self,
        document: TranslatableDocument,
        translations: dict[str, str],
        output_path: Path,
    ) -> Path:
        original_content: str = document.raw_handle
        paragraphs = original_content.split("\n\n")

        result_parts = []
        for i, para in enumerate(paragraphs):
            seg_id = f"para.{i}"
            if seg_id in translations:
                result_parts.append(translations[seg_id])
            else:
                result_parts.append(para)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text("\n\n".join(result_parts), encoding="utf-8")
        return output_path

    def supported_extensions(self) -> list[str]:
        return [".txt"]
