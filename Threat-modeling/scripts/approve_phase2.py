#!/usr/bin/env python3
"""Record a human approval for a Phase 2 run.

Only for PASS, or NEEDS HUMAN with a written NOTE=. Records file hashes so
that if any file in the run directory changes, the approval is no longer
valid.

Usage:
    python scripts/approve_phase2.py RUN_DIR [NOTE=...]

Exits 0 when approval is recorded, non-zero otherwise.
"""

from __future__ import annotations

import datetime
import hashlib
import os
import sys
from pathlib import Path

import yaml


def file_hashes(run_dir: Path) -> dict[str, str]:
    hashes: dict[str, str] = {}
    for path in sorted(run_dir.rglob("*")):
        if path.is_file():
            relative = path.relative_to(run_dir).as_posix()
            hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]

    if len(argv) < 1:
        print("usage: python scripts/approve_phase2.py RUN_DIR [NOTE=...]",
              file=sys.stderr)
        return 2

    run_dir = Path(argv[0])
    if not run_dir.is_dir():
        print(f"ERROR: run directory not found: {run_dir}", file=sys.stderr)
        return 2

    note = os.environ.get("NOTE", "")

    summary_path = run_dir / "summary.md"
    if not summary_path.is_file():
        print("ERROR: summary.md not found; run make phase2 first",
              file=sys.stderr)
        return 2

    # Read decision from summary.md.
    decision = ""
    for line in summary_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("DECISION:"):
            decision = line[len("DECISION:"):].strip()
            break

    if decision not in ("PASS", "NEEDS HUMAN"):
        print(
            f"ERROR: cannot approve a run with decision '{decision}'; "
            "only PASS or NEEDS HUMAN may be approved",
            file=sys.stderr,
        )
        return 2

    if decision == "NEEDS HUMAN" and not note:
        print("ERROR: NEEDS HUMAN requires NOTE= to explain why approval is given",
              file=sys.stderr)
        return 2

    approval_path = run_dir / "approvals.yaml"
    if approval_path.is_file():
        print("ERROR: approval already exists for this run; refusing to overwrite",
              file=sys.stderr)
        return 2

    doc = {
        "name": run_dir.name,
        "run_dir": str(run_dir),
        "decision": decision,
        "note": note,
        "approved_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "file_hashes": file_hashes(run_dir),
    }
    approval_path.write_text(
        yaml.safe_dump(doc, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    note_text = f" - note: {note}" if note else ""
    print(f"Approved {run_dir.name} with decision {decision}{note_text}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
