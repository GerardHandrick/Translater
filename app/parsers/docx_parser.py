"""Parser for Word documents (.docx).

Uses python-docx to extract text at the paragraph level while preserving
run-level formatting during reconstruction.
"""

from __future__ import annotations

import copy
from pathlib import Path

from docx import Document

from app.parsers.base import FileParser, TextSegment, TranslatableDocument


class DocxParser:
    """Parses .docx files, extracting paragraph and table cell text."""

    def extract(self, file_path: Path) -> TranslatableDocument:
        doc = Document(str(file_path))
        segments = []
        seg_index = 0

        # Extract paragraphs
        for i, para in enumerate(doc.paragraphs):
            text = para.text.strip()
            if not text:
                continue
            segments.append(
                TextSegment(
                    id=f"para.{i}",
                    text=text,
                    metadata={
                        "type": "paragraph",
                        "style": para.style.name if para.style else None,
                        "paragraph_index": i,
                        "run_count": len(para.runs),
                    },
                    translatable=True,
                )
            )

        # Extract table cells
        for t_idx, table in enumerate(doc.tables):
            for r_idx, row in enumerate(table.rows):
                for c_idx, cell in enumerate(row.cells):
                    text = cell.text.strip()
                    if not text:
                        continue
                    seg_id = f"table{t_idx}.row{r_idx}.col{c_idx}"
                    segments.append(
                        TextSegment(
                            id=seg_id,
                            text=text,
                            metadata={
                                "type": "table_cell",
                                "table_index": t_idx,
                                "row_index": r_idx,
                                "col_index": c_idx,
                            },
                            translatable=True,
                        )
                    )

        return TranslatableDocument(
            segments=segments,
            file_metadata={"source_path": str(file_path)},
            raw_handle=str(file_path),
        )

    def reconstruct(
        self,
        document: TranslatableDocument,
        translations: dict[str, str],
        output_path: Path,
    ) -> Path:
        # Re-open the original document for in-place modification
        source_path = document.raw_handle
        doc = Document(source_path)

        # Replace paragraph text while preserving run formatting
        for seg in document.segments:
            if seg.id not in translations:
                continue

            translated = translations[seg.id]
            meta = seg.metadata

            if meta.get("type") == "paragraph":
                para_idx = meta["paragraph_index"]
                if para_idx < len(doc.paragraphs):
                    self._replace_paragraph_text(
                        doc.paragraphs[para_idx], translated
                    )

            elif meta.get("type") == "table_cell":
                t_idx = meta["table_index"]
                r_idx = meta["row_index"]
                c_idx = meta["col_index"]
                if t_idx < len(doc.tables):
                    table = doc.tables[t_idx]
                    if r_idx < len(table.rows):
                        row = table.rows[r_idx]
                        if c_idx < len(row.cells):
                            cell = row.cells[c_idx]
                            for para in cell.paragraphs:
                                if para.text.strip():
                                    self._replace_paragraph_text(
                                        para, translated
                                    )
                                    break

        output_path.parent.mkdir(parents=True, exist_ok=True)
        doc.save(str(output_path))
        return output_path

    @staticmethod
    def _replace_paragraph_text(paragraph, new_text: str) -> None:
        """Replace paragraph text while preserving the first run's formatting."""
        if not paragraph.runs:
            paragraph.text = new_text
            return

        # Preserve the formatting of the first run
        first_run = paragraph.runs[0]

        # Clear all runs except the first
        for run in paragraph.runs[1:]:
            run.text = ""

        # Set the new text on the first run (preserves its font/style)
        first_run.text = new_text

    def supported_extensions(self) -> list[str]:
        return [".docx"]
