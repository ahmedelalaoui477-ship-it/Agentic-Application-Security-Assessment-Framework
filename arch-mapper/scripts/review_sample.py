#!/usr/bin/env python3
"""Build a deterministic reviewer sample from an architecture directory.

Usage:
    python scripts/review_sample.py [architecture_dir] [--workspace runs/<name>] \
        [--target <target_dir>] [--seed 1] \
        [--out runs/<name>/review/sample.json]

With --workspace (or when architecture_dir is omitted), the architecture is
read from <workspace>/architecture and the sample is written to
<workspace>/review/sample.json by default. The workspace defaults to
runs/<target folder name> when --target is given.

The sample always contains every dismissed accounting entry, every sink,
every item whose basis is inferred, and every item whose description makes an
absence claim ("no control", "not found", or "no authentication"). If the map
has fewer than 80 items in total, it then samples 100% of the remaining
components, entry points, data flows and security controls; above that it
adds a seeded random 15% of the remaining items from those files.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

import yaml

RANDOM_SAMPLE_FILES = (
    "components.yaml",
    "entry_points.yaml",
    "data_flows.yaml",
    "security_controls.yaml",
)
INFERRED_FILES = (
    "components.yaml",
    "entry_points.yaml",
    "data_flows.yaml",
    "security_controls.yaml",
    "sinks.yaml",
)
SINK_FILE = "sinks.yaml"
ACCOUNTING_FILE = "accounting.yaml"
ALL_ITEM_FILES = (
    "components.yaml",
    "trust_boundaries.yaml",
    "entry_points.yaml",
    "data_flows.yaml",
    "security_controls.yaml",
    "sinks.yaml",
)
RANDOM_FRACTION = 0.15
SMALL_MAP_LIMIT = 80
ABSENCE_PHRASES = ("no control", "not found", "no authentication")


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create a deterministic reviewer sample from architecture YAML files."
    )
    parser.add_argument("architecture_dir", nargs="?", type=Path)
    parser.add_argument(
        "--workspace",
        type=Path,
        help="workspace directory (default: runs/<target folder name>)",
    )
    parser.add_argument(
        "--target",
        type=Path,
        help="target directory used to derive the default workspace",
    )
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="output JSON path (default: <workspace>/review/sample.json)",
    )
    args = parser.parse_args(argv)

    if (
        args.architecture_dir is not None
        and not (args.architecture_dir / "components.yaml").is_file()
    ):
        target_candidate = args.architecture_dir
        if args.target is None and (target_candidate / "architecture").is_dir():
            args.target = target_candidate
        if args.workspace is not None:
            workspace_candidate = args.workspace / "architecture"
            if workspace_candidate.is_dir():
                args.architecture_dir = workspace_candidate
        elif (target_candidate / "architecture").is_dir():
            args.architecture_dir = target_candidate / "architecture"

    if args.workspace is not None:
        workspace = args.workspace
    elif args.target is not None:
        workspace = Path("runs") / (
            args.target.name or args.target.resolve().name
        )
    elif args.architecture_dir is not None and args.architecture_dir.name == "architecture":
        workspace = args.architecture_dir.parent
    else:
        workspace = Path("runs") / "default"

    if args.architecture_dir is None:
        args.architecture_dir = workspace / "architecture"
    if args.out is None:
        args.out = workspace / "review" / "sample.json"
    args.workspace = workspace
    return args


def _load_yaml(path: Path) -> list | None:
    if not path.is_file():
        print(f"warning: architecture file not found: {path}", file=sys.stderr)
        return None
    try:
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        print(f"warning: cannot read {path}: {exc}", file=sys.stderr)
        return None
    if document is None:
        return []
    if not isinstance(document, list):
        print(f"warning: expected a list of items in {path}", file=sys.stderr)
        return None
    return [item for item in document if isinstance(item, dict)]


def _item_id(item: dict) -> str | None:
    value = item.get("id")
    return value if isinstance(value, str) and value else None


def _add(
    entries: dict[str, dict],
    order: list[str],
    item_id: str,
    source: str,
    kind: str,
    reason: str,
) -> None:
    entry = entries.get(item_id)
    if entry is None:
        entry = {
            "id": item_id,
            "source": source,
            "kind": kind,
            "reasons": [reason],
        }
        entries[item_id] = entry
        order.append(item_id)
    elif reason not in entry["reasons"]:
        entry["reasons"].append(reason)


def _is_absence_claim(item: dict) -> bool:
    description = item.get("description")
    if not isinstance(description, str):
        return False
    lowered = description.lower()
    return any(phrase in lowered for phrase in ABSENCE_PHRASES)


def build_sample(architecture_dir: Path, seed: int) -> dict:
    entries: dict[str, dict] = {}
    order: list[str] = []

    loaded: dict[str, list[dict]] = {
        filename: _load_yaml(architecture_dir / filename) or []
        for filename in ALL_ITEM_FILES
    }
    total_items = sum(len(items) for items in loaded.values())

    accounting = _load_yaml(architecture_dir / ACCOUNTING_FILE) or []
    for entry in sorted(
        accounting,
        key=lambda item: str(item.get("surface_id", "")),
    ):
        surface_id = entry.get("surface_id")
        if (
            isinstance(surface_id, str)
            and surface_id
            and entry.get("disposition") == "dismissed"
        ):
            _add(
                entries,
                order,
                surface_id,
                ACCOUNTING_FILE,
                "accounting",
                "dismissed",
            )

    for item in loaded[SINK_FILE]:
        item_id = _item_id(item)
        if item_id is not None:
            _add(entries, order, item_id, SINK_FILE, "item", "sink")

    for filename in INFERRED_FILES:
        for item in loaded[filename]:
            item_id = _item_id(item)
            if item_id is not None and item.get("basis") == "inferred":
                _add(entries, order, item_id, filename, "item", "inferred")

    for filename in ALL_ITEM_FILES:
        for item in loaded[filename]:
            item_id = _item_id(item)
            if item_id is not None and _is_absence_claim(item):
                _add(entries, order, item_id, filename, "item", "absence_claim")

    candidates: list[tuple[str, dict]] = []
    for filename in RANDOM_SAMPLE_FILES:
        for item in loaded[filename]:
            item_id = _item_id(item)
            if item_id is not None and item_id not in entries:
                candidates.append((filename, item))

    if total_items < SMALL_MAP_LIMIT:
        for filename, item in candidates:
            item_id = _item_id(item)
            if item_id is not None:
                _add(entries, order, item_id, filename, "item", "small_map")
    else:
        random_count = math.ceil(RANDOM_FRACTION * len(candidates))
        selected = random.Random(seed).sample(
            range(len(candidates)), min(random_count, len(candidates))
        )
        for index in sorted(selected):
            filename, item = candidates[index]
            item_id = _item_id(item)
            if item_id is not None:
                _add(entries, order, item_id, filename, "item", "random")

    sampled = [entries[item_id] for item_id in order]
    return {
        "seed": seed,
        "architecture": str(architecture_dir),
        "total_items": total_items,
        "sampled_count": len(sampled),
        "sampled_ids": [entry["id"] for entry in sampled],
        "items": sampled,
    }


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if not args.architecture_dir.is_dir():
        print(
            f"error: architecture directory not found: {args.architecture_dir}",
            file=sys.stderr,
        )
        return 1

    document = build_sample(args.architecture_dir, args.seed)
    try:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(
            json.dumps(document, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError as exc:
        print(f"error: cannot write {args.out}: {exc}", file=sys.stderr)
        return 1

    print(f"Sampled {document['sampled_count']} item(s) -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
