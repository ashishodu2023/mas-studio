"""Expose local mas-studio tools over MCP on localhost."""

from __future__ import annotations

import ipaddress
from typing import Any

from mas_studio.local_mcp.local_mcp_profile import LOCAL_MCP_PROFILES
from mas_studio.local_mcp.local_mcp_profile import LocalMcpProfile
from mas_studio.local_tools.content_digest import ContentDigest
from mas_studio.local_tools.document_library import DocumentLibrary
from mas_studio.local_tools.expression_calculator import ExpressionCalculator
from mas_studio.local_tools.json_toolkit import JsonToolkit
from mas_studio.local_tools.local_clock import LocalClock
from mas_studio.local_tools.notes_store import NotesStore
from mas_studio.local_tools.text_toolkit import TextToolkit
from mas_studio.local_tools.unit_converter import UnitConverter
from mcp.server.fastmcp import FastMCP  # pylint: disable=wrong-import-order

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765


class LocalMcpServer:  # pylint: disable=too-many-instance-attributes
    """Serve one local MCP profile on a loopback address."""

    def __init__(
        self,
        host: str = DEFAULT_HOST,
        port: int = DEFAULT_PORT,
        profile: str = "all",
    ) -> None:
        """Create an MCP server that binds only to a loopback address."""
        self.host = self._require_local_host(host)
        self.port = port
        self.profile = self._require_profile(profile)
        self.notes = NotesStore()
        self.calculator = ExpressionCalculator()
        self.units = UnitConverter()
        self.documents = DocumentLibrary()
        self.clock = LocalClock()
        self.text = TextToolkit()
        self.json_tools = JsonToolkit()
        self.digest = ContentDigest()
        self.mcp = FastMCP(
            f"mas-studio-{self.profile.name}",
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

    def current_time(self) -> str:
        """Return the local date and time."""
        return self.clock.current_time()

    def current_date(self) -> str:
        """Return the local calendar date."""
        return self.clock.current_date()

    def timezone_name(self) -> str:
        """Return the local timezone name."""
        return self.clock.timezone_name()

    def count_text(self, text: str) -> str:
        """Count characters, words, and lines in local text."""
        try:
            return self.text.count_text(text)
        except ValueError as exc:
            return str(exc)

    def change_case(self, text: str, style: str) -> str:
        """Restyle local text as upper, lower, or title case."""
        try:
            return self.text.change_case(text, style)
        except ValueError as exc:
            return str(exc)

    def validate_json(self, text: str) -> str:
        """Check whether local text is valid JSON."""
        try:
            return self.json_tools.validate_json(text)
        except ValueError as exc:
            return str(exc)

    def format_json(self, text: str) -> str:
        """Pretty-print local JSON text."""
        try:
            return self.json_tools.format_json(text)
        except ValueError as exc:
            return str(exc)

    def hash_text(self, text: str) -> str:
        """Return the SHA-256 digest of local text."""
        try:
            return self.digest.hash_text(text)
        except ValueError as exc:
            return str(exc)

    def hash_document(self, name: str) -> str:
        """Return the SHA-256 digest of one local document."""
        try:
            return self.digest.hash_document(name)
        except ValueError as exc:
            return str(exc)
        except OSError as exc:
            return f"Could not hash document '{name}': {exc}"

    def _register_tools(self) -> tuple[str, ...]:
        """Register the tools that belong to this MCP profile."""
        catalog: dict[str, tuple[Any, str]] = {
            "list_notes": (self.list_notes, "List note files in the local data/notes folder."),
            "read_note": (self.read_note, "Read one note from the local data/notes folder."),
            "write_note": (self.write_note, "Write one note into the local data/notes folder."),
            "calculate": (self.calculate, "Evaluate an arithmetic expression on this machine."),
            "convert_units": (self.convert_units, "Convert a value between common local units."),
            "list_documents": (self.list_documents, "List document files in the local data/documents folder."),
            "search_documents": (self.search_documents, "Search local documents for a query string."),
            "summarize_document": (self.summarize_document, "Summarize one local document."),
            "current_time": (self.current_time, "Return the local date and time."),
            "current_date": (self.current_date, "Return the local calendar date."),
            "timezone_name": (self.timezone_name, "Return the local timezone name."),
            "count_text": (self.count_text, "Count characters, words, and lines in local text."),
            "change_case": (self.change_case, "Restyle local text as upper, lower, or title case."),
            "validate_json": (self.validate_json, "Check whether local text is valid JSON."),
            "format_json": (self.format_json, "Pretty-print local JSON text."),
            "hash_text": (self.hash_text, "Return the SHA-256 digest of local text."),
            "hash_document": (self.hash_document, "Return the SHA-256 digest of one local document."),
        }
        names: list[str] = []
        for name in self.profile.tools:
            entry = catalog.get(name)
            if entry is None:
                raise ValueError(f"Unknown local MCP tool '{name}'.")
            handler, description = entry
            self.mcp.add_tool(handler, name=name, description=description)
            names.append(name)
        return tuple(names)

    @staticmethod
    def _require_profile(profile: str) -> LocalMcpProfile:
        """Return a known MCP profile, or raise when the name is unknown."""
        wanted = profile.strip().lower() or "all"
        for item in LOCAL_MCP_PROFILES:
            if item.name == wanted:
                return item
        known = ", ".join(item.name for item in LOCAL_MCP_PROFILES)
        raise ValueError(f"Unknown MCP profile '{profile}'. Use one of: {known}.")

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
