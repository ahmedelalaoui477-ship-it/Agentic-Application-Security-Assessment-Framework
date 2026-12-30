#!/usr/bin/env python3
"""Score planted items against an architecture workspace.

Usage:
    python scripts/score_mapper.py <workspace> [--planted bench/planted/dvla/planted.yaml]

Reads <planted>/planted.yaml (default: bench/planted/dvla/planted.yaml) and,
for each planted item, checks whether any architecture item or sink in
<workspace>/architecture overlaps its file and lines.  Reports a found/missed
split by scanner_visible, plus the total.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent
DEFAULT_PLANTED = "bench/planted/dvla/planted.yaml"

ARCHITECTURE_FILES = (
    "components.yaml",
    "trust_boundaries.yaml",
    "entry_points.yaml",
    "data_flows.yaml",
    "security_controls.yaml",
    "sinks.yaml",
)


def _resolve(path: str | Path) -> Path:
    path = Path(path)
    if not path.is_absolute():
        path = ROOT / path
    return path


def _load_yaml(path: Path):
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise RuntimeError(f"cannot read {path}: {exc}") from exc


def _valid_lines(value) -> tuple[int, int] | None:
    if (
        not isinstance(value, list)
        or len(value) != 2
        or not all(isinstance(number, int) and not isinstance(number, bool) for number in value)
    ):
        return None
    start, end = value
    if start < 1 or start > end:
        return None
    return start, end


def _load_planted(path: Path) -> list[dict]:
    document = _load_yaml(path)
    if not isinstance(document, list):
        raise RuntimeError(f"{path} must contain a list of planted items")
    items = []
    for position, item in enumerate(document, start=1):
        if not isinstance(item, dict):
            raise RuntimeError(f"planted item {position} must be a mapping")
        items.append(item)
    return items


def _load_architecture_locations(workspace: Path) -> list[tuple[str, int, int]]:
    """Return (file, start, end) for every architecture item or sink."""
    architecture = workspace / "architecture"
    if not architecture.is_dir():
        raise RuntimeError(f"architecture directory not found: {architecture}")
    locations: list[tuple[str, int, int]] = []
    for name in ARCHITECTURE_FILES:
        path = architecture / name
        if not path.is_file():
            continue
        document = _load_yaml(path)
        if not isinstance(document, list):
            continue
        for item in document:
            if not isinstance(item, dict):
                continue
            file_name = item.get("file")
            lines = _valid_lines(item.get("lines"))
            if isinstance(file_name, str) and file_name and lines is not None:
                locations.append((file_name, lines[0], lines[1]))
    return locations


def _overlaps(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    return max(a_start, b_start) <= min(a_end, b_end)


def score(workspace: Path, planted: list[dict], locations: list[tuple[str, int, int]]) -> list[dict]:
    results: list[dict] = []
    for item in planted:
        file_name = item.get("file")
        lines = _valid_lines(item.get("lines"))
        scanner_visible = bool(item.get("scanner_visible"))
        found = False
        if isinstance(file_name, str) and file_name and lines is not None:
            for arch_file, start, end in locations:
                if arch_file == file_name and _overlaps(lines[0], lines[1], start, end):
                    found = True
                    break
        results.append(
            {
                "id": str(item.get("id", "")),
                "kind": str(item.get("kind", "")),
                "file": str(item.get("file", "")),
                "lines": list(lines) if lines else None,
                "scanner_visible": scanner_visible,
                "found": found,
            }
        )
    return results


def _table_row(columns, widths):
    return "  ".join(value.ljust(width) for value, width in zip(columns, widths)).rstrip()


def _print_report(results: list[dict]) -> None:
    total = len(results)
    headers = ["Id", "Kind", "File", "Lines", "Scanner", "Architecture"]
    rows = []
    for result in results:
        status = "found" if result["found"] else "missed"
        lines = result["lines"]
        lines_str = f"[{lines[0]},{lines[1]}]" if lines else "-"
        scanner = "visible" if result["scanner_visible"] else "hidden"
        rows.append(
            [
                result["id"],
                result["kind"],
                result["file"],
                lines_str,
                scanner,
                status,
            ]
        )
    widths = [len(h) for h in headers]
    for row in rows:
        for index, value in enumerate(row):
            widths[index] = max(widths[index], len(value))
    print(_table_row(headers, widths))
    print(_table_row(["-" * w for w in widths], widths))
    for row in rows:
        print(_table_row(row, widths))
    print()

    def split(label: str, predicate) -> tuple[int, int, int]:
        subset = [r for r in results if predicate(r)]
        found = sum(1 for r in subset if r["found"])
        missed = len(subset) - found
        return found, missed, len(subset)

    vis_found, vis_missed, vis_total = split("visible", lambda r: r["scanner_visible"])
    hid_found, hid_missed, hid_total = split("hidden", lambda r: not r["scanner_visible"])
    tot_found = sum(1 for r in results if r["found"])
    tot_missed = total - tot_found

    print("Split by scanner_visible:")
    print(f"  visible: found={vis_found} missed={vis_missed} total={vis_total}")
    print(f"  hidden:  found={hid_found} missed={hid_missed} total={hid_total}")
    print(f"  Total:   found={tot_found} missed={tot_missed} total={total}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Score planted items against an architecture workspace."
    )
    parser.add_argument("workspace", help="phase-1 workspace with an architecture/ directory")
    parser.add_argument(
        "--planted",
        default=DEFAULT_PLANTED,
        help="planted.yaml to score (default: bench/planted/dvla/planted.yaml)",
    )
    args = parser.parse_args(argv)

    workspace = _resolve(args.workspace)
    if not workspace.is_dir():
        print(f"score_mapper: workspace not found: {workspace}", file=sys.stderr)
        return 2
    planted_path = _resolve(args.planted)
    if not planted_path.is_file():
        print(f"score_mapper: planted file not found: {planted_path}", file=sys.stderr)
        return 2

    planted = _load_planted(planted_path)
    locations = _load_architecture_locations(workspace)
    results = score(workspace, planted, locations)
    _print_report(results)
    return 0


if __name__ == "__main__":
    sys.exit(main())
