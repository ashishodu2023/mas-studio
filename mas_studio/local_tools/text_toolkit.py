"""Count and restyle local text without a network call."""

from __future__ import annotations


class TextToolkit:
    """Measure and restyle text on this machine."""

    _MAX_CHARS = 8000
    _STYLES = frozenset({"upper", "lower", "title"})

    def count_text(self, text: str) -> str:
        """Return character, word, and line counts for local text."""
        cleaned = self._require_text(text)
        words = cleaned.split()
        lines = cleaned.splitlines() or [cleaned]
        return f"{len(cleaned)} characters, {len(words)} words, {len(lines)} lines."

    def change_case(self, text: str, style: str) -> str:
        """Return local text converted to upper, lower, or title case."""
        cleaned = self._require_text(text)
        chosen = style.strip().lower()
        if chosen not in self._STYLES:
            raise ValueError("Style must be upper, lower, or title.")
        if chosen == "upper":
            return cleaned.upper()
        if chosen == "lower":
            return cleaned.lower()
        return cleaned.title()

    def _require_text(self, text: str) -> str:
        """Return stripped text, or raise when it is missing or too long."""
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("Text is required.")
        if len(cleaned) > self._MAX_CHARS:
            raise ValueError("The text is too long.")
        return cleaned
