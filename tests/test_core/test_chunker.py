"""Tests for the segment chunker."""

import pytest

from app.core.chunker import chunk_segments
from app.parsers.base import TextSegment


def _make_segment(seg_id: str, text: str) -> TextSegment:
    return TextSegment(id=seg_id, text=text, translatable=True)


class TestChunkSegments:
    def test_empty_input_returns_empty(self):
        assert chunk_segments([]) == []

    def test_single_segment_returns_one_chunk(self):
        segments = [_make_segment("1", "Hello world")]
        chunks = chunk_segments(segments)
        assert len(chunks) == 1
        assert len(chunks[0]) == 1

    def test_segments_within_budget_stay_in_one_chunk(self):
        segments = [
            _make_segment("1", "Short text"),
            _make_segment("2", "Another short"),
        ]
        chunks = chunk_segments(segments, max_chars=100)
        assert len(chunks) == 1

    def test_segments_exceeding_budget_split_into_chunks(self):
        segments = [
            _make_segment("1", "A" * 50),
            _make_segment("2", "B" * 50),
            _make_segment("3", "C" * 50),
        ]
        chunks = chunk_segments(segments, max_chars=80)
        assert len(chunks) == 3

    def test_all_segments_present_in_output(self):
        segments = [_make_segment(str(i), f"Text {i}") for i in range(10)]
        chunks = chunk_segments(segments, max_chars=30)

        all_ids = []
        for chunk in chunks:
            all_ids.extend(s.id for s in chunk)

        assert sorted(all_ids) == sorted(str(i) for i in range(10))

    def test_oversized_segment_gets_own_chunk(self):
        segments = [
            _make_segment("1", "Short"),
            _make_segment("2", "X" * 10000),
            _make_segment("3", "Short"),
        ]
        chunks = chunk_segments(segments, max_chars=100)
        # The oversized segment should be in its own chunk
        oversized_chunk = [c for c in chunks if any(len(s.text) > 100 for s in c)]
        assert len(oversized_chunk) == 1
