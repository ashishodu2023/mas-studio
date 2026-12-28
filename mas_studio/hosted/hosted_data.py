"""Prepare a writable data folder for the hosted mas-studio process."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

DATA_DIR_ENV = "MAS_STUDIO_DATA_DIR"


class HostedData:
    """Create hosted notes and documents folders under a writable runtime."""

    def writable_dir(self, root_dir: Path, runtime: Path) -> Path:
        """Return a writable data directory and copy the starter documents into it."""
        data_dir = self._choose_dir(runtime)
        self.prepare(root_dir, data_dir)
        return data_dir

    def prepare(self, root_dir: Path, data_dir: Path) -> None:
        """Create the data folders and copy starter documents when they exist."""
        notes_dir = data_dir / "notes"
        documents_dir = data_dir / "documents"
        notes_dir.mkdir(parents=True, exist_ok=True)
        documents_dir.mkdir(parents=True, exist_ok=True)
        source_documents = root_dir / "data" / "documents"
        if not source_documents.is_dir() or source_documents.is_symlink():
            return
        for item in source_documents.iterdir():
            if item.is_symlink() or not item.is_file():
                continue
            target = documents_dir / item.name
            if not target.exists():
                shutil.copy2(item, target)

    def _choose_dir(self, runtime: Path) -> Path:
        """Use an explicit writable mount, otherwise the hosted runtime data folder."""
        configured = os.environ.get(DATA_DIR_ENV, "").strip()
        if configured and self._is_writable(Path(configured)):
            return Path(configured)
        return runtime / "data"

    @staticmethod
    def _is_writable(path: Path) -> bool:
        """Return True when the process can create and remove a file under path."""
        try:
            path.mkdir(parents=True, exist_ok=True)
            probe = path / ".mas-studio-write-check"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink()
        except OSError:
            return False
        return True
