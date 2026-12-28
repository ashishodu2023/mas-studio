"""Starter examples are indexed and have registered fixtures."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


class TestLocalExamples:
    """The three local starters appear in the examples index and fixture tree."""

    def test_examples_index_lists_the_local_starters(self) -> None:
        """docs/examples.md names each local starter and links its page."""
        text = (REPO_ROOT / "docs" / "examples.md").read_text(encoding="utf-8")
        assert "examples/basic/notes.md" in text
        assert "examples/basic/calculator.md" in text
        assert "examples/basic/documents.md" in text
        assert (REPO_ROOT / "docs" / "examples" / "basic" / "notes.md").is_file()
        assert (REPO_ROOT / "docs" / "examples" / "basic" / "calculator.md").is_file()
        assert (REPO_ROOT / "docs" / "examples" / "basic" / "documents.md").is_file()

    def test_fixtures_are_registered_for_the_local_starters(self) -> None:
        """Each local starter has a fixture under tests/fixtures/basic."""
        fixtures = {
            "notes": REPO_ROOT / "tests" / "fixtures" / "basic" / "notes" / "list_notes.hocon",
            "calculator": REPO_ROOT / "tests" / "fixtures" / "basic" / "calculator" / "add.hocon",
            "documents": REPO_ROOT / "tests" / "fixtures" / "basic" / "documents" / "list_documents.hocon",
        }
        for agent, path in fixtures.items():
            text = path.read_text(encoding="utf-8")
            assert f'"agent": "basic/{agent}"' in text
