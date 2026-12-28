"""Search and summarize documents stored in the project-local documents folder."""

from __future__ import annotations

import os
import re
from pathlib import Path

from mas_studio.local_tools.local_data_root import LocalDataRoot

_SENTENCE = re.compile(r"(?<=[.!?])\s+")


class DocumentLibrary:
    """Read local documents without leaving the project data folder."""

    def __init__(self, data_root: LocalDataRoot | None = None) -> None:
        """Create a library bound to the project-local data folder."""
        self.data_root = data_root or LocalDataRoot()

    def list_documents(self) -> str:
        """Return the document file names, one per line."""
        names = [path.name for path in self.data_root.regular_files(self.data_root.documents_dir())]
        if not names:
            return "No documents yet. Place .txt or .md files in data/documents."
        return "\n".join(names)

    def search_documents(self, query: str) -> str:
        """Return matching lines from local documents."""
        needle = query.strip()
        if not needle:
            raise ValueError("A search query is required.")
        hits: list[str] = []
        lowered = needle.lower()
        for path in self.data_root.regular_files(self.data_root.documents_dir()):
            text = self._read_document(path)
            for index, line in enumerate(text.splitlines(), start=1):
                if lowered in line.lower():
                    hits.append(f"{path.name}:{index}: {line.strip()}")
        if not hits:
            return f"No local documents matched '{needle}'."
        return "\n".join(hits[:40])

    def summarize_document(self, name: str, max_sentences: int = 3) -> str:
        """Return an extractive summary of one local document."""
        path = self.data_root.document_path(name)
        if not path.is_file():
            return f"Document '{path.name}' was not found."
        text = self._read_document(path).strip()
        if not text:
            return f"Document '{path.name}' is empty."
        limit = max(1, min(int(max_sentences), 8))
        sentences = [part.strip() for part in _SENTENCE.split(text) if part.strip()]
        if not sentences:
            sentences = [text]
        chosen = sentences[:limit]
        words = len(text.split())
        header = f"{path.name}: {words} words, {len(sentences)} sentences."
        return header + "\n" + " ".join(chosen)

    def _read_document(self, path: Path) -> str:
        """Read one document and report a missing, linked, or unreadable file."""
        dir_flags = os.O_RDONLY | os.O_DIRECTORY | getattr(os, "O_NOFOLLOW", 0)
        read_flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        dir_fd = os.open(path.parent, dir_flags)
        try:
            try:
                descriptor = os.open(path.name, read_flags, dir_fd=dir_fd)
            except OSError as exc:
                raise ValueError(f"Could not read document '{path.name}': {exc}") from exc
        finally:
            os.close(dir_fd)
        try:
            with os.fdopen(descriptor, "r", encoding="utf-8") as handle:
                return handle.read()
        except UnicodeDecodeError as exc:
            raise ValueError(f"Document '{path.name}' is not valid UTF-8: {exc}") from exc
