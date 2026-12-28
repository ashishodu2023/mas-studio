"""mas-studio flow is a Node.js frontend served from this repository."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PUBLIC = REPO_ROOT / "frontend" / "public"


def test_node_frontend_uses_mas_studio_flow_title_and_icon() -> None:
    """The window title, brand, and icon are local mas-studio flow assets."""
    html = (PUBLIC / "index.html").read_text(encoding="utf-8")
    script = (PUBLIC / "app.js").read_text(encoding="utf-8")
    styles = (PUBLIC / "styles.css").read_text(encoding="utf-8")
    assert "<title>mas-studio flow</title>" in html
    assert "/mas-studio-icon.png" in html
    assert (PUBLIC / "mas-studio-icon.png").is_file()
    assert "Starter networks" in script
    assert "Chat needs a local model." in script
    assert "--header: #2c1458" in styles
    assert "--paper: #f4eefc" in styles
    for forbidden in ("Cognizant", "Neuro AI", "nsflow", "NeuroSan"):
        assert forbidden not in html
        assert forbidden not in script
        assert forbidden not in styles


def test_previous_ui_package_is_not_a_runtime_dependency() -> None:
    """The install list no longer pulls the previous UI package."""
    requirements = (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8")
    constraints = (REPO_ROOT / "constraints.txt").read_text(encoding="utf-8")
    assert "nsflow" not in requirements
    assert "nsflow" not in constraints
