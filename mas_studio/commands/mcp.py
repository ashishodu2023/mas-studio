"""Start the local MCP servers that expose mas-studio tools on localhost."""

from __future__ import annotations

import ipaddress
import sys

from mas_studio.local_mcp.local_mcp_fleet import LocalMcpFleet
from mas_studio.local_mcp.local_mcp_server import DEFAULT_HOST
from mas_studio.local_mcp.local_mcp_server import DEFAULT_PORT
from mas_studio.local_mcp.local_mcp_server import LocalMcpServer


class McpCommand:
    """CLI wrapper that starts the local MCP servers."""

    def __init__(self, host: str | None = None, port: int | None = None, profile: str = "fleet") -> None:
        """Store the bind address and whether to start one server or the fleet."""
        self.host = host or DEFAULT_HOST
        self.port = DEFAULT_PORT if port is None else port
        self.profile = profile.strip().lower() or "fleet"

    def run(self) -> int:
        """Start the MCP servers, or return 1 when the bind address is not loopback."""
        try:
            if self.profile == "fleet":
                fleet = LocalMcpFleet(host=self.host)
                for url in fleet.listen_urls():
                    print(f"Local MCP server listening on {url}")
                print("Tools stay on this machine. Stop the servers with Ctrl+C.")
                fleet.run()
                return 0
            server = LocalMcpServer(host=self.host, port=self.port, profile=self.profile)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(f"Local MCP server listening on {self.listen_url(server.host, server.port)}")
        print("Tools stay on this machine. Stop the server with Ctrl+C.")
        server.run()
        return 0

    @staticmethod
    def listen_url(host: str, port: int) -> str:
        """Return an HTTP URL, with brackets around an IPv6 literal."""
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            return f"http://{host}:{port}/mcp"
        if address.version == 6:
            return f"http://[{host}]:{port}/mcp"
        return f"http://{host}:{port}/mcp"
