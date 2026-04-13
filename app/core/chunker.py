"""Chunking logic for splitting document segments into AI-friendly batches."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.parsers.base import TextSegment

MAX_CHUNK_CHARS = 6000  # ~2000 tokens


def chunk_segments(
    segments: list[TextSegment],
    max_chars: int = MAX_CHUNK_CHARS,
) -> list[list[TextSegment]]:
    """Group segments into chunks that fit within the token budget.

    Each chunk stays under max_chars total text length. Segments are never
    split -- if a single segment exceeds max_chars, it gets its own chunk.
    """
    if not segments:
        return []

    chunks: list[list[TextSegment]] = []
    current_chunk: list[TextSegment] = []
    current_size = 0

    for segment in segments:
        seg_size = len(segment.text)

        if current_chunk and current_size + seg_size > max_chars:
            chunks.append(current_chunk)
            current_chunk = []
            current_size = 0

        current_chunk.append(segment)
        current_size += seg_size

    if current_chunk:
        chunks.append(current_chunk)

    return chunks
