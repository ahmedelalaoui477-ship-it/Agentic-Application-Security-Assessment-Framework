#!/usr/bin/env python3
"""Verify that a Phase 2 run's approval is still valid.

Compares current file hashes in RUN_DIR against the hashes recorded in
RUN_DIR/approvals.yaml. Reports which files changed, are missing, or are new.

Usage:
    python scripts/verify_phase2.py RUN_DIR

Exits 0 if the approval is still valid (no file changes), non-zero otherwise.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import yaml


def file_hashes(run_dir: Path) -> dict[str, str]:
    hashes: dict[str, str] = {}
    for path in sorted(run_dir.rglob("*")):
        if path.is_file():
            relative = path.relative_to(run_dir).as_posix()
            # The approvals.yaml file is the approval record itself, not
            # part of the run's content; exclude it from comparison.
            if relative == "approvals.yaml":
                continue
            hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]

    if len(argv) != 1:
        print("usage: python scripts/verify_phase2.py RUN_DIR", file=sys.stderr)
        return 2

    run_dir = Path(argv[0])
    if not run_dir.is_dir():
        print(f"ERROR: run directory not found: {run_dir}", file=sys.stderr)
        return 2

    approval_path = run_dir / "approvals.yaml"
    if not approval_path.is_file():
        print(f"ERROR: no approvals.yaml found in {run_dir}", file=sys.stderr)
        return 2

    try:
        approval = yaml.safe_load(approval_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"ERROR: cannot read approvals.yaml: {exc}", file=sys.stderr)
        return 2

    if not isinstance(approval, dict) or "file_hashes" not in approval:
        print("ERROR: approvals.yaml has no file_hashes", file=sys.stderr)
        return 2

    recorded: dict[str, str] = approval.get("file_hashes", {})
    if not isinstance(recorded, dict):
        print("ERROR: file_hashes in approvals.yaml is not a mapping",
              file=sys.stderr)
        return 2

    current = file_hashes(run_dir)

    recorded_set = set(recorded.keys())
    current_set = set(current.keys())

    missing = sorted(recorded_set - current_set)
    new = sorted(current_set - recorded_set)
    changed = sorted(
        name for name in (recorded_set & current_set)
        if recorded[name] != current[name]
    )

    name = approval.get("name", run_dir.name)
    decision = approval.get("decision", "unknown")
    approved_at = approval.get("approved_at", "unknown")

    if not missing and not new and not changed:
        print(f"Approval for {name} is still valid (decision: {decision}, "
              f"approved: {approved_at}).")
        return 0

    print(f"Approval for {name} is NO LONGER VALID (decision: {decision}, "
          f"approved: {approved_at}).")
    if changed:
        print("  Changed files:")
        for name_ in changed:
            print(f"    {name_}")
    if missing:
        print("  Missing files:")
        for name_ in missing:
            print(f"    {name_}")
    if new:
        print("  New files:")
        for name_ in new:
            print(f"    {name_}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
