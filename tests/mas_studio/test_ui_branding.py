"""Browser-facing UI strings use the mas-studio name."""

from mas_studio.ui_branding import brand_html
from mas_studio.ui_branding import brand_javascript


def test_index_html_uses_mas_studio_title_and_icon() -> None:
    """The window title and favicon no longer use the upstream UI names."""
    html = '<link rel="icon" type="image/svg+xml" href="/nsflow.svg" />\n<title>Neuro AI MAA</title>'
    branded = brand_html(html)
    assert "<title>mas-studio flow</title>" in branded
    assert "/mas-studio-icon.png" in branded
    assert "Neuro AI MAA" not in branded
    assert "nsflow.svg" not in branded


def test_ui_bundle_replaces_visible_product_names() -> None:
    """Visible labels change, and the agent-server protocol key stays intact."""
    source = (
        'children:"Neuro AI - Multi-Agent Accelerator Client"'
        ' NEURO_SAN_SERVER_HOST'
        ' "Failed to connect to NeuroSan server."'
        ' ["neuro-san v. ",t.neuroSan]'
        ' ["nsflow v. ",t.nsflow]'
    )
    branded = brand_javascript(source)
    assert "mas-studio flow" in branded
    assert "Neuro AI" not in branded
    assert "NeuroSan" not in branded
    assert "neuro-san v." not in branded
    assert "nsflow v." not in branded
    assert "NEURO_SAN_SERVER_HOST" in branded


def test_installed_ui_bundle_drops_upstream_display_names() -> None:
    """The served bundle uses mas-studio flow labels and keeps the protocol version keys."""
    from pathlib import Path

    import nsflow

    from mas_studio.ui_branding import brand_html
    from mas_studio.ui_branding import brand_javascript

    root = Path(nsflow.__file__).resolve().parent / "prebuilt_frontend" / "dist"
    html = brand_html((root / "index.html").read_text(encoding="utf-8"))
    javascript = brand_javascript((root / "assets" / "index.js").read_text(encoding="utf-8"))
    assert "<title>mas-studio flow</title>" in html
    assert "Neuro AI MAA" not in html
    assert "Neuro AI" not in javascript
    assert "Cognizant" not in javascript
    assert "cognizant-ai-lab" not in javascript
    assert "Failed to connect to NeuroSan server." not in javascript
    assert 'label:"mas-studio flow"' in javascript
    assert "mas-studio flow v. " in javascript
    assert "editoritor" not in javascript
    assert "nsflow v." not in javascript
    assert 'label:"nsflow"' not in javascript
    assert 'o("nsflow")' in javascript
    assert 'o("neuro-san")' in javascript
