"""Coded tools for the local starter agents."""

from pathlib import Path

import pytest

from coded_tools.basic.calculator.calculate import Calculate
from coded_tools.basic.calculator.convert_units import ConvertUnits
from coded_tools.basic.documents.list_documents import ListDocuments
from coded_tools.basic.documents.search_documents import SearchDocuments
from coded_tools.basic.documents.summarize_document import SummarizeDocument
from coded_tools.basic.notes.list_notes import ListNotes
from coded_tools.basic.notes.read_note import ReadNote
from coded_tools.basic.notes.write_note import WriteNote


class TestLocalCodedTools:
    """Each coded tool runs without a model or a cloud key."""

    @pytest.mark.asyncio
    async def test_notes_tools_write_list_and_read(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """The notes coded tools stay inside the local data folder."""
        monkeypatch.setenv("MAS_STUDIO_DATA_DIR", str(tmp_path))
        written = await WriteNote().async_invoke({"name": "ideas.md", "content": "hello"}, {})
        listed = await ListNotes().async_invoke({}, {})
        read = await ReadNote().async_invoke({"name": "ideas.md"}, {})
        blocked = await WriteNote().async_invoke({"name": "../secret.md", "content": "nope"}, {})
        assert written == "Wrote note 'ideas.md'."
        assert "ideas.md" in listed
        assert read == "hello"
        assert "single file name" in str(blocked)

    @pytest.mark.asyncio
    async def test_calculator_tools_run_locally(self) -> None:
        """Calculator coded tools evaluate arithmetic and convert units locally."""
        result = await Calculate().async_invoke({"expression": "(12 + 8) * 3"}, {})
        converted = await ConvertUnits().async_invoke(
            {"value": 5, "from_unit": "km", "to_unit": "mi"},
            {},
        )
        zero_power = await Calculate().async_invoke({"expression": "0 ** -1"}, {})
        assert result == "60"
        assert zero_power == "Division by zero is not allowed."
        assert str(converted).startswith("5 km = ")

    @pytest.mark.asyncio
    async def test_document_tools_search_local_files(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Document coded tools read only the local documents folder."""
        monkeypatch.setenv("MAS_STUDIO_DATA_DIR", str(tmp_path))
        documents = tmp_path / "documents"
        documents.mkdir()
        (documents / "welcome.txt").write_text(
            "Welcome to mas-studio. The calculator converts units.",
            encoding="utf-8",
        )
        listed = await ListDocuments().async_invoke({}, {})
        hits = await SearchDocuments().async_invoke({"query": "calculator"}, {})
        summary = await SummarizeDocument().async_invoke({"name": "welcome.txt"}, {})
        assert "welcome.txt" in listed
        assert "calculator" in hits
        assert "Welcome to mas-studio." in summary
