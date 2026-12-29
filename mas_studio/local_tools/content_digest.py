"""Hash local text and documents without a network call."""

from __future__ import annotations

import hashlib

from mas_studio.local_tools.local_data_root import LocalDataRoot


class ContentDigest:
    """Compute SHA-256 digests for local text and documents."""

    _MAX_CHARS = 8000

    def __init__(self, data_root: LocalDataRoot | None = None) -> None:
        """Create a digest helper bound to the project-local data folder."""
        self.data_root = data_root or LocalDataRoot()

    def hash_text(self, text: str) -> str:
        """Return the SHA-256 digest of local text."""
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("Text is required.")
        if len(cleaned) > self._MAX_CHARS:
            raise ValueError("The text is too long.")
        digest = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()
        return f"sha256:{digest}"

    def hash_document(self, name: str) -> str:
        """Return the SHA-256 digest of one local document."""
        path = self.data_root.document_path(name)
        if not path.is_file():
            raise ValueError(f"Document '{path.name}' was not found.")
        try:
            payload = path.read_bytes()
        except OSError as exc:
            raise ValueError(f"Could not read document '{path.name}': {exc}") from exc
        digest = hashlib.sha256(payload).hexdigest()
        return f"{path.name} sha256:{digest}"
