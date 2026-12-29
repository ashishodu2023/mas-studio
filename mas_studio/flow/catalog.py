"""Starter networks shown by mas-studio flow."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from pyhocon.exceptions import ConfigException

from mas_studio.flow.network_graph import NetworkGraph

logger = logging.getLogger(__name__)

STARTERS = (
    ("basic/notes", "registries/basic/notes.hocon", "notes"),
    ("basic/calculator", "registries/basic/calculator.hocon", "calculator"),
    ("basic/documents", "registries/basic/documents.hocon", "documents"),
)

_DESCRIPTION = re.compile(r'"description"\s*:\s*"((?:\\.|[^"\\])*)"', re.DOTALL)
_SAMPLE = re.compile(r'"sample_queries"\s*:\s*\[(.*?)\]', re.DOTALL)
_QUOTED = re.compile(r'"((?:\\.|[^"\\])*)"')


def repo_root() -> Path:
    """Return the project root that holds the starter registries."""
    return Path.cwd()


def list_networks(root: Path | None = None) -> list[dict[str, Any]]:
    """Return the starter networks the local UI can open."""
    base = root or repo_root()
    networks = []
    for network_id, relative, title in STARTERS:
        path = base / relative
        if path.is_file():
            networks.append(_network_payload(network_id, title, path))
    return networks


def get_network(network_id: str, root: Path | None = None) -> dict[str, Any] | None:
    """Return one starter network, or None when the name is not served."""
    wanted = network_id.strip().strip("/")
    for item in list_networks(root):
        if item["id"] == wanted:
            return item
    return None


def _network_payload(network_id: str, title: str, path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    description_match = _DESCRIPTION.search(text)
    description = description_match.group(1) if description_match else title
    samples: list[str] = []
    sample_match = _SAMPLE.search(text)
    if sample_match:
        samples = [item.group(1) for item in _QUOTED.finditer(sample_match.group(1))]
    payload: dict[str, Any] = {
        "id": network_id,
        "title": title,
        "description": description,
        "sample_queries": samples,
        "path": str(path),
        "folder": network_id.split("/", 1)[0] if "/" in network_id else "",
        "front_man": "",
        "tags": [],
        "max_steps": None,
        "max_execution_seconds": None,
        "graph": {"nodes": [], "edges": []},
    }
    try:
        graph = NetworkGraph.from_hocon(path)
    except (ConfigException, OSError, ValueError, TypeError, AttributeError) as exc:
        logger.error("Could not build the graph for %s: %s", network_id, exc)
        return payload
    payload["description"] = graph.description or description
    payload["sample_queries"] = graph.sample_queries or samples
    payload.update(graph.as_payload())
    return payload
