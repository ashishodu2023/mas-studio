"""Local studio connectors and MCP servers."""

from __future__ import annotations

import asyncio
from typing import Any

from mas_studio.local_mcp.local_mcp_profile import LOCAL_MCP_PROFILES


class ConnectorCatalog:
    """List the local connectors and MCP servers the studio can show."""

    def list_connectors(self, agent_host: str = "127.0.0.1", agent_port: str = "8080") -> list[dict[str, Any]]:
        """Return local connector records for the studio Connector tab."""
        connectors: list[dict[str, Any]] = [
            {
                "id": "agent-server",
                "kind": "connector",
                "title": "Agent server",
                "url": self._origin(agent_host, agent_port),
                "tools": [],
                "start": "mas-studio run",
            },
            {
                "id": "flow-api",
                "kind": "connector",
                "title": "Flow API",
                "url": "http://127.0.0.1:8090",
                "tools": [],
                "start": "mas-studio run",
            },
        ]
        for profile in LOCAL_MCP_PROFILES:
            connectors.append(
                {
                    "id": f"mcp-{profile.name}",
                    "kind": "mcp",
                    "title": f"{profile.title} MCP",
                    "url": f"http://127.0.0.1:{profile.port}/mcp",
                    "tools": list(profile.tools),
                    "start": "mas-studio mcp",
                }
            )
        return connectors

    async def with_status(self, agent_host: str = "127.0.0.1", agent_port: str = "8080") -> list[dict[str, Any]]:
        """Return connectors with a loopback listening check for each address."""
        connectors = self.list_connectors(agent_host, agent_port)
        checks = [self._listening(item.get("url", "")) for item in connectors]
        listening = await asyncio.gather(*checks)
        for item, is_up in zip(connectors, listening, strict=True):
            item["listening"] = bool(is_up)
        return connectors

    async def _listening(self, url: str) -> bool:
        """Return True when a loopback host and port accept a TCP connection."""
        host, port = self._host_port(url)
        if not host or port is None:
            return False
        try:
            _reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout=0.25)
        except (TimeoutError, OSError):
            return False
        writer.close()
        await writer.wait_closed()
        return True

    @staticmethod
    def _host_port(url: str) -> tuple[str, int | None]:
        """Parse a local HTTP URL into host and port."""
        cleaned = url.strip()
        if cleaned.startswith("http://"):
            cleaned = cleaned[7:]
        hostport = cleaned.split("/", 1)[0]
        if hostport.startswith("["):
            host, _, rest = hostport[1:].partition("]")
            if not rest.startswith(":"):
                return host, 80
            try:
                return host, int(rest[1:])
            except ValueError:
                return host, None
        if ":" not in hostport:
            return hostport, 80
        host, raw_port = hostport.rsplit(":", 1)
        try:
            return host, int(raw_port)
        except ValueError:
            return host, None

    @staticmethod
    def _origin(host: str, port: str) -> str:
        """Return an HTTP origin, with brackets around an IPv6 literal."""
        cleaned = host.strip() or "127.0.0.1"
        wrapped = f"[{cleaned}]" if ":" in cleaned else cleaned
        return f"http://{wrapped}:{port}"
