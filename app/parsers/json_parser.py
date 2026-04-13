"""Parser for JSON files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.parsers.base import FileParser, TextSegment, TranslatableDocument


class JsonParser:
    """Parses JSON files, extracting string values for translation."""

    def extract(self, file_path: Path) -> TranslatableDocument:
        content = file_path.read_text(encoding="utf-8")
        data = json.loads(content)

        segments = []
        self._extract_strings(data, "", segments)

        return TranslatableDocument(
            segments=segments,
            file_metadata={"indent": self._detect_indent(content)},
            raw_handle=data,
        )

    def _extract_strings(
        self,
        obj: Any,
        path: str,
        segments: list[TextSegment],
    ) -> None:
        if isinstance(obj, str):
            text = obj.strip()
            if text and not text.replace(".", "").replace("-", "").isdigit():
                segments.append(
                    TextSegment(
                        id=path,
                        text=text,
                        metadata={"json_path": path},
                        translatable=True,
                    )
                )
        elif isinstance(obj, dict):
            for key, value in obj.items():
                child_path = f"{path}.{key}" if path else key
                self._extract_strings(value, child_path, segments)
        elif isinstance(obj, list):
            for idx, item in enumerate(obj):
                child_path = f"{path}[{idx}]"
                self._extract_strings(item, child_path, segments)

    @staticmethod
    def _detect_indent(content: str) -> int:
        for line in content.split("\n")[1:5]:
            stripped = line.lstrip()
            if stripped:
                indent = len(line) - len(stripped)
                if indent > 0:
                    return indent
        return 2

    def reconstruct(
        self,
        document: TranslatableDocument,
        translations: dict[str, str],
        output_path: Path,
    ) -> Path:
        data = self._deep_copy(document.raw_handle)

        for seg_id, translated_text in translations.items():
            self._set_value(data, seg_id, translated_text)

        indent = document.file_metadata.get("indent", 2)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(data, indent=indent, ensure_ascii=False),
            encoding="utf-8",
        )
        return output_path

    def _set_value(self, obj: Any, path: str, value: str) -> None:
        """Set a value in a nested dict/list by dot-notation path."""
        parts = self._parse_path(path)
        current = obj
        for part in parts[:-1]:
            if isinstance(part, int):
                current = current[part]
            else:
                current = current[part]

        last = parts[-1]
        if isinstance(last, int):
            current[last] = value
        else:
            current[last] = value

    @staticmethod
    def _parse_path(path: str) -> list[str | int]:
        """Parse 'key.nested[0].field' into ['key', 'nested', 0, 'field']."""
        parts: list[str | int] = []
        for segment in path.replace("[", ".[").split("."):
            if not segment:
                continue
            if segment.startswith("[") and segment.endswith("]"):
                parts.append(int(segment[1:-1]))
            else:
                parts.append(segment)
        return parts

    @staticmethod
    def _deep_copy(obj: Any) -> Any:
        return json.loads(json.dumps(obj))

    def supported_extensions(self) -> list[str]:
        return [".json"]
