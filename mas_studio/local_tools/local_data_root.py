"""Resolve the project-local data folders used by local tools."""

from __future__ import annotations

import os
import re
from pathlib import Path

from mas_studio.utils.contained_path import ContainedPath

DATA_DIR_ENV = "MAS_STUDIO_DATA_DIR"
_SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$")
_ALLOWED_SUFFIXES = frozenset({".txt", ".md"})


class LocalDataRoot:
    """Keep notes and documents inside a project-local data folder."""

    def __init__(self, root: Path | None = None) -> None:
        """Create a data root from an explicit path, the environment, or the project cwd."""
        if root is not None:
            self.root = Path(root).resolve()
        else:
            configured = os.environ.get(DATA_DIR_ENV, "").strip()
            self.root = Path(configured).resolve() if configured else (Path.cwd() / "data").resolve()

    def notes_dir(self) -> Path:
        """Return the notes folder, creating it when needed."""
        path = self.root / "notes"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def documents_dir(self) -> Path:
        """Return the documents folder, creating it when needed."""
        path = self.root / "documents"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def note_path(self, name: str) -> Path:
        """Return a note path that stays inside the notes folder."""
        return self._named_file(self.notes_dir(), name)

    def document_path(self, name: str) -> Path:
        """Return a document path that stays inside the documents folder."""
        return self._named_file(self.documents_dir(), name)

    def _named_file(self, folder: Path, name: str) -> Path:
        """Validate a file name and resolve it under folder."""
        cleaned = name.strip()
        if not cleaned:
            raise ValueError("A file name is required.")
        candidate = Path(cleaned)
        if candidate.name != cleaned or candidate.is_absolute():
            raise ValueError(f"File name '{name}' must be a single file name, not a path.")
        stem_ok = _SAFE_NAME.fullmatch(candidate.stem) is not None
        suffix = candidate.suffix.lower()
        if suffix not in _ALLOWED_SUFFIXES or not stem_ok:
            raise ValueError(
                f"File name '{name}' must use letters, digits, dot, underscore, or hyphen, and end with .txt or .md."
            )
        return ContainedPath.resolve_within(folder, candidate.name)
