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

    def notes_dir(self, user_folder: str = "") -> Path:
        """Return the notes folder, creating it when needed."""
        notes = self._library_dir("notes")
        if not user_folder:
            return notes
        return self._child_dir(notes, user_folder)

    def documents_dir(self) -> Path:
        """Return the documents folder, creating it when needed."""
        return self._library_dir("documents")

    def note_path(self, name: str, user_folder: str = "") -> Path:
        """Return a note path that stays inside the notes folder."""
        return self._named_file(self.notes_dir(user_folder), name)

    def document_path(self, name: str) -> Path:
        """Return a document path that stays inside the documents folder."""
        return self._named_file(self.documents_dir(), name)

    def regular_files(self, folder: Path) -> list[Path]:
        """Return regular .txt and .md files, refusing a symlink entry."""
        files: list[Path] = []
        for path in sorted(folder.iterdir()):
            if path.is_symlink():
                raise ValueError(f"Symbolic link '{path.name}' is not allowed in '{folder}'.")
            if path.is_file() and path.suffix.lower() in _ALLOWED_SUFFIXES:
                files.append(self._contained_regular_file(folder, path))
        return files

    def _library_dir(self, name: str) -> Path:
        """Create one library folder and refuse a symlink or an escaped path."""
        path = self.root / name
        if path.is_symlink():
            raise ValueError(f"The {name} folder must not be a symbolic link.")
        path.mkdir(parents=True, exist_ok=True)
        return self._contained_dir(self.root, path, name)

    def _child_dir(self, parent: Path, name: str) -> Path:
        """Create a per-user folder under parent and keep it contained."""
        path = parent / name
        if path.is_symlink():
            raise ValueError(f"The notes folder for '{name}' must not be a symbolic link.")
        path.mkdir(parents=True, exist_ok=True)
        return self._contained_dir(parent, path, name)

    def _contained_dir(self, parent: Path, path: Path, label: str) -> Path:
        """Resolve a directory and refuse a symlink or a path outside parent."""
        if path.is_symlink() or not path.is_dir():
            raise ValueError(f"The {label} folder is not a real directory inside '{parent}'.")
        resolved = path.resolve()
        if not resolved.is_relative_to(parent.resolve()):
            raise ValueError(f"The {label} folder is outside '{parent}'.")
        return resolved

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
        unresolved = folder / candidate.name
        if unresolved.is_symlink():
            raise ValueError(f"Symbolic link '{candidate.name}' is not allowed.")
        resolved = ContainedPath.resolve_within(folder, candidate.name)
        if resolved.exists() and not resolved.is_file():
            raise ValueError(f"'{candidate.name}' is not a regular file.")
        return resolved

    def _contained_regular_file(self, folder: Path, path: Path) -> Path:
        """Resolve one listed file and refuse a path that leaves folder."""
        resolved = ContainedPath.resolve_within(folder, path.name)
        if not resolved.is_file() or resolved.is_symlink():
            raise ValueError(f"'{path.name}' is not a regular file inside '{folder}'.")
        return resolved
