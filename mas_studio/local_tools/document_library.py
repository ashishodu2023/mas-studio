"""Search and summarize documents stored in the project-local documents folder."""

from __future__ import annotations

import re

from mas_studio.local_tools.local_data_root import LocalDataRoot

_SENTENCE = re.compile(r"(?<=[.!?])\s+")


class DocumentLibrary:
    """Read local documents without leaving the project data folder."""

    def __init__(self, data_root: LocalDataRoot | None = None) -> None:
        """Create a library bound to the project-local data folder."""
        self.data_root = data_root or LocalDataRoot()

    def list_documents(self) -> str:
        """Return the document file names, one per line."""
        names = sorted(
            path.name
            for path in self.data_root.documents_dir().iterdir()
            if path.is_file() and path.suffix.lower() in {".txt", ".md"}
        )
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
        for path in sorted(self.data_root.documents_dir().iterdir()):
            if not path.is_file() or path.suffix.lower() not in {".txt", ".md"}:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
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
        text = path.read_text(encoding="utf-8").strip()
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
