"""Read and write notes under the project-local notes folder."""

from __future__ import annotations

import os
import stat
import threading
from pathlib import Path

from mas_studio.local_tools.local_data_root import LocalDataRoot

_WRITE_LOCKS: dict[str, threading.Lock] = {}
_WRITE_LOCKS_GUARD = threading.Lock()
_DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | getattr(os, "O_NOFOLLOW", 0)
_READ_FLAGS = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
_WRITE_FLAGS = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)


class NotesStore:
    """Store notes as text files under data/notes."""

    def __init__(self, data_root: LocalDataRoot | None = None, user_folder: str = "") -> None:
        """Create a store bound to the project-local data folder and an optional user."""
        self.data_root = data_root or LocalDataRoot()
        self.user_folder = user_folder

    def list_notes(self) -> str:
        """Return the note file names, one per line."""
        names = [path.name for path in self.data_root.regular_files(self.data_root.notes_dir(self.user_folder))]
        if not names:
            return "No notes yet."
        return "\n".join(names)

    def read_note(self, name: str) -> str:
        """Return the contents of one note."""
        path = self.data_root.note_path(name, self.user_folder)
        if not path.is_file():
            return f"Note '{path.name}' was not found."
        return self._read_regular_file(path)

    def write_note(self, name: str, content: str) -> str:
        """Write one note atomically and return a confirmation."""
        path = self.data_root.note_path(name, self.user_folder)
        with self._lock_for(path):
            self._atomic_write(path, content)
        return f"Wrote note '{path.name}'."

    def _read_regular_file(self, path: Path) -> str:
        """Read a note from its folder without following a symbolic link."""
        dir_fd = os.open(path.parent, _DIR_FLAGS)
        try:
            try:
                descriptor = os.open(path.name, _READ_FLAGS, dir_fd=dir_fd)
            except OSError as exc:
                raise ValueError(f"Could not read note '{path.name}': {exc}") from exc
        finally:
            os.close(dir_fd)
        try:
            with os.fdopen(descriptor, "r", encoding="utf-8") as handle:
                return handle.read()
        except UnicodeDecodeError as exc:
            raise ValueError(f"Note '{path.name}' is not valid UTF-8: {exc}") from exc

    def _atomic_write(self, path: Path, content: str) -> None:
        """Write content to a temporary file and replace the note inside its folder."""
        temporary_name = f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp"
        dir_fd = os.open(path.parent, _DIR_FLAGS)
        descriptor = -1
        replaced = False
        try:
            self._refuse_symlink(dir_fd, path.name)
            descriptor = os.open(temporary_name, _WRITE_FLAGS, 0o644, dir_fd=dir_fd)
            with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                descriptor = -1
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            self._refuse_symlink(dir_fd, path.name)
            os.replace(temporary_name, path.name, src_dir_fd=dir_fd, dst_dir_fd=dir_fd)
            replaced = True
            os.fsync(dir_fd)
        except (OSError, ValueError):
            if descriptor >= 0:
                os.close(descriptor)
            if not replaced:
                try:
                    os.unlink(temporary_name, dir_fd=dir_fd)
                except OSError:
                    pass
            raise
        finally:
            os.close(dir_fd)

    @staticmethod
    def _refuse_symlink(dir_fd: int, name: str) -> None:
        """Refuse a destination that is a symbolic link."""
        try:
            status = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
        except FileNotFoundError:
            return
        if stat.S_ISLNK(status.st_mode):
            raise ValueError(f"Symbolic link '{name}' is not allowed.")

    @staticmethod
    def _lock_for(path: Path) -> threading.Lock:
        """Return the process lock for one note path."""
        key = str(path)
        with _WRITE_LOCKS_GUARD:
            lock = _WRITE_LOCKS.get(key)
            if lock is None:
                lock = threading.Lock()
                _WRITE_LOCKS[key] = lock
            return lock
