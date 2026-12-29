"""Named local MCP servers and the tools each one exposes."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LocalMcpProfile:
    """One loopback MCP server and the local tools it registers."""

    name: str
    port: int
    title: str
    tools: tuple[str, ...]


LOCAL_MCP_PROFILES: tuple[LocalMcpProfile, ...] = (
    LocalMcpProfile(
        "all",
        8765,
        "Local tools",
        (
            "list_notes",
            "read_note",
            "write_note",
            "calculate",
            "convert_units",
            "list_documents",
            "search_documents",
            "summarize_document",
            "current_time",
            "current_date",
            "timezone_name",
            "count_text",
            "change_case",
            "validate_json",
            "format_json",
            "hash_text",
            "hash_document",
        ),
    ),
    LocalMcpProfile("notes", 8766, "Notes", ("list_notes", "read_note", "write_note")),
    LocalMcpProfile("calculator", 8767, "Calculator", ("calculate", "convert_units")),
    LocalMcpProfile("documents", 8768, "Documents", ("list_documents", "search_documents", "summarize_document")),
    LocalMcpProfile("clock", 8769, "Clock", ("current_time", "current_date", "timezone_name")),
    LocalMcpProfile("text", 8770, "Text", ("count_text", "change_case")),
    LocalMcpProfile("json", 8771, "JSON", ("validate_json", "format_json")),
    LocalMcpProfile("digest", 8772, "Digest", ("hash_text", "hash_document")),
)
