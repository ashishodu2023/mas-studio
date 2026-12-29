"""Start the local mas-studio MCP servers on loopback."""

from __future__ import annotations

import threading
import time

from mas_studio.local_mcp.local_mcp_profile import LOCAL_MCP_PROFILES
from mas_studio.local_mcp.local_mcp_server import DEFAULT_HOST
from mas_studio.local_mcp.local_mcp_server import LocalMcpServer


class LocalMcpFleet:
    """Run the combined and grouped local MCP servers together."""

    def __init__(self, host: str = DEFAULT_HOST) -> None:
        """Create one local MCP server for each profile."""
        self.host = host
        self.servers = tuple(
            LocalMcpServer(host=host, port=profile.port, profile=profile.name) for profile in LOCAL_MCP_PROFILES
        )

    def listen_urls(self) -> tuple[str, ...]:
        """Return the local MCP URLs this fleet will serve."""
        urls: list[str] = []
        for server in self.servers:
            host = f"[{server.host}]" if ":" in server.host else server.host
            urls.append(f"http://{host}:{server.port}/mcp")
        return tuple(urls)

    def run(self) -> None:
        """Start every local MCP server and keep the process alive."""
        for server in self.servers[1:]:
            # FastMCP.run blocks, so grouped servers stay on daemon threads.
            thread = threading.Thread(target=server.run, name=f"mcp-{server.profile.name}", daemon=True)
            thread.start()
        time.sleep(0.2)
        self.servers[0].run()
