#!/usr/bin/env python3
"""Spot-check architecture items against their cited source locations.

Usage:
    python scripts/spot_check.py [architecture_dir] [target_dir] \
        [--workspace runs/<name>] [--target <target_dir>] [--n 10] [--seed 1]

With --workspace (or when architecture_dir is omitted), the architecture is
read from <workspace>/architecture.

Randomly selects n items (seeded) from components.yaml, entry_points.yaml,
data_flows.yaml, security_controls.yaml and sinks.yaml, then prints each item's
metadata and the cited code with three lines of context on either side. Each
block ends with a "VERDICT: " line for the reviewer to complete.
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

import yaml

ITEM_FILES = (
    "components.yaml",
    "entry_points.yaml",
    "data_flows.yaml",
    "security_controls.yaml",
    "sinks.yaml",
)
CONTEXT_LINES = 3


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Print a seeded, readable spot-check report for architecture items."
    )
    parser.add_argument("architecture_dir", nargs="?", type=Path)
    parser.add_argument("target_dir", nargs="?", type=Path)
    parser.add_argument(
        "--workspace",
        type=Path,
        help="workspace directory (default: runs/<target folder name>)",
    )
    parser.add_argument(
        "--target",
        type=Path,
        help="target directory (alias for the second positional)",
    )
    parser.add_argument(
        "--n",
        type=int,
        default=10,
        help="number of items to sample (default: 10)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=0,
        help="random seed for reproducible sampling (default: 0)",
    )
    args = parser.parse_args(argv)

    if args.architecture_dir is not None and args.target_dir is not None:
        architecture_dir = args.architecture_dir
        target_dir = args.target or args.target_dir
    elif args.target is not None:
        target_dir = args.target
        architecture_dir = args.architecture_dir
    elif args.target_dir is None and args.architecture_dir is not None:
        target_dir = args.architecture_dir
        architecture_dir = None
    else:
        target_dir = args.target_dir
        architecture_dir = args.architecture_dir

    if target_dir is None:
        parser.error("a target directory is required (positional or --target)")
    workspace = args.workspace or (
        Path("runs") / (target_dir.name or target_dir.resolve().name)
    )
    if architecture_dir is None:
        architecture_dir = workspace / "architecture"

    args.architecture_dir = architecture_dir
    args.target_dir = target_dir
    args.workspace = workspace
    if args.n < 1:
        parser.error("--n must be at least 1")
    return args


def _load_items(architecture_dir: Path) -> list[tuple[str, dict]]:
    items: list[tuple[str, dict]] = []
    for filename in ITEM_FILES:
        path = architecture_dir / filename
        if not path.is_file():
            print(f"warning: architecture file not found: {path}", file=sys.stderr)
            continue
        try:
            document = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, yaml.YAMLError) as exc:
            print(f"warning: cannot read {path}: {exc}", file=sys.stderr)
            continue
        if document is None:
            continue
        if not isinstance(document, list):
            print(f"warning: expected a list of items in {path}", file=sys.stderr)
            continue
        for item in document:
            if isinstance(item, dict):
                items.append((filename, item))
    return items


def _valid_lines(item: dict) -> tuple[int, int] | None:
    lines = item.get("lines")
    if (
        not isinstance(lines, list)
        or len(lines) != 2
        or not all(
            isinstance(number, int) and not isinstance(number, bool)
            for number in lines
        )
    ):
        return None
    return lines[0], lines[1]


def _resolve_file(target_dir: Path, file_name: str) -> Path | None:
    candidate = Path(file_name)
    if candidate.is_absolute():
        return None
    try:
        resolved = (target_dir / candidate).resolve()
        resolved.relative_to(target_dir.resolve())
    except (OSError, ValueError):
        return None
    return resolved


def _print_code(target_dir: Path, item: dict) -> None:
    file_name = item.get("file")
    lines = _valid_lines(item)
    if not isinstance(file_name, str) or not file_name or lines is None:
        print("File: -")
        print("Code: (no file and lines cited)")
        return

    start, end = lines
    print(f"File: {file_name}:{start}-{end}")
    if start < 1 or start > end:
        print(f"Code: (invalid line range {start}-{end})")
        return

    resolved = _resolve_file(target_dir, file_name)
    if resolved is None or not resolved.is_file():
        print(f"Code: (file not found under target directory: {file_name})")
        return
    try:
        source = resolved.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        print(f"Code: (cannot read {file_name}: {exc})")
        return

    if start > len(source):
        print(
            f"Code: (cited lines {start}-{end} outside {file_name}, "
            f"which has {len(source)} line(s))"
        )
        return

    context_start = max(1, start - CONTEXT_LINES)
    context_end = min(len(source), end + CONTEXT_LINES)
    width = len(str(context_end))
    print("Code:")
    for number in range(context_start, context_end + 1):
        text = source[number - 1]
        marker = ">" if start <= number <= end else " "
        print(f"{marker} {number:>{width}} | {text}")


def _print_item(
    index: int, total: int, filename: str, item: dict, target_dir: Path
) -> None:
    item_id = item.get("id")
    item_id = item_id if isinstance(item_id, str) and item_id else "-"
    name = item.get("name")
    name = name if isinstance(name, str) and name else "-"
    description = item.get("description")

    print("=" * 78)
    print(f"[{index}/{total}] {item_id} ({filename})")
    print(f"Name: {name}")
    print("Description:")
    if isinstance(description, str) and description:
        for line in description.splitlines():
            print(f"  {line}")
    else:
        print("  -")
    _print_code(target_dir, item)
    print("VERDICT: ")


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if not args.architecture_dir.is_dir():
        print(
            f"error: architecture directory not found: {args.architecture_dir}",
            file=sys.stderr,
        )
        return 1
    if not args.target_dir.is_dir():
        print(f"error: target directory not found: {args.target_dir}", file=sys.stderr)
        return 1

    items = _load_items(args.architecture_dir)
    if not items:
        print("error: no architecture items found", file=sys.stderr)
        return 1

    count = min(args.n, len(items))
    indices = random.Random(args.seed).sample(range(len(items)), count)
    indices.sort()

    for position, index in enumerate(indices, start=1):
        if position > 1:
            print()
        filename, item = items[index]
        _print_item(position, count, filename, item, args.target_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
