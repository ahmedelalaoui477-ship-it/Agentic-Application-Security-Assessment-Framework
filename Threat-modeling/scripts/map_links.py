"""Shared Phase 1 architecture loading and directed map-path links."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any, Callable

import yaml

ARCH_FILES = {
    "components.yaml": "CMP",
    "trust_boundaries.yaml": "TB",
    "entry_points.yaml": "EP",
    "data_flows.yaml": "DF",
    "security_controls.yaml": "SC",
    "sinks.yaml": "SNK",
}


def load_architecture(
    architecture_dir: Path,
    report_error: Callable[[str], None],
) -> dict[str, list[dict[str, Any]]]:
    architecture: dict[str, list[dict[str, Any]]] = {}
    for filename in ARCH_FILES:
        path = architecture_dir / filename
        if not path.is_file():
            report_error(f"{filename}: file not found in architecture folder")
            continue
        try:
            document = yaml.safe_load(path.read_text(encoding="utf-8"))
        except Exception as exc:
            report_error(f"{filename}: cannot read YAML: {exc}")
            continue
        if not isinstance(document, list):
            report_error(f"{filename}: expected a list of items")
            continue
        architecture[filename] = [
            item for item in document if isinstance(item, dict)
        ]
    return architecture


def build_directed_links(
    architecture: dict[str, list[dict[str, Any]]],
) -> dict[str, set[str]]:
    """Build directed links from data flows, entry points, and sinks."""
    adjacency: dict[str, set[str]] = defaultdict(set)

    def link(source: Any, target: Any) -> None:
        if isinstance(source, str) and isinstance(target, str):
            adjacency[source].add(target)

    for item in architecture.get("data_flows.yaml", []):
        link(item.get("from"), item.get("to"))

    for item in architecture.get("entry_points.yaml", []):
        link(item.get("id"), item.get("component"))

    for item in architecture.get("sinks.yaml", []):
        link(item.get("component"), item.get("id"))

    return dict(adjacency)
