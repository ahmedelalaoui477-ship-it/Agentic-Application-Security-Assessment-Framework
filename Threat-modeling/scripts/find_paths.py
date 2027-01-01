#!/usr/bin/env python3
"""Find candidate directed paths from Phase 1 entry points and data stores.

Usage:
    python scripts/find_paths.py ARCHITECTURE_DIR RUN_DIR \
        [--max-depth N] [--max-paths-per-pair N] [--max-total-paths N]

Writes RUN_DIR/candidate_paths.yaml. Paths use the same directed links as
check_threats.py (data flow from -> to, EP -> component, component -> SNK).
"""

from __future__ import annotations

import argparse
import sys
from collections import deque
from pathlib import Path
from typing import Any

import yaml

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from map_links import build_directed_links, load_architecture


def shortest_path(
    adjacency: dict[str, set[str]],
    start: str,
    end: str,
    max_depth: int | None = None,
) -> list[str] | None:
    if start == end:
        return [start]
    queue: deque[list[str]] = deque([[start]])
    seen = {start}
    while queue:
        path = queue.popleft()
        for neighbor in sorted(adjacency.get(path[-1], set())):
            if neighbor in seen:
                continue
            next_path = path + [neighbor]
            if max_depth is not None and len(next_path) - 1 > max_depth:
                continue
            if neighbor == end:
                return next_path
            seen.add(neighbor)
            queue.append(next_path)
    return None


def count_simple_paths(
    adjacency: dict[str, set[str]],
    start: str,
    end: str,
    max_depth: int,
    max_paths: int,
) -> tuple[int, bool, bool]:
    count = 0
    depth_cut = False
    cap_hit = False

    def visit(node: str, path: list[str]) -> None:
        nonlocal count, depth_cut, cap_hit
        if count >= max_paths:
            cap_hit = True
            return
        if node == end and len(path) > 1:
            count += 1
            if count >= max_paths:
                cap_hit = True
            return
        if len(path) - 1 >= max_depth:
            if any(
                neighbor not in path
                for neighbor in adjacency.get(node, set())
            ):
                depth_cut = True
            return
        for neighbor in sorted(adjacency.get(node, set())):
            if neighbor in path:
                continue
            path.append(neighbor)
            visit(neighbor, path)
            path.pop()
            if count >= max_paths:
                cap_hit = True
                return

    visit(start, [start])
    return count, depth_cut, cap_hit


def explicit_sensitive_ids(
    architecture: dict[str, list[dict[str, Any]]]
) -> tuple[list[str], list[str], bool]:
    components = architecture.get("components.yaml", [])
    flows = architecture.get("data_flows.yaml", [])
    marker_present = any(
        "sensitive" in item for item in components + flows
    )
    sensitive_components = sorted(
        {
            item["id"]
            for item in components
            if item.get("sensitive") is True and isinstance(item.get("id"), str)
        }
    )
    sensitive_flow_targets = sorted(
        {
            item["to"]
            for item in flows
            if item.get("sensitive") is True and isinstance(item.get("to"), str)
        }
    )
    return sensitive_components, sensitive_flow_targets, marker_present


