"""Parser for Markdown files.

Splits by paragraphs/blocks while preserving markdown syntax during reconstruction.
"""

from __future__ import annotations

import re
from pathlib import Path

from app.parsers.base import FileParser, TextSegment, TranslatableDocument

# Patterns for blocks that should not be translated
CODE_BLOCK_PATTERN = re.compile(r'```[\s\S]*?```', re.MULTILINE)
INLINE_CODE_PATTERN = re.compile(r'`[^`]+`')


class MarkdownParser:
    """Parses Markdown files, splitting by blocks/paragraphs."""

    def extract(self, file_path: Path) -> TranslatableDocument:
        content = file_path.read_text(encoding="utf-8")
        blocks = content.split("\n\n")
        segments = []

        for i, block in enumerate(blocks):
            text = block.strip()
            if not text:
                continue

            # Skip code blocks
            if text.startswith("```"):
                segments.append(
                    TextSegment(
                        id=f"block.{i}",
                        text=text,
                        metadata={"type": "code_block", "block_index": i},
                        translatable=False,
                    )
                )
                continue

            # Skip image references and links-only lines
            if re.match(r'^!\[.*\]\(.*\)$', text) or re.match(r'^\[.*\]\(.*\)$', text):
                segments.append(
                    TextSegment(
                        id=f"block.{i}",
                        text=text,
                        metadata={"type": "reference", "block_index": i},
                        translatable=False,
                    )
                )
                continue

            segments.append(
                TextSegment(
                    id=f"block.{i}",
                    text=text,
                    metadata={"type": "text_block", "block_index": i},
                    translatable=True,
                )
            )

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
        original_content: str = document.raw_handle
        blocks = original_content.split("\n\n")

        result_blocks = []
        for i, block in enumerate(blocks):
            seg_id = f"block.{i}"
            if seg_id in translations:
                result_blocks.append(translations[seg_id])
            else:
                result_blocks.append(block)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text("\n\n".join(result_blocks), encoding="utf-8")
        return output_path

    def supported_extensions(self) -> list[str]:
        return [".md", ".markdown"]
