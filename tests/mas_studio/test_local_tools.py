"""Local notes, calculator, and document tools stay on this machine."""

from pathlib import Path

import pytest

from mas_studio.local_tools.document_library import DocumentLibrary
from mas_studio.local_tools.expression_calculator import ExpressionCalculator
from mas_studio.local_tools.local_data_root import LocalDataRoot
from mas_studio.local_tools.notes_store import NotesStore
from mas_studio.local_tools.unit_converter import UnitConverter


class TestLocalTools:
    """Exercise each local tool without a cloud key or a model."""

    def test_notes_stay_in_the_project_folder(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Notes write, list, and read only under the configured data folder."""
        monkeypatch.setenv("MAS_STUDIO_DATA_DIR", str(tmp_path))
        store = NotesStore(LocalDataRoot(tmp_path))
        assert store.list_notes() == "No notes yet."
        assert store.write_note("ideas.md", "try the calculator") == "Wrote note 'ideas.md'."
        assert "ideas.md" in store.list_notes()
        assert store.read_note("ideas.md") == "try the calculator"
        with pytest.raises(ValueError, match="single file name"):
            store.write_note("../secret.md", "nope")

    def test_calculator_and_units_need_no_network(self) -> None:
        """Arithmetic and unit conversion run locally."""
        assert ExpressionCalculator().evaluate("(12 + 8) * 3") == "60"
        with pytest.raises(ValueError, match="Division by zero"):
            ExpressionCalculator().evaluate("1 / 0")
        converted = UnitConverter().convert(5, "km", "mi")
        assert converted.startswith("5 km = ")
        assert converted.endswith(" mi")
        assert UnitConverter().convert(32, "f", "c") == "32 f = 0 c"

    def test_documents_search_and_summarize_local_files(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Document search and summary read only the local documents folder."""
        monkeypatch.setenv("MAS_STUDIO_DATA_DIR", str(tmp_path))
        documents = tmp_path / "documents"
        documents.mkdir()
        (documents / "welcome.txt").write_text(
            "Welcome to mas-studio. The calculator converts units. Place more files here.",
            encoding="utf-8",
        )
        library = DocumentLibrary(LocalDataRoot(tmp_path))
        assert "welcome.txt" in library.list_documents()
        hits = library.search_documents("calculator")
        assert "welcome.txt:1:" in hits
        summary = library.summarize_document("welcome.txt", 2)
        assert "welcome.txt:" in summary
        assert "Welcome to mas-studio." in summary
        with pytest.raises(ValueError, match="single file name"):
            library.summarize_document("../welcome.txt")
