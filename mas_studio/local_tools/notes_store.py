"""Read and write notes under the project-local notes folder."""

from __future__ import annotations

from mas_studio.local_tools.local_data_root import LocalDataRoot


class NotesStore:
    """Store notes as text files under data/notes."""

    def __init__(self, data_root: LocalDataRoot | None = None) -> None:
        """Create a store bound to the project-local data folder."""
        self.data_root = data_root or LocalDataRoot()

    def list_notes(self) -> str:
        """Return the note file names, one per line."""
        names = sorted(
            path.name
            for path in self.data_root.notes_dir().iterdir()
            if path.is_file() and path.suffix.lower() in {".txt", ".md"}
        )
        if not names:
            return "No notes yet."
        return "\n".join(names)

    def read_note(self, name: str) -> str:
        """Return the contents of one note."""
        path = self.data_root.note_path(name)
        if not path.is_file():
            return f"Note '{path.name}' was not found."
        return path.read_text(encoding="utf-8")

    def write_note(self, name: str, content: str) -> str:
        """Write one note and return a confirmation."""
        path = self.data_root.note_path(name)
        path.write_text(content, encoding="utf-8")
        return f"Wrote note '{path.name}'."
