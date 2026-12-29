"""Agent and tool graph extracted from a starter HOCON network."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from pyhocon import ConfigFactory
from pyhocon import ConfigTree
from pyhocon.exceptions import ConfigException

logger = logging.getLogger(__name__)
logging.getLogger("pyhocon.config_parser").setLevel(logging.ERROR)


class NetworkGraph:  # pylint: disable=too-many-instance-attributes
    """Nodes, edges, and limits for one served network."""

    def __init__(self, parsed: dict[str, Any]) -> None:
        """Store the parsed graph fields."""
        self.nodes: list[dict[str, Any]] = list(parsed.get("nodes", []))
        self.edges: list[dict[str, str]] = list(parsed.get("edges", []))
        self.front_man: str = str(parsed.get("front_man", ""))
        self.tags: list[str] = list(parsed.get("tags", []))
        self.max_steps: int | None = parsed.get("max_steps")
        self.max_execution_seconds: int | None = parsed.get("max_execution_seconds")
        self.description: str = str(parsed.get("description", ""))
        self.sample_queries: list[str] = list(parsed.get("sample_queries", []))

    @classmethod
    def from_hocon(cls, path: Path) -> NetworkGraph:
        """Parse a HOCON network file into a graph the studio can draw."""
        config = cls._parse(path)
        nodes, edges, front_man = cls._tools(path, config)
        metadata = config.get("metadata", {}) or {}
        max_steps = config.get("max_steps", None)
        max_seconds = config.get("max_execution_seconds", None)
        return cls(
            {
                "nodes": nodes,
                "edges": edges,
                "front_man": front_man,
                "tags": [str(tag) for tag in list(metadata.get("tags", []) or [])],
                "max_steps": int(max_steps) if max_steps is not None else None,
                "max_execution_seconds": int(max_seconds) if max_seconds is not None else None,
                "description": str(metadata.get("description", "") or path.stem),
                "sample_queries": [str(query) for query in list(metadata.get("sample_queries", []) or [])],
            }
        )

    @staticmethod
    def _parse(path: Path) -> ConfigTree:
        """Read one HOCON network, reporting parse failures with the path."""
        try:
            return ConfigFactory.parse_file(str(path))
        except (ConfigException, OSError, ValueError) as exc:
            logger.error("Could not parse network file %s: %s", path, exc)
            raise

    @staticmethod
    def _tools(path: Path, config: ConfigTree) -> tuple[list[dict[str, Any]], list[dict[str, str]], str]:
        """Return graph nodes, edges, and the front-man name."""
        nodes: list[dict[str, Any]] = []
        edges: list[dict[str, str]] = []
        front_man = ""
        for index, tool in enumerate(list(config.get("tools", []) or [])):
            if not hasattr(tool, "get"):
                logger.error("Network file %s has a tools entry that is not an object", path)
                continue
            name = str(tool.get("name", "")).strip()
            if not name:
                logger.error("Network file %s has a tool without a name", path)
                continue
            if index == 0:
                front_man = name
            class_name = str(tool.get("class", "") or "").strip()
            children = [str(child) for child in list(tool.get("tools", []) or [])]
            function = tool.get("function", {}) or {}
            nodes.append(
                {
                    "id": name,
                    "kind": "coded_tool" if class_name else "agent",
                    "class": class_name,
                    "description": str(function.get("description", "") or ""),
                    "tools": children,
                }
            )
            for child in children:
                edges.append({"source": name, "target": child})
        return nodes, edges, front_man

    def as_payload(self) -> dict[str, Any]:
        """Return the graph fields the flow API includes with a network."""
        return {
            "front_man": self.front_man,
            "tags": self.tags,
            "max_steps": self.max_steps,
            "max_execution_seconds": self.max_execution_seconds,
            "graph": {"nodes": self.nodes, "edges": self.edges},
        }
