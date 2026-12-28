"""Rewrite user-facing UI strings served from the installed web UI package.

The prebuilt frontend is shipped inside the nsflow package. This module changes
only the strings a browser displays. Protocol keys, import paths, and package
names stay as the installed packages require.
"""

from pathlib import Path

PRODUCT = "mas-studio"
FLOW = "mas-studio flow"
ICON_NAME = "mas-studio-icon.png"

# Longest phrases first so a shorter replacement cannot cut a longer one.
_UI_REPLACEMENTS = (
    ("Neuro AI - Multi-Agent Accelerator Client", FLOW),
    ("Neuro AI MAA", FLOW),
    (
        "This agent is managed by a remote NeuroSan server. Detailed configuration is not available locally.",
        "This agent is managed by a remote agent server. Detailed configuration is not available locally.",
    ),
    ("Failed to connect to NeuroSan server.", "Failed to connect to the agent server."),
    ("Check NeuroSan server.", "Check the agent server."),
    ("Failed to load NeuroSan config", "Failed to load the agent server config"),
    ("NeuroSan config loaded", "Agent server config loaded"),
    ("NeuroSanContext config updated", "Agent server config updated"),
    ("use NeuroSan server", "use the agent server"),
    ("the neuro-san server is running", "the agent server is running"),
    ("neuro-san-studio saved this network", "mas-studio saved this network"),
    ("Load Existing needs neuro-san-studio", "Load Existing needs mas-studio"),
    ("Star neuro-san-studio", "Star mas-studio"),
    ("https://github.com/cognizant-ai-lab/neuro-san-studio", "https://github.com/ashishodu2023/mas-studio"),
    ("https://api.github.com/repos/cognizant-ai-lab/neuro-san-studio", "https://api.github.com/repos/ashishodu2023/mas-studio"),
    ("neuro-san-studio", PRODUCT),
    ("neuro-san v. ", "runtime v. "),
    ("nsflow v. ", "mas-studio flow v. "),
    ("https://github.com/cognizant-ai-lab/neuro-san-studio", "https://github.com/ashishodu2023/mas-studio"),
    ("https://github.com/cognizant-ai-lab/neuro-san", "https://github.com/ashishodu2023/mas-studio"),
    ("https://github.com/cognizant-ai-lab/nsflow", "https://github.com/ashishodu2023/mas-studio"),
    ("https://api.github.com/repos/cognizant-ai-lab/neuro-san-studio", "https://api.github.com/repos/ashishodu2023/mas-studio"),
    ("https://github.com/cognizant-ai-lab/mas-studio", "https://github.com/ashishodu2023/mas-studio"),
    ("https://api.github.com/repos/cognizant-ai-lab/mas-studio", "https://api.github.com/repos/ashishodu2023/mas-studio"),
    ("useNeuroSan must be used within a NeuroSanProvider", "The agent server connection is not ready."),
    ('label:"neuro-san"', 'label:"runtime"'),
    ('label:"nsflow"', 'label:"mas-studio flow"'),
    (
        'description:"This client: the editor, the chat panel and the FastAPI backend."',
        'description:"The mas-studio flow editor, chat panel, and local UI server."',
    ),
)


def icon_path() -> Path:
    """Return the mas-studio icon shipped with this package."""
    return Path(__file__).resolve().parent / ICON_NAME


def brand_html(html: str) -> str:
    """Return index.html with the mas-studio flow title and icon."""
    branded = html.replace("<title>Neuro AI MAA</title>", f"<title>{FLOW}</title>")
    branded = branded.replace('href="/nsflow.svg"', f'href="/{ICON_NAME}"')
    branded = branded.replace('type="image/svg+xml"', 'type="image/png"')
    return branded


def brand_javascript(source: str) -> str:
    """Return the UI bundle with user-facing product names replaced."""
    branded = source
    for old, new in _UI_REPLACEMENTS:
        branded = branded.replace(old, new)
    return branded
