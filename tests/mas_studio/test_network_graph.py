"""Graph extraction for the local starter networks."""

from pathlib import Path

from mas_studio.flow.network_graph import NetworkGraph

REPO_ROOT = Path(__file__).resolve().parents[2]


class TestNetworkGraph:
    """Each local starter exposes a front man and its local tools."""

    def test_notes_graph_lists_the_local_note_tools(self) -> None:
        """The notes network graph connects the assistant to the note tools."""
        graph = NetworkGraph.from_hocon(REPO_ROOT / "registries" / "basic" / "notes.hocon")
        assert graph.front_man == "notes_assistant"
        assert graph.tags == ["basic", "local"]
        assert graph.max_steps == 16
        assert [node["id"] for node in graph.nodes] == [
            "notes_assistant",
            "list_notes",
            "read_note",
            "write_note",
        ]
        assert graph.nodes[1]["kind"] == "coded_tool"
        assert {"source": "notes_assistant", "target": "write_note"} in graph.edges

    def test_calculator_and_documents_graphs_have_local_tools(self) -> None:
        """Calculator and documents graphs include their local coded tools."""
        calculator = NetworkGraph.from_hocon(REPO_ROOT / "registries" / "basic" / "calculator.hocon")
        documents = NetworkGraph.from_hocon(REPO_ROOT / "registries" / "basic" / "documents.hocon")
        assert calculator.front_man == "calculator_assistant"
        assert [edge["target"] for edge in calculator.edges] == ["calculate", "convert_units"]
        assert documents.front_man == "documents_assistant"
        assert "summarize_document" in [node["id"] for node in documents.nodes]

    def test_malformed_tool_entries_are_skipped(self, tmp_path: Path) -> None:
        """A non-object tools entry does not break graph extraction."""
        path = tmp_path / "broken.hocon"
        path.write_text(
            """
            {
              tools: [
                "not-an-object",
                { name: "helper", class: "helper.Helper" }
              ]
            }
            """,
            encoding="utf-8",
        )
        graph = NetworkGraph.from_hocon(path)
        assert [node["id"] for node in graph.nodes] == ["helper"]
