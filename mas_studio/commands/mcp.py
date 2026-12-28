"""Start the local MCP server that exposes mas-studio tools on localhost."""

from __future__ import annotations

import sys

from mas_studio.local_mcp.local_mcp_server import DEFAULT_HOST
from mas_studio.local_mcp.local_mcp_server import DEFAULT_PORT
from mas_studio.local_mcp.local_mcp_server import LocalMcpServer


class McpCommand:  # pylint: disable=too-few-public-methods
    """CLI wrapper that starts the local MCP server."""

    def __init__(self, host: str | None = None, port: int | None = None) -> None:
        """Store the bind address for the local MCP server."""
        self.host = host or DEFAULT_HOST
        self.port = DEFAULT_PORT if port is None else port

    def run(self) -> int:
        """Start the MCP server, or return 1 when the bind address is not local."""
        try:
            server = LocalMcpServer(host=self.host, port=self.port)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(f"Local MCP server listening on http://{server.host}:{server.port}/mcp")
        print("Tools stay on this machine. Stop the server with Ctrl+C.")
        server.run()
        return 0
