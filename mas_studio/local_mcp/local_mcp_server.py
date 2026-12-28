"""Expose local mas-studio tools over MCP on localhost."""

from __future__ import annotations

import ipaddress
from typing import Any

from mas_studio.local_tools.document_library import DocumentLibrary
from mas_studio.local_tools.expression_calculator import ExpressionCalculator
from mas_studio.local_tools.notes_store import NotesStore
from mas_studio.local_tools.unit_converter import UnitConverter
from mcp.server.fastmcp import FastMCP  # pylint: disable=wrong-import-order

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765


class LocalMcpServer:  # pylint: disable=too-many-instance-attributes
    """Serve the local notes, calculator, and document tools over MCP."""

    def __init__(self, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> None:
        """Create an MCP server that binds only to a loopback address."""
        self.host = self._require_local_host(host)
        self.port = port
        self.notes = NotesStore()
        self.calculator = ExpressionCalculator()
        self.units = UnitConverter()
        self.documents = DocumentLibrary()
        self.mcp = FastMCP(
            "mas-studio-local",
            instructions="Local mas-studio tools. They stay on this machine.",
            host=self.host,
            port=self.port,
            stateless_http=True,
            json_response=True,
        )
        self._tool_names = self._register_tools()

    def tool_names(self) -> tuple[str, ...]:
        """Return the registered local tool names."""
        return self._tool_names

    def run(self) -> None:
        """Start the MCP server with streamable HTTP on the configured local address."""
        self.mcp.run(transport="streamable-http")

    def list_notes(self) -> str:
        """List note files in the local data/notes folder."""
        try:
            return self.notes.list_notes()
        except ValueError as exc:
            return str(exc)
        except OSError as exc:
            return f"Could not list notes: {exc}"

    def read_note(self, name: str) -> str:
        """Read one note from the local data/notes folder."""
        try:
            return self.notes.read_note(name)
        except ValueError as exc:
            return str(exc)
        except OSError as exc:
            return f"Could not read note '{name}': {exc}"

    def write_note(self, name: str, content: str) -> str:
        """Write one note into the local data/notes folder."""
        try:
            return self.notes.write_note(name, content)
        except ValueError as exc:
            return str(exc)
        except OSError as exc:
            return f"Could not write note '{name}': {exc}"

    def calculate(self, expression: str) -> str:
        """Evaluate an arithmetic expression on this machine."""
        try:
            return self.calculator.evaluate(expression)
        except ValueError as exc:
            return str(exc)

    def convert_units(self, value: float, from_unit: str, to_unit: str) -> str:
        """Convert a value between common local units."""
        try:
            return self.units.convert(float(value), from_unit, to_unit)
        except (TypeError, ValueError) as exc:
            return str(exc)

    def list_documents(self) -> str:
        """List document files in the local data/documents folder."""
        try:
            return self.documents.list_documents()
        except ValueError as exc:
            return str(exc)
        except OSError as exc:
            return f"Could not list documents: {exc}"

    def search_documents(self, query: str) -> str:
        """Search local documents for a query string."""
        try:
            return self.documents.search_documents(query)
        except ValueError as exc:
            return str(exc)
        except OSError as exc:
            return f"Could not search documents: {exc}"

    def summarize_document(self, name: str, max_sentences: int = 3) -> str:
        """Summarize one local document with its opening sentences."""
        try:
            return self.documents.summarize_document(name, max_sentences)
        except (TypeError, ValueError) as exc:
            return str(exc)
        except OSError as exc:
            return f"Could not summarize document '{name}': {exc}"

    def _register_tools(self) -> tuple[str, ...]:
        """Register each local tool with the MCP server."""
        tools: tuple[tuple[Any, str, str], ...] = (
            (self.list_notes, "list_notes", "List note files in the local data/notes folder."),
            (self.read_note, "read_note", "Read one note from the local data/notes folder."),
            (self.write_note, "write_note", "Write one note into the local data/notes folder."),
            (self.calculate, "calculate", "Evaluate an arithmetic expression on this machine."),
            (self.convert_units, "convert_units", "Convert a value between common local units."),
            (self.list_documents, "list_documents", "List document files in the local data/documents folder."),
            (self.search_documents, "search_documents", "Search local documents for a query string."),
            (self.summarize_document, "summarize_document", "Summarize one local document."),
        )
        for handler, name, description in tools:
            self.mcp.add_tool(handler, name=name, description=description)
        return tuple(name for _handler, name, _description in tools)

    @staticmethod
    def _require_local_host(host: str) -> str:
        """Refuse a bind address that is not a loopback address."""
        cleaned = host.strip() or DEFAULT_HOST
        if cleaned == "localhost":
            return cleaned
        try:
            address = ipaddress.ip_address(cleaned)
        except ValueError as exc:
            raise ValueError("The local MCP server binds only to a loopback address.") from exc
        if address.is_loopback and not address.is_unspecified:
            return cleaned
        raise ValueError("The local MCP server binds only to a loopback address.")
