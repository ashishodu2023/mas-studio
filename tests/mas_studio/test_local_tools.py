"""Local notes, calculator, and document tools stay on this machine."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from mas_studio.hosted.hosted_data import HostedData
from mas_studio.local_tools.content_digest import ContentDigest
from mas_studio.local_tools.document_library import DocumentLibrary
from mas_studio.local_tools.expression_calculator import ExpressionCalculator
from mas_studio.local_tools.json_toolkit import JsonToolkit
from mas_studio.local_tools.local_clock import LocalClock
from mas_studio.local_tools.local_data_root import LocalDataRoot
from mas_studio.local_tools.notes_store import NotesStore
from mas_studio.local_tools.request_user import RequestUser
from mas_studio.local_tools.text_toolkit import TextToolkit
from mas_studio.local_tools.unit_converter import UnitConverter


class _FakeInvocationContext:  # pylint: disable=too-few-public-methods
    """Stand in for the invocation metadata of one hosted request."""

    def __init__(self, user_id: str) -> None:
        """Store the signed-in user id."""
        self.user_id = user_id

    def get_metadata(self) -> dict[str, str]:
        """Return request metadata that includes the signed-in user."""
        return {"user_id": self.user_id}


class _FakeRunContext:  # pylint: disable=too-few-public-methods
    """Stand in for the run context carried by an activation capsule."""

    def __init__(self, user_id: str) -> None:
        """Create a run context for one signed-in user."""
        self.invocation = _FakeInvocationContext(user_id)

    def get_invocation_context(self) -> _FakeInvocationContext:
        """Return the invocation context for this request."""
        return self.invocation


class _FakeCapsule:  # pylint: disable=too-few-public-methods
    """Stand in for the activation capsule handed to a coded tool."""

    def __init__(self, user_id: str) -> None:
        """Attach a run context for one signed-in user."""
        self.parent_run_context = _FakeRunContext(user_id)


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

    def test_hosted_notes_are_separated_by_user(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Two signed-in users cannot read each other's notes."""
        alice = NotesStore(LocalDataRoot(tmp_path), user_folder="alice")
        bob = NotesStore(LocalDataRoot(tmp_path), user_folder="bob")
        alice.write_note("ideas.md", "alice note")
        bob.write_note("ideas.md", "bob note")
        assert alice.read_note("ideas.md") == "alice note"
        assert bob.read_note("ideas.md") == "bob note"
        capsule_args = {"activation_capsule": _FakeCapsule("alice")}
        assert RequestUser().folder_name(capsule_args, {"user_id": "bob"}) == "alice"
        monkeypatch.setenv("MAS_STUDIO_HOSTED_RUNTIME", str(tmp_path / "runtime"))
        with pytest.raises(ValueError, match="signed-in user"):
            RequestUser().folder_name({}, {"user_id": "alice"})

    def test_concurrent_note_writes_stay_complete(self, tmp_path: Path) -> None:
        """Concurrent writes to one note leave one complete version."""
        store = NotesStore(LocalDataRoot(tmp_path))
        payloads = [f"version-{index}-" + ("x" * 200) for index in range(8)]

        def write_one(content: str) -> str:
            """Write one complete note body."""
            return store.write_note("shared.md", content)

        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(write_one, payloads))
        assert results == ["Wrote note 'shared.md'."] * len(payloads)
        assert store.read_note("shared.md") in payloads

    def test_symlinked_notes_and_documents_are_refused(self, tmp_path: Path) -> None:
        """A symlink cannot escape the notes or documents folder."""
        outside = tmp_path / "outside.txt"
        outside.write_text("secret", encoding="utf-8")
        notes = tmp_path / "notes"
        documents = tmp_path / "documents"
        notes.mkdir()
        documents.mkdir()
        (notes / "leak.md").symlink_to(outside)
        (documents / "leak.md").symlink_to(outside)
        store = NotesStore(LocalDataRoot(tmp_path))
        library = DocumentLibrary(LocalDataRoot(tmp_path))
        with pytest.raises(ValueError, match="Symbolic link"):
            store.read_note("leak.md")
        with pytest.raises(ValueError, match="Symbolic link"):
            store.write_note("leak.md", "overwrite")
        with pytest.raises(ValueError, match="Symbolic link"):
            library.summarize_document("leak.md")
        with pytest.raises(ValueError, match="Symbolic link"):
            library.search_documents("secret")
        assert outside.read_text(encoding="utf-8") == "secret"

    def test_symlinked_library_roots_are_refused(self, tmp_path: Path) -> None:
        """A notes or documents root that is a symlink is refused."""
        real_notes = tmp_path / "real-notes"
        real_notes.mkdir()
        (tmp_path / "notes").symlink_to(real_notes)
        with pytest.raises(ValueError, match="symbolic link"):
            NotesStore(LocalDataRoot(tmp_path)).list_notes()

    def test_calculator_and_units_need_no_network(self) -> None:
        """Arithmetic and unit conversion run locally."""
        calculator = ExpressionCalculator()
        assert calculator.evaluate("(12 + 8) * 3") == "60"
        assert calculator.evaluate("9007199254740993") == "9007199254740993"
        with pytest.raises(ValueError, match="Division by zero"):
            calculator.evaluate("1 / 0")
        with pytest.raises(ValueError, match="Division by zero"):
            calculator.evaluate("0 ** -1")
        with pytest.raises(ValueError, match="not a real number"):
            calculator.evaluate("(-1) ** 0.5")
        converted = UnitConverter().convert(5, "km", "mi")
        assert converted.startswith("5 km = ")
        assert converted.endswith(" mi")
        assert UnitConverter().convert(32, "f", "c") == "32 f = 0 c"
        small = UnitConverter().convert(1, "mm", "mi")
        assert "0.000001" not in small
        assert "6.2137" in small.replace("e-0", "e-")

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

    def test_unreadable_documents_are_reported(self, tmp_path: Path) -> None:
        """A document that is not valid UTF-8 is reported instead of skipped."""
        documents = tmp_path / "documents"
        documents.mkdir()
        (documents / "broken.txt").write_bytes(b"\xff\xfe not utf-8")
        library = DocumentLibrary(LocalDataRoot(tmp_path))
        with pytest.raises(ValueError, match="not valid UTF-8"):
            library.search_documents("utf")

    def test_hosted_data_falls_back_to_the_runtime_folder(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An unwritable configured data directory falls back to the hosted runtime."""
        blocked = tmp_path / "blocked"
        blocked.write_text("not a directory", encoding="utf-8")
        monkeypatch.setenv("MAS_STUDIO_DATA_DIR", str(blocked))
        runtime = tmp_path / "runtime"
        data_dir = HostedData().writable_dir(Path(__file__).resolve().parents[2], runtime)
        assert data_dir == runtime / "data"
        probe = data_dir / "notes" / ".write-check"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()

    def test_clock_text_json_and_digest_stay_local(self, tmp_path: Path) -> None:
        """Clock, text, JSON, and digest tools run without a network."""
        clock = LocalClock()
        assert "T" in clock.current_time()
        assert len(clock.current_date()) == 10
        assert clock.timezone_name()
        text = TextToolkit()
        assert text.count_text("one two") == "7 characters, 2 words, 1 lines."
        assert text.change_case("mas studio", "title") == "Mas Studio"
        with pytest.raises(ValueError, match="upper, lower, or title"):
            text.change_case("mas studio", "snake")
        json_tools = JsonToolkit()
        assert json_tools.validate_json("[1, 2]") == "Valid JSON array."
        assert '"b": 2' in json_tools.format_json('{"b":2,"a":1}')
        with pytest.raises(ValueError, match="JSON is not valid"):
            json_tools.validate_json("{")
        documents = tmp_path / "documents"
        documents.mkdir()
        (documents / "welcome.txt").write_text("local digest", encoding="utf-8")
        digest = ContentDigest(LocalDataRoot(tmp_path))
        hashed = digest.hash_text("local digest")
        assert hashed.startswith("sha256:")
        assert digest.hash_document("welcome.txt").startswith("welcome.txt sha256:")
        with pytest.raises(ValueError, match="single file name"):
            digest.hash_document("../welcome.txt")
