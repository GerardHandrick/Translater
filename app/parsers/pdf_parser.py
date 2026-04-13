"""Parser for PDF files.

Uses pdfplumber for text extraction with bounding boxes and PyMuPDF (fitz)
for text replacement during reconstruction.
"""

from __future__ import annotations

import logging
from pathlib import Path

import fitz  # PyMuPDF
import pdfplumber

from app.parsers.base import FileParser, TextSegment, TranslatableDocument

logger = logging.getLogger(__name__)


class PdfParser:
    """Parses PDF files. Extracts text blocks with position data for reconstruction."""

    def extract(self, file_path: Path) -> TranslatableDocument:
        segments = []

        with pdfplumber.open(str(file_path)) as pdf:
            for page_idx, page in enumerate(pdf.pages):
                # Extract words grouped into lines/blocks
                lines = page.extract_text_lines() if hasattr(page, 'extract_text_lines') else []

                if lines:
                    for line_idx, line in enumerate(lines):
                        text = line.get("text", "").strip()
                        if not text:
                            continue
                        segments.append(
                            TextSegment(
                                id=f"page{page_idx}.line{line_idx}",
                                text=text,
                                metadata={
                                    "type": "pdf_line",
                                    "page": page_idx,
                                    "line_index": line_idx,
                                    "x0": line.get("x0", 0),
                                    "top": line.get("top", 0),
                                    "x1": line.get("x1", 0),
                                    "bottom": line.get("bottom", 0),
                                },
                                translatable=True,
                            )
                        )
                else:
                    # Fallback: extract full page text as paragraphs
                    text = page.extract_text()
                    if text:
                        for para_idx, para in enumerate(text.split("\n\n")):
                            para = para.strip()
                            if not para:
                                continue
                            segments.append(
                                TextSegment(
                                    id=f"page{page_idx}.para{para_idx}",
                                    text=para,
                                    metadata={
                                        "type": "pdf_paragraph",
                                        "page": page_idx,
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
        source_path = document.raw_handle
        doc = fitz.open(source_path)

        for seg in document.segments:
            if seg.id not in translations:
                continue

            translated = translations[seg.id]
            meta = seg.metadata
            page_idx = meta["page"]

            if page_idx >= len(doc):
                continue

            page = doc[page_idx]

            if meta.get("type") == "pdf_line":
                # Use the bounding box to find and replace text
                rect = fitz.Rect(
                    meta["x0"], meta["top"], meta["x1"], meta["bottom"]
                )
                # Search for the original text on the page
                text_instances = page.search_for(seg.text)
                if text_instances:
                    for inst in text_instances:
                        # Redact original text
                        page.add_redact_annot(inst, fill=(1, 1, 1))
                    page.apply_redactions()

                    # Insert translated text at the first instance location
                    if text_instances:
                        insert_point = text_instances[0].tl
                        fontsize = meta.get("bottom", 0) - meta.get("top", 0)
                        fontsize = max(6, min(fontsize * 0.7, 14))

                        page.insert_text(
                            insert_point,
                            translated,
                            fontsize=fontsize,
                            color=(0, 0, 0),
                        )
            else:
                # For paragraph-level extraction, do search-and-replace
                text_instances = page.search_for(seg.text[:60])
                if text_instances:
                    for inst in text_instances:
                        page.add_redact_annot(inst, fill=(1, 1, 1))
                    page.apply_redactions()

                    if text_instances:
                        insert_point = text_instances[0].tl
                        page.insert_text(
                            insert_point,
                            translated,
                            fontsize=10,
                            color=(0, 0, 0),
                        )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        doc.save(str(output_path))
        doc.close()
        return output_path

    def supported_extensions(self) -> list[str]:
        return [".pdf"]
