"""Local MCP server checks that do not need a model or a cloud key."""

from pathlib import Path

import pytest

from mas_studio.local_mcp.local_mcp_server import LocalMcpServer


class TestLocalMcpServer:
    """The MCP server exposes the local tools and refuses a public bind address."""

    def test_public_bind_address_is_refused(self) -> None:
        """The MCP server does not listen on a public address."""
        with pytest.raises(ValueError, match="localhost or a private address"):
            LocalMcpServer(host="8.8.8.8", port=8765)

    def test_registered_tools_cover_notes_calculator_and_documents(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Each local tool is registered and can run without a cloud key."""
        monkeypatch.setenv("MAS_STUDIO_DATA_DIR", str(tmp_path))
        (tmp_path / "documents").mkdir()
        (tmp_path / "documents" / "welcome.txt").write_text(
            "Welcome to mas-studio. Local tools stay on this machine.",
            encoding="utf-8",
        )
        server = LocalMcpServer(host="127.0.0.1", port=8765)
        names = {tool.name for tool in server.mcp._tool_manager.list_tools()}  # pylint: disable=protected-access
        assert names == {
            "list_notes",
            "read_note",
            "write_note",
            "calculate",
            "convert_units",
            "list_documents",
            "search_documents",
            "summarize_document",
        }
        assert server.write_note("ideas.md", "local note") == "Wrote note 'ideas.md'."
        assert server.read_note("ideas.md") == "local note"
        assert server.calculate("2 + 2") == "4"
        assert "welcome.txt" in server.list_documents()
        assert "mas-studio" in server.search_documents("mas-studio")
        assert "Welcome to mas-studio." in server.summarize_document("welcome.txt")