def find_paths(
    architecture_dir: Path,
    max_depth: int,
    max_paths_per_pair: int,
    max_total_paths: int,
) -> dict[str, Any]:
    errors: list[str] = []
    architecture = load_architecture(architecture_dir, errors.append)
    adjacency = build_directed_links(architecture)

    components = architecture.get("components.yaml", [])
    entry_points = architecture.get("entry_points.yaml", [])
    sinks = architecture.get("sinks.yaml", [])

    data_stores = sorted(
        {
            item["id"]
            for item in components
            if item.get("type") == "datastore" and isinstance(item.get("id"), str)
        }
    )
    entry_point_ids = sorted(
        {
            item["id"]
            for item in entry_points
            if isinstance(item.get("id"), str)
        }
    )
    sink_ids = sorted(
        {
            item["id"]
            for item in sinks
            if isinstance(item.get("id"), str)
        }
    )

    sensitive_components, sensitive_flow_targets, sensitive_marker = (
        explicit_sensitive_ids(architecture)
    )
    sensitive_ids = sorted(
        set(sensitive_components) | set(sensitive_flow_targets)
    )

    missing_fields: list[str] = []
    if not any("type" in item for item in components):
        missing_fields.append(
            "data stores: components.yaml has no explicit 'type' field"
        )
    elif not data_stores:
        missing_fields.append(
            "data stores: no component is marked with type: datastore"
        )
    if not sensitive_marker:
        missing_fields.append(
            "sensitive data: no explicit 'sensitive' field on components or "
            "data_flows (no sensitive data was inferred from names or text)"
        )
    missing_fields.extend(errors)

    starts = sorted(set(entry_point_ids) | set(data_stores))
    ends = sorted(set(sink_ids) | set(data_stores) | set(sensitive_ids))

    groups: list[dict[str, Any]] = []
    cut: list[dict[str, Any]] = []
    total_paths = 0
    stop_all = False

    for start in starts:
        for end in ends:
            if start == end:
                continue
            shortest = shortest_path(adjacency, start, end, max_depth)
            if shortest is None:
                if shortest_path(adjacency, start, end) is not None:
                    cut.append(
                        {
                            "start": start,
                            "end": end,
                            "reason": "max_depth",
                            "limit": max_depth,
                        }
                    )
                continue
            remaining = max_total_paths - total_paths
            if remaining <= 0:
                cut.append(
                    {
                        "start": start,
                        "end": end,
                        "reason": "max_total_paths",
                        "limit": max_total_paths,
                    }
                )
                stop_all = True
                break

            count, depth_cut, cap_hit = count_simple_paths(
                adjacency,
                start,
                end,
                max_depth,
                max_paths_per_pair + 1,
            )
            reasons: list[str] = []
            if depth_cut:
                reasons.append("max_depth")
                cut.append(
                    {
                        "start": start,
                        "end": end,
                        "reason": "max_depth",
                        "limit": max_depth,
                    }
                )
            if count > max_paths_per_pair or cap_hit:
                count = min(count, max_paths_per_pair)
                reasons.append("max_paths_per_pair")
                cut.append(
                    {
                        "start": start,
                        "end": end,
                        "reason": "max_paths_per_pair",
                        "limit": max_paths_per_pair,
                    }
                )
            if count > remaining:
                count = remaining
                reasons.append("max_total_paths")
                cut.append(
                    {
                        "start": start,
                        "end": end,
                        "reason": "max_total_paths",
                        "limit": max_total_paths,
                    }
                )
            groups.append(
                {
                    "start": start,
                    "end": end,
                    "count": count,
                    "shortest": shortest,
                    "truncated": bool(reasons),
                    **({"cut_reasons": sorted(set(reasons))} if reasons else {}),
                }
            )
            total_paths += count
            if total_paths >= max_total_paths:
                stop_all = True
                break
        if stop_all:
            break

    return {
        "architecture": str(architecture_dir),
        "starts": {
            "entry_points": entry_point_ids,
            "data_stores": data_stores,
        },
        "ends": {
            "sinks": sink_ids,
            "data_stores": data_stores,
            "sensitive": sensitive_ids,
            "sensitive_components": sensitive_components,
            "sensitive_flow_targets": sensitive_flow_targets,
        },
        "missing_fields": missing_fields,
        "limits": {
            "max_depth": max_depth,
            "max_paths_per_pair": max_paths_per_pair,
            "max_total_paths": max_total_paths,
        },
        "total_paths": total_paths,
        "groups": groups,
        "cut": cut,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Find candidate directed paths and write candidate_paths.yaml."
    )
    parser.add_argument("architecture_dir", type=Path)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--max-depth", type=int, default=20)
    parser.add_argument("--max-paths-per-pair", type=int, default=1000)
    parser.add_argument("--max-total-paths", type=int, default=10000)
    args = parser.parse_args(argv)

    if args.max_depth < 0 or args.max_paths_per_pair < 1 or args.max_total_paths < 1:
        parser.error("limits must be non-negative/positive integers")

    result = find_paths(
        args.architecture_dir,
        args.max_depth,
        args.max_paths_per_pair,
        args.max_total_paths,
    )
    args.run_dir.mkdir(parents=True, exist_ok=True)
    output = args.run_dir / "candidate_paths.yaml"
    output.write_text(
        yaml.safe_dump(
            result,
            sort_keys=False,
            allow_unicode=True,
            default_flow_style=False,
            width=1000,
        ),
        encoding="utf-8",
    )
    print(
        f"Wrote {output}: {result['total_paths']} paths, "
        f"{len(result['groups'])} start/end groups, "
        f"{len(result['cut'])} limit cut(s)"
    )
    for missing in result["missing_fields"]:
        print(f"MISSING: {missing}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
