"""Local Host and Port checks for studio CONNECT."""

import pytest

from mas_studio.flow.agent_target import AgentTarget
from mas_studio.flow.agent_target_error import AgentTargetError


class TestAgentTarget:
    """CONNECT accepts loopback and private addresses only."""

    def test_localhost_becomes_loopback(self) -> None:
        """A localhost host resolves to the loopback agent origin."""
        target = AgentTarget.from_values("localhost", "8080")
        assert target.origin() == "http://127.0.0.1:8080"

    def test_private_address_is_accepted(self) -> None:
        """A private address entered by the user is treated as local."""
        target = AgentTarget.from_values("192.168.1.20", 8080)
        assert target.origin() == "http://192.168.1.20:8080"

    def test_public_host_is_rejected(self) -> None:
        """A public hostname is refused."""
        with pytest.raises(AgentTargetError):
            AgentTarget.from_values("example.com", "8080")
