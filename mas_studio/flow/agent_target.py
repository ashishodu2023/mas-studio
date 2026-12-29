"""Resolve the agent-server address entered in mas-studio flow."""

from __future__ import annotations

import ipaddress
from typing import Any

from mas_studio.flow.agent_target_error import AgentTargetError


class AgentTarget:
    """Host and port for the local agent server."""

    def __init__(self, host: str, port: int) -> None:
        """Store a validated local host and port."""
        self.host = host
        self.port = port

    @classmethod
    def from_values(cls, host: Any, port: Any) -> AgentTarget:
        """Build a target from studio Host and Port fields."""
        cleaned_host = str(host or "").strip().lower()
        if cleaned_host.startswith("[") and cleaned_host.endswith("]"):
            cleaned_host = cleaned_host[1:-1]
        if not cleaned_host:
            raise AgentTargetError("Enter a local host before connecting.")
        if not cls.is_local_host(cleaned_host):
            raise AgentTargetError("CONNECT accepts localhost or a local address only.")
        try:
            cleaned_port = int(str(port).strip())
        except (TypeError, ValueError) as exc:
            raise AgentTargetError("Enter a numeric port before connecting.") from exc
        if cleaned_port < 1 or cleaned_port > 65535:
            raise AgentTargetError("Port must be between 1 and 65535.")
        if cleaned_host == "localhost":
            cleaned_host = "127.0.0.1"
        return cls(cleaned_host, cleaned_port)

    @staticmethod
    def is_local_host(hostname: str) -> bool:
        """Return True for localhost and literal loopback or private addresses."""
        if hostname in {"localhost", "127.0.0.1", "::1"}:
            return True
        try:
            address = ipaddress.ip_address(hostname)
        except ValueError:
            return False
        return bool(address.is_loopback or address.is_private or address.is_link_local)

    def origin(self) -> str:
        """Return the HTTP origin for this agent server."""
        host = f"[{self.host}]" if ":" in self.host else self.host
        return f"http://{host}:{self.port}"
