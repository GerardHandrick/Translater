"""Parser for CSV files."""

from __future__ import annotations

import csv
import io
from pathlib import Path

from app.parsers.base import FileParser, TextSegment, TranslatableDocument


class CsvParser:
    """Parses CSV files, treating each cell as a translatable segment."""

    def extract(self, file_path: Path) -> TranslatableDocument:
        content = file_path.read_text(encoding="utf-8")
        reader = csv.reader(io.StringIO(content))
        rows = list(reader)

        # Detect dialect for reconstruction
        sniffer = csv.Sniffer()
        try:
            dialect = sniffer.sniff(content[:8192])
            dialect_name = dialect.delimiter
        except csv.Error:
            dialect_name = ","

        segments = []
        for row_idx, row in enumerate(rows):
            for col_idx, cell in enumerate(row):
                text = cell.strip()
                if not text:
                    continue
                # Skip cells that look like pure numbers
                try:
                    float(text.replace(",", ""))
                    continue
                except ValueError:
                    pass

                segments.append(
                    TextSegment(
                        id=f"row{row_idx}.col{col_idx}",
                        text=text,
                        metadata={
                            "row": row_idx,
                            "col": col_idx,
                        },
                        translatable=True,
                    )
                )

        return TranslatableDocument(
            segments=segments,
            file_metadata={
                "rows": rows,
                "delimiter": dialect_name,
                "row_count": len(rows),
            },
            raw_handle=rows,
        )

    def reconstruct(
        self,
        document: TranslatableDocument,
        translations: dict[str, str],
        output_path: Path,
    ) -> Path:
        rows: list[list[str]] = [row[:] for row in document.raw_handle]

        for seg in document.segments:
            if seg.id in translations:
                row_idx = seg.metadata["row"]
                col_idx = seg.metadata["col"]
                if row_idx < len(rows) and col_idx < len(rows[row_idx]):
                    rows[row_idx][col_idx] = translations[seg.id]

        output_path.parent.mkdir(parents=True, exist_ok=True)
        delimiter = document.file_metadata.get("delimiter", ",")

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, delimiter=delimiter)
            writer.writerows(rows)

        return output_path

    def supported_extensions(self) -> list[str]:
        return [".csv"]
