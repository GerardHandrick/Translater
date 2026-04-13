"""Parser for subtitle files (.srt).

Uses pysrt to extract subtitle text while preserving timestamps.
"""

from __future__ import annotations

from pathlib import Path

import pysrt

from app.parsers.base import FileParser, TextSegment, TranslatableDocument


class SrtParser:
    """Parses .srt subtitle files, extracting text per subtitle entry."""

    def extract(self, file_path: Path) -> TranslatableDocument:
        subs = pysrt.open(str(file_path))
        segments = []

        for i, sub in enumerate(subs):
            text = sub.text.strip()
            if not text:
                continue
            segments.append(
                TextSegment(
                    id=f"sub.{i}",
                    text=text,
                    metadata={
                        "index": sub.index,
                        "start": str(sub.start),
                        "end": str(sub.end),
                        "sub_index": i,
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
        subs = pysrt.open(document.raw_handle)

        for seg in document.segments:
            if seg.id not in translations:
                continue

            sub_index = seg.metadata["sub_index"]
            if sub_index < len(subs):
                subs[sub_index].text = translations[seg.id]

        output_path.parent.mkdir(parents=True, exist_ok=True)
        subs.save(str(output_path), encoding="utf-8")
        return output_path

    def supported_extensions(self) -> list[str]:
        return [".srt"]
