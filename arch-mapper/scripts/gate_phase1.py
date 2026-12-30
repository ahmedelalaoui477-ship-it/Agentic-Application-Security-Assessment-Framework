#!/usr/bin/env python3
"""Evaluate phase-1 quality gates.

Usage:
    python scripts/gate_phase1.py [--workspace runs/<name>] [--target <target>] \
        [--config config/gates.yaml] [--architecture <dir>] \
        [--review <review.yaml>] [--sample <sample.json>] [--surface <surface.json>]

With --workspace, architecture, review, sample and surface default to the
workspace paths. The workspace defaults to runs/<target folder name>.

Prints PASS/FAIL for each configured criterion and an overall verdict. Exits
with status 1 when any criterion fails or gate inputs cannot be evaluated.

Besides the four required criteria, the optional `max_open_findings_total`
limits open findings (default 0). It is enforced for high-severity findings;
medium and low findings are counted and reported but never fail the gate.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR = Path(__file__).resolve().parent / "validate_architecture.py"
GATE_KEYS = (
    "max_validator_errors",
    "max_unaccounted",
    "max_reviewer_error_rate",
    "max_open_high_findings",
)
SUMMARY_RE = re.compile(r"Summary:\s+(\d+)\s+error\(s\)")
COVERAGE_RE = re.compile(r"Coverage:\s+.*?(\d+)\s+unaccounted")
RESOLVED_STATUSES = {"resolved", "rebuttal_accepted"}


def _finding_status(finding: dict) -> str:
    """Return the effective status of a review finding.

    Legacy reviews use ``resolved: true``; newer reviews use a ``status``
    field written by the reviewer during a re-check.
    """
    if finding.get("resolved") is True:
        return "resolved"
    status = finding.get("status")
    if isinstance(status, str) and status in {
        "resolved",
        "still_open",
        "rebuttal_accepted",
        "rebuttal_rejected",
    }:
        return status
    return "still_open"


def _finding_open(finding: dict) -> bool:
    return _finding_status(finding) not in RESOLVED_STATUSES


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate phase-1 quality gates.")
    parser.add_argument(
        "--config", type=Path, default=ROOT / "config" / "gates.yaml"
    )
    parser.add_argument(
        "--workspace",
        type=Path,
        default=None,
        help="workspace directory (default: runs/<target folder name>)",
    )
    parser.add_argument(
        "--architecture", type=Path, default=None
    )
    parser.add_argument("--target", type=Path, default=None)
    parser.add_argument(
        "--review", type=Path, default=None
    )
    parser.add_argument(
        "--sample", type=Path, default=None
    )
    parser.add_argument(
        "--surface",
        type=Path,
        default=None,
        help="optional surface JSON passed to validate_architecture.py",
    )
    args = parser.parse_args(argv)

    if args.target is None:
        if args.workspace is not None:
            args.target = Path("targets") / args.workspace.name
        else:
            args.target = Path("targets") / "dvla"
    workspace = args.workspace or (
        Path("runs") / (args.target.name or args.target.resolve().name)
    )
    if args.architecture is None:
        args.architecture = workspace / "architecture"
    if args.review is None:
        args.review = workspace / "review" / "review.yaml"
    if args.sample is None:
        args.sample = workspace / "review" / "sample.json"
    if args.surface is None:
        candidate = workspace / "facts" / "surface.json"
        args.surface = candidate if candidate.is_file() else None
    args.workspace = workspace
    return args


def _load_yaml(path: Path) -> object:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _load_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def _sample_ids(document: object) -> list[str]:
    if isinstance(document, list):
        raw_items = document
    elif isinstance(document, dict):
        raw_items = None
        for key in ("sampled_ids", "items", "sample"):
            if key in document:
                raw_items = document.get(key)
                break
        if raw_items is None:
            raise ValueError("sample has no 'sampled_ids', 'items' or 'sample' list")
    else:
        raise ValueError("sample must be an object or a list")

    if not isinstance(raw_items, list):
        raise ValueError("sample item list must be a list")

    ids: list[str] = []
    seen: set[str] = set()
    for item in raw_items:
        if isinstance(item, str):
            item_id = item
        elif isinstance(item, dict) and isinstance(item.get("id"), str):
            item_id = item["id"]
        else:
            raise ValueError("every sample item must be a string or have an id")
        if not item_id:
            raise ValueError("sample ids must be non-empty strings")
        if item_id not in seen:
            seen.add(item_id)
            ids.append(item_id)
    return ids


def _verdict_value(value: object) -> str | None:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str) and value in {"true", "false", "unverifiable"}:
        return value
    return None


def _validator_metrics(
    architecture: Path, target: Path, surface: Path | None
) -> tuple[int, int]:
    command = [sys.executable, str(VALIDATOR), str(architecture), str(target)]
    if surface is not None:
        command.extend(["--surface", str(surface)])
    result = subprocess.run(command, capture_output=True, text=True)
    summary = SUMMARY_RE.search(result.stdout)
    if summary is None:
        raise RuntimeError(
            "could not parse validator summary: "
            + (result.stdout.strip() or result.stderr.strip())
        )
    coverage = COVERAGE_RE.search(result.stdout)
    unaccounted = int(coverage.group(1)) if coverage is not None else 0
    return int(summary.group(1)), unaccounted


def _criterion(name: str, value: float, maximum: float, display: str) -> bool:
    passed = value <= maximum + 1e-12
    print(
        f"{name}: {display.format(value)} "
        f"(max {display.format(maximum)}): {'PASS' if passed else 'FAIL'}"
    )
    return passed


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)

    try:
        config = _load_yaml(args.config)
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        print(f"error: cannot read gate config {args.config}: {exc}", file=sys.stderr)
        print("OVERALL: FAIL")
        return 1
    if not isinstance(config, dict):
        print(f"error: gate config must be a mapping: {args.config}", file=sys.stderr)
        print("OVERALL: FAIL")
        return 1
    missing = [key for key in GATE_KEYS if key not in config]
    if missing:
        print(
            "error: gate config missing: " + ", ".join(missing),
            file=sys.stderr,
        )
        print("OVERALL: FAIL")
        return 1
    try:
        max_validator_errors = int(config["max_validator_errors"])
        max_unaccounted = int(config["max_unaccounted"])
        max_reviewer_error_rate = float(config["max_reviewer_error_rate"])
        max_open_high_findings = int(config["max_open_high_findings"])
        max_open_findings_total = int(
            config.get("max_open_findings_total", 0)
        )
    except (TypeError, ValueError) as exc:
        print(f"error: invalid gate config value: {exc}", file=sys.stderr)
        print("OVERALL: FAIL")
        return 1

    try:
        sample = _load_json(args.sample)
        sample_ids = _sample_ids(sample)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"error: cannot read sample {args.sample}: {exc}", file=sys.stderr)
        print("OVERALL: FAIL")
        return 1

    try:
        review = _load_yaml(args.review)
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        print(f"error: cannot read review {args.review}: {exc}", file=sys.stderr)
        print("OVERALL: FAIL")
        return 1
    if not isinstance(review, dict):
        print(f"error: review must be a mapping: {args.review}", file=sys.stderr)
        print("OVERALL: FAIL")
        return 1

    try:
        validator_errors, unaccounted = _validator_metrics(
            args.architecture, args.target, args.surface
        )
    except (OSError, RuntimeError) as exc:
        print(f"error: validator run failed: {exc}", file=sys.stderr)
        print("OVERALL: FAIL")
        return 1

    verdicts = review.get("verdicts")
    if not isinstance(verdicts, list):
        print("error: review field 'verdicts' must be a list", file=sys.stderr)
        print("OVERALL: FAIL")
        return 1
    false_verdicts = sum(
        1
        for verdict in verdicts
        if isinstance(verdict, dict)
        and _verdict_value(verdict.get("verdict")) == "false"
    )

    findings = review.get("findings")
    if not isinstance(findings, list):
        print("error: review field 'findings' must be a list", file=sys.stderr)
        print("OVERALL: FAIL")
        return 1
    open_findings = [
        finding
        for finding in findings
        if isinstance(finding, dict) and _finding_open(finding)
    ]
    open_high_findings = sum(
        1 for finding in open_findings if finding.get("severity") == "high"
    )
    open_medium_findings = sum(
        1 for finding in open_findings if finding.get("severity") == "medium"
    )
    open_low_findings = sum(
        1 for finding in open_findings if finding.get("severity") == "low"
    )
    open_findings_total = len(open_findings)

    sampled_count = len(sample_ids)
    error_rate = false_verdicts / sampled_count if sampled_count else 0.0

    results = [
        _criterion(
            "validator_errors",
            validator_errors,
            max_validator_errors,
            "{:.0f}",
        ),
        _criterion("unaccounted", unaccounted, max_unaccounted, "{:.0f}"),
        _criterion(
            "reviewer_error_rate",
            error_rate,
            max_reviewer_error_rate,
            "{:.4f}",
        ),
        _criterion(
            "open_high_findings",
            open_high_findings,
            max_open_high_findings,
            "{:.0f}",
        ),
    ]

    # Medium and low findings are report-only: only high-severity findings
    # count against max_open_findings_total.
    total_passed = open_high_findings <= max_open_findings_total
    report_only = open_findings_total > open_high_findings
    print(
        f"open_findings_total: {open_findings_total} "
        f"(high {open_high_findings}, medium {open_medium_findings}, "
        f"low {open_low_findings}) (max {max_open_findings_total}): "
        f"{'PASS' if total_passed else 'FAIL'}"
        + (
            " [medium/low report-only]"
            if report_only and total_passed
            else ""
        )
    )
    results.append(total_passed)

    passed = all(results)
    print(f"OVERALL: {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
