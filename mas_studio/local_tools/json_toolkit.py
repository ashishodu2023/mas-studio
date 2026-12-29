"""Validate and format JSON on this machine."""

from __future__ import annotations

import json
from typing import Any


class JsonToolkit:
    """Check and pretty-print JSON without a network call."""

    _MAX_CHARS = 8000

    def validate_json(self, text: str) -> str:
        """Return a confirmation when local text is valid JSON."""
        parsed = self._parse(text)
        kind = self._kind(parsed)
        return f"Valid JSON {kind}."

    def format_json(self, text: str) -> str:
        """Return indented JSON for local text."""
        parsed = self._parse(text)
        return json.dumps(parsed, indent=2, sort_keys=True)

    def _parse(self, text: str) -> Any:
        """Parse JSON text, reporting empty, long, or invalid input."""
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("JSON text is required.")
        if len(cleaned) > self._MAX_CHARS:
            raise ValueError("The JSON text is too long.")
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ValueError(f"JSON is not valid: {exc}") from exc

    @staticmethod
    def _kind(parsed: Any) -> str:
        """Name the top-level JSON type."""
        if isinstance(parsed, dict):
            return "object"
        if isinstance(parsed, list):
            return "array"
        if isinstance(parsed, str):
            return "string"
        if isinstance(parsed, bool):
            return "boolean"
        if parsed is None:
            return "null"
        return "number"
