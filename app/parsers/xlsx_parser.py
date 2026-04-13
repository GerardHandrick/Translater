"""Parser for Excel files (.xlsx).

Uses openpyxl to extract cell text while preserving all formatting,
merged cells, charts, conditional formatting, and formulas during reconstruction.
"""

from __future__ import annotations

import re
from pathlib import Path

from openpyxl import load_workbook

from app.parsers.base import FileParser, TextSegment, TranslatableDocument

# Pattern to detect formulas
FORMULA_PATTERN = re.compile(r'^=')
# Pattern to extract string literals from formulas
FORMULA_STRING_PATTERN = re.compile(r'"([^"]*)"')


class XlsxParser:
    """Parses .xlsx files, extracting cell values for translation."""

    def extract(self, file_path: Path) -> TranslatableDocument:
        wb = load_workbook(str(file_path), data_only=False)
        segments = []

        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            merged_ranges = list(ws.merged_cells.ranges)

            for row in ws.iter_rows():
                for cell in row:
                    if cell.value is None:
                        continue

                    value = str(cell.value)
                    coord = cell.coordinate
                    seg_id = f"{sheet_name}.{coord}"

                    # Skip empty strings
                    if not value.strip():
                        continue

                    # Check if cell is in a merged range but not the top-left
                    is_merged_slave = False
                    for merged_range in merged_ranges:
                        if cell.coordinate in merged_range:
                            top_left = merged_range.min_row == cell.row and merged_range.min_col == cell.column
                            if not top_left:
                                is_merged_slave = True
                            break

                    if is_merged_slave:
                        continue

                    # Handle formulas
                    if FORMULA_PATTERN.match(value):
                        # Extract string literals from formulas
                        strings_in_formula = FORMULA_STRING_PATTERN.findall(value)
                        if strings_in_formula:
                            for i, s in enumerate(strings_in_formula):
                                if s.strip():
                                    segments.append(
                                        TextSegment(
                                            id=f"{seg_id}.formula_str.{i}",
                                            text=s,
                                            metadata={
                                                "type": "formula_string",
                                                "sheet": sheet_name,
                                                "cell": coord,
                                                "formula": value,
                                                "string_index": i,
                                            },
                                            translatable=True,
                                        )
                                    )
                        continue

                    # Skip pure numbers
                    try:
                        float(value.replace(",", ""))
                        continue
                    except ValueError:
                        pass

                    segments.append(
                        TextSegment(
                            id=seg_id,
                            text=value,
                            metadata={
                                "type": "cell",
                                "sheet": sheet_name,
                                "cell": coord,
                                "row": cell.row,
                                "col": cell.column,
                            },
                            translatable=True,
                        )
                    )

        return TranslatableDocument(
            segments=segments,
            file_metadata={"source_path": str(file_path), "sheet_names": wb.sheetnames},
            raw_handle=str(file_path),
        )

    def reconstruct(
        self,
        document: TranslatableDocument,
        translations: dict[str, str],
        output_path: Path,
    ) -> Path:
        source_path = document.raw_handle
        wb = load_workbook(str(source_path))

        for seg in document.segments:
            if seg.id not in translations:
                continue

            translated = translations[seg.id]
            meta = seg.metadata

            if meta.get("type") == "formula_string":
                # Replace string literal inside formula
                sheet_name = meta["sheet"]
                cell_coord = meta["cell"]
                ws = wb[sheet_name]
                cell = ws[cell_coord]
                if cell.value and isinstance(cell.value, str):
                    cell.value = cell.value.replace(
                        f'"{seg.text}"', f'"{translated}"', 1
                    )

            elif meta.get("type") == "cell":
                sheet_name = meta["sheet"]
                cell_coord = meta["cell"]
                ws = wb[sheet_name]
                cell = ws[cell_coord]
                cell.value = translated

        output_path.parent.mkdir(parents=True, exist_ok=True)
        wb.save(str(output_path))
        return output_path

    def supported_extensions(self) -> list[str]:
        return [".xlsx"]
