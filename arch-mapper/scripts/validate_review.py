#!/usr/bin/env python3
"""Validate a phase-1 reviewer output file against its sample and target.

Usage:
    python scripts/validate_review.py [review.yaml] --target test-app \
        [--workspace runs/<name>] [--architecture <dir>] \
        [--sample <sample.json>]

With --workspace (or when review.yaml is omitted), the review, architecture and
sample are read from <workspace>/review/review.yaml, <workspace>/architecture
and <workspace>/review/sample.json. The workspace defaults to
runs/<target folder name>.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

FINDING_TYPES = {"gap", "wrong_claim", "vague", "bad_dismissal", "bad_mapping"}
SEVERITIES = {"high", "medium", "low"}
VERDICTS = {"true", "false", "unverifiable"}
FINDING_STATUSES = {
    "resolved",
    "still_open",
    "rebuttal_accepted",
    "rebuttal_rejected",
}
MAX_EXPLANATION = 300


class Report:
    def __init__(self) -> None:
        self.errors = 0

    def error(self, item_id: str, message: str) -> None:
        self.errors += 1
        print(f"review.yaml {item_id}: {message}")

    def summary(self) -> None:
        print(f"Summary: {self.errors} error(s)")


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate reviewer review.yaml against a sample and target tree."
    )
    parser.add_argument("review", nargs="?", type=Path)
    parser.add_argument(
        "--workspace",
        type=Path,
        help="workspace directory (default: runs/<target folder name>)",
    )
    parser.add_argument("--architecture", type=Path)
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--sample", type=Path)
    parser.add_argument(
        "--absence-hits",
        type=Path,
        default=None,
        help="absence_hits.json path (default: beside the sample/workspace review dir)",
    )
    args = parser.parse_args(argv)

    workspace = args.workspace or (
        Path("runs") / (args.target.name or args.target.resolve().name)
    )
    if args.review is None:
        args.review = workspace / "review" / "review.yaml"
    if args.architecture is None:
        args.architecture = workspace / "architecture"
    if args.sample is None:
        args.sample = workspace / "review" / "sample.json"
    if args.absence_hits is None:
        for candidate in (
            args.sample.parent / "absence_hits.json",
            workspace / "review" / "absence_hits.json",
        ):
            if candidate.is_file():
                args.absence_hits = candidate
                break
    args.workspace = workspace
    return args


def _sample_ids(document: object, report: Report) -> list[str]:
    if isinstance(document, list):
        raw_items = document
    elif isinstance(document, dict):
        raw_items = None
        for key in ("sampled_ids", "items", "sample"):
            if key in document:
                raw_items = document.get(key)
                break
        if raw_items is None:
            report.error("-", "sample must contain 'items', 'sampled_ids' or 'sample'")
            return []
    else:
        report.error("-", "sample must be an object or a list")
        return []

    if not isinstance(raw_items, list):
        report.error("-", "sample item list must be a list")
        return []

    ids: list[str] = []
    seen: set[str] = set()
    for position, item in enumerate(raw_items, start=1):
        if isinstance(item, str):
            item_id = item
        elif isinstance(item, dict):
            value = item.get("id")
            item_id = value if isinstance(value, str) else None
        else:
            item_id = None
        if not isinstance(item_id, str) or not item_id:
            report.error("-", f"sample item {position} must have a string id")
            continue
        if item_id in seen:
            report.error(item_id, "duplicate sampled id")
            continue
        seen.add(item_id)
        ids.append(item_id)
    return ids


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


def _valid_lines(value: object) -> tuple[int, int] | None:
    if (
        not isinstance(value, list)
        or len(value) != 2
        or not all(
            isinstance(number, int) and not isinstance(number, bool)
            for number in value
        )
    ):
        return None
    start, end = value
    if start < 1 or start > end:
        return None
    return start, end


def _check_evidence(
    finding_id: str, evidence: object, target_dir: Path, report: Report
) -> None:
    if not isinstance(evidence, dict):
        report.error(finding_id, "field 'evidence' must be a mapping")
        return
    file_name = evidence.get("file")
    if not isinstance(file_name, str) or not file_name:
        report.error(finding_id, "field 'evidence.file' must be a non-empty string")
        return
    lines = _valid_lines(evidence.get("lines"))
    if lines is None:
        report.error(
            finding_id,
            "field 'evidence.lines' must be [start, end] with 1 <= start <= end",
        )
        return

    resolved = _resolve_file(target_dir, file_name)
    if resolved is None or not resolved.is_file():
        report.error(
            finding_id,
            f"evidence file not found under target directory: {file_name!r}",
        )
        return
    try:
        line_count = len(resolved.read_text(encoding="utf-8").splitlines())
    except (OSError, UnicodeError) as exc:
        report.error(finding_id, f"cannot read evidence file {file_name!r}: {exc}")
        return
    start, end = lines
    if end > line_count:
        report.error(
            finding_id,
            f"evidence lines [{start}, {end}] outside file line count "
            f"({line_count}): {file_name!r}",
        )


def _verdict_value(value: object) -> str | None:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str) and value in VERDICTS:
        return value
    return None


def _absence_hit_claim_ids(path: Path | None, report: Report) -> set[str]:
    if path is None or not path.is_file():
        return set()
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        report.error("-", f"cannot read absence_hits.json: {exc}")
        return set()
    hits = document
    if isinstance(document, dict):
        hits = document.get("hits")
    if not isinstance(hits, list):
        report.error("-", "absence_hits.json must contain a list of hits")
        return set()
    claim_ids: set[str] = set()
    for hit in hits:
        if not isinstance(hit, dict):
            continue
        for key in ("claim_id", "item_id", "id"):
            value = hit.get(key)
            if isinstance(value, str) and value.strip():
                claim_ids.add(value.strip())
                break
    return claim_ids


def _validate_review(
    document: object,
    sample_ids: list[str],
    target_dir: Path,
    report: Report,
    absence_claim_ids: set[str] | None = None,
) -> None:
    if not isinstance(document, dict):
        report.error("-", "review must be a mapping")
        return

    reviewer_model = document.get("reviewer_model")
    if not isinstance(reviewer_model, str) or not reviewer_model.strip():
        report.error("-", "field 'reviewer_model' must be a non-empty string")

    blind_pass = document.get("blind_pass")
    if not isinstance(blind_pass, list):
        report.error("-", "field 'blind_pass' must be a list")
    else:
        for position, item in enumerate(blind_pass, start=1):
            if not isinstance(item, str) or not item:
                report.error("-", f"blind_pass item {position} must be a string")

    findings = document.get("findings")
    if not isinstance(findings, list):
        report.error("-", "field 'findings' must be a list")
        findings = []

    finding_targets: dict[str, str] = {}
    seen_finding_ids: set[str] = set()
    for position, finding in enumerate(findings, start=1):
        if not isinstance(finding, dict):
            report.error("-", f"finding {position} must be a mapping")
            continue
        finding_id = finding.get("id")
        if not isinstance(finding_id, str) or not re.fullmatch(
            r"RV-\d{2,}", finding_id
        ):
            report.error(
                "-",
                f"finding {position} has invalid id "
                f"{finding_id!r} (expected RV-NN)",
            )
            continue
        if finding_id in seen_finding_ids:
            report.error(finding_id, "duplicate finding id")
            continue
        seen_finding_ids.add(finding_id)

        finding_type = finding.get("type")
        if finding_type not in FINDING_TYPES:
            report.error(
                finding_id,
                "field 'type' must be one of: "
                + ", ".join(sorted(FINDING_TYPES)),
            )

        target = finding.get("target")
        if not isinstance(target, str) or not target:
            report.error(finding_id, "field 'target' must be a non-empty string")
        elif finding_type == "gap" and target != "none":
            report.error(finding_id, "gap findings must use target 'none'")
        elif finding_type != "gap" and target == "none":
            report.error(
                finding_id,
                "only gap findings may use target 'none'",
            )
        elif isinstance(target, str):
            finding_targets.setdefault(target, finding_id)

        severity = finding.get("severity")
        if severity not in SEVERITIES:
            report.error(
                finding_id,
                "field 'severity' must be one of: "
                + ", ".join(sorted(SEVERITIES)),
            )

        explanation = finding.get("explanation")
        if not isinstance(explanation, str):
            report.error(finding_id, "field 'explanation' must be a string")
        elif len(explanation) > MAX_EXPLANATION:
            report.error(
                finding_id,
                f"field 'explanation' exceeds {MAX_EXPLANATION} characters",
            )

        _check_evidence(finding_id, finding.get("evidence"), target_dir, report)

        if "resolved" in finding and not isinstance(finding.get("resolved"), bool):
            report.error(finding_id, "field 'resolved' must be a boolean")

        status = finding.get("status")
        if status is not None and status not in FINDING_STATUSES:
            report.error(
                finding_id,
                "field 'status' must be one of: "
                + ", ".join(sorted(FINDING_STATUSES)),
            )
        note = finding.get("note")
        if note is not None and not isinstance(note, str):
            report.error(finding_id, "field 'note' must be a string")
        if status in {"rebuttal_accepted", "rebuttal_rejected"} and not (
            isinstance(note, str) and note.strip()
        ):
            report.error(
                finding_id,
                f"status '{status}' requires a non-empty 'note' rebuttal",
            )

    verdicts = document.get("verdicts")
    if not isinstance(verdicts, list):
        report.error("-", "field 'verdicts' must be a list")
        verdicts = []

    verdict_ids: set[str] = set()
    verdict_values: dict[str, str] = {}
    for position, verdict in enumerate(verdicts, start=1):
        if not isinstance(verdict, dict):
            report.error("-", f"verdict {position} must be a mapping")
            continue
        verdict_id = verdict.get("id")
        if not isinstance(verdict_id, str) or not verdict_id:
            report.error("-", f"verdict {position} must have a string id")
            continue
        if verdict_id in verdict_ids:
            report.error(verdict_id, "duplicate verdict")
            continue
        verdict_ids.add(verdict_id)

        value = _verdict_value(verdict.get("verdict"))
        if value is None:
            report.error(
                verdict_id,
                "field 'verdict' must be one of: false, true, unverifiable",
            )
        else:
            verdict_values[verdict_id] = value

        if "note" not in verdict or not isinstance(verdict.get("note"), str):
            report.error(verdict_id, "field 'note' must be a string")

    sample_set = set(sample_ids)
    for sample_id in sample_ids:
        if sample_id not in verdict_ids:
            report.error(sample_id, "missing verdict for sampled id")
    for verdict_id in verdict_ids:
        if verdict_id not in sample_set:
            report.error(verdict_id, "verdict for an id that is not in the sample")

    for verdict_id, value in verdict_values.items():
        if value == "false" and verdict_id not in finding_targets:
            report.error(
                verdict_id,
                "false verdict has no matching finding (finding target must match)",
            )

    for claim_id in sorted(absence_claim_ids or set()):
        if claim_id not in verdict_ids:
            report.error(
                claim_id,
                "missing verdict for absence claim with hits",
            )


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    report = Report()

    if not args.architecture.is_dir():
        report.error("-", f"architecture directory not found: {args.architecture}")
        report.summary()
        return 1

    if not args.target.is_dir():
        report.error("-", f"target directory not found: {args.target}")
        report.summary()
        return 1

    if not args.review.is_file():
        report.error("-", f"review file not found: {args.review}")
        report.summary()
        return 1
    try:
        review = yaml.safe_load(args.review.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        report.error("-", f"cannot read review YAML: {exc}")
        report.summary()
        return 1

    if not args.sample.is_file():
        report.error("-", f"sample file not found: {args.sample}")
        report.summary()
        return 1
    try:
        sample = json.loads(args.sample.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        report.error("-", f"cannot read sample JSON: {exc}")
        report.summary()
        return 1

    sample_ids = _sample_ids(sample, report)
    absence_claim_ids = _absence_hit_claim_ids(args.absence_hits, report)
    _validate_review(
        review, sample_ids, args.target, report, absence_claim_ids
    )
    report.summary()
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
