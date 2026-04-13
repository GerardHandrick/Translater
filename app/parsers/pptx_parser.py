"""Parser for PowerPoint files (.pptx).

Uses python-pptx to extract text from slides while preserving
shapes, layouts, and formatting during reconstruction.
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation

from app.parsers.base import FileParser, TextSegment, TranslatableDocument


class PptxParser:
    """Parses .pptx files, extracting text from shapes and speaker notes."""

    def extract(self, file_path: Path) -> TranslatableDocument:
        prs = Presentation(str(file_path))
        segments = []

        for slide_idx, slide in enumerate(prs.slides):
            # Extract text from shapes
            for shape_idx, shape in enumerate(slide.shapes):
                if not shape.has_text_frame:
                    continue

                for para_idx, paragraph in enumerate(shape.text_frame.paragraphs):
                    text = paragraph.text.strip()
                    if not text:
                        continue

                    seg_id = f"slide{slide_idx}.shape{shape_idx}.para{para_idx}"
                    segments.append(
                        TextSegment(
                            id=seg_id,
                            text=text,
                            metadata={
                                "type": "slide_text",
                                "slide_index": slide_idx,
                                "shape_index": shape_idx,
                                "paragraph_index": para_idx,
                                "run_count": len(paragraph.runs),
                            },
                            translatable=True,
                        )
                    )

            # Extract speaker notes
            if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
                notes_text = slide.notes_slide.notes_text_frame.text.strip()
                if notes_text:
                    segments.append(
                        TextSegment(
                            id=f"slide{slide_idx}.notes",
                            text=notes_text,
                            metadata={
                                "type": "speaker_notes",
                                "slide_index": slide_idx,
                            },
                            translatable=True,
                        )
                    )

        return TranslatableDocument(
            segments=segments,
            file_metadata={
                "source_path": str(file_path),
                "slide_count": len(prs.slides),
            },
            raw_handle=str(file_path),
        )

    def reconstruct(
        self,
        document: TranslatableDocument,
        translations: dict[str, str],
        output_path: Path,
    ) -> Path:
        source_path = document.raw_handle
        prs = Presentation(source_path)

        for seg in document.segments:
            if seg.id not in translations:
                continue

            translated = translations[seg.id]
            meta = seg.metadata

            if meta.get("type") == "slide_text":
                slide_idx = meta["slide_index"]
                shape_idx = meta["shape_index"]
                para_idx = meta["paragraph_index"]

                if slide_idx < len(prs.slides):
                    slide = prs.slides[slide_idx]
                    shapes_with_text = [
                        s for s in slide.shapes if s.has_text_frame
                    ]
                    if shape_idx < len(shapes_with_text):
                        shape = shapes_with_text[shape_idx]
                        if para_idx < len(shape.text_frame.paragraphs):
                            para = shape.text_frame.paragraphs[para_idx]
                            self._replace_paragraph_text(para, translated)

            elif meta.get("type") == "speaker_notes":
                slide_idx = meta["slide_index"]
                if slide_idx < len(prs.slides):
                    slide = prs.slides[slide_idx]
                    if slide.has_notes_slide:
                        notes_frame = slide.notes_slide.notes_text_frame
                        for para in notes_frame.paragraphs:
                            if para.text.strip():
                                self._replace_paragraph_text(para, translated)
                                break

        output_path.parent.mkdir(parents=True, exist_ok=True)
        prs.save(str(output_path))
        return output_path

    @staticmethod
    def _replace_paragraph_text(paragraph, new_text: str) -> None:
        """Replace paragraph text preserving the first run's formatting."""
        if not paragraph.runs:
            return

        first_run = paragraph.runs[0]
        for run in paragraph.runs[1:]:
            run.text = ""
        first_run.text = new_text

    def supported_extensions(self) -> list[str]:
        return [".pptx"]
