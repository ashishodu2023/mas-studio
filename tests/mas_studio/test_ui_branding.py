"""mas-studio flow is a Node.js frontend served from this repository."""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PUBLIC = REPO_ROOT / "frontend" / "public"
FORBIDDEN_BRANDS = ("Cognizant", "Neuro AI", "nsflow", "NeuroSan")
STANDALONE_SAN = re.compile(r"\bSAN\b")


class TestUiBranding:
    """Brand, icon, and forbidden product names for the Node frontend."""

    def test_node_frontend_uses_mas_studio_flow_title_and_icon(self) -> None:
        """The window title, brand, and icon are local mas-studio flow assets."""
        html = (PUBLIC / "index.html").read_text(encoding="utf-8")
        script = (PUBLIC / "app.js").read_text(encoding="utf-8")
        styles = (PUBLIC / "styles.css").read_text(encoding="utf-8")
        assert "<title>mas-studio flow</title>" in html
        assert "/mas-studio-icon.png" in html
        assert (PUBLIC / "mas-studio-icon.png").is_file()
        assert "Agent Networks" in script
        assert "Available Agents" in script
        assert "CONNECT" in script
        assert 'id="agent-search"' in html
        assert 'id="sidebar"' in html
        assert 'id="chat-pane"' in html
        assert "Chat needs a local model." in script
        assert "--header: #134e4a" in styles
        assert "--paper: #f1f5f9" in styles
        assert "--accent: #0d9488" in styles
        assert "#2c1458" not in styles
        assert "#f4eefc" not in styles
        assert "textContent" in script
        assert "innerHTML" not in script
        for source in (html, script, styles):
            for forbidden in FORBIDDEN_BRANDS:
                assert forbidden not in source
            assert STANDALONE_SAN.search(source) is None

    def test_previous_ui_package_is_not_a_runtime_dependency(self) -> None:
        """The install list no longer pulls the previous UI package."""
        requirements = (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8")
        constraints = (REPO_ROOT / "constraints.txt").read_text(encoding="utf-8")
        assert "nsflow" not in requirements
        assert "nsflow" not in constraints
