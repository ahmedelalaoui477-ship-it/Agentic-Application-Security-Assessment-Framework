#!/usr/bin/env python3
"""Score a reviewer run against the flaws planted in a flawed workspace.

Usage:
    python scripts/score_reviewer.py <flawed_workspace>

Reads <flawed_workspace>/flaws.yaml and <flawed_workspace>/review/review.yaml.
A flaw counts as caught by the reviewer when a finding targets its item id
(or cites its file and overlapping lines) or when the reviewer gives that
item a false verdict. When the review-test flow ran the script checks first,
their artifacts (<workspace>/review/validation.txt from
validate_architecture.py and <workspace>/review/absence_hits.json from
check_absence.py) also count: a flaw named by a script error line or an
absence hit is "caught by script". The table reports a combined column per
flaw: caught by script, caught by reviewer, or missed by both, followed by
the caught counts and the number of extra findings that do not point at any
planted flaw.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml


class ScoreError(RuntimeError):
    pass


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Score a review.yaml against a workspace's flaws.yaml."
    )
    parser.add_argument("flawed_workspace", type=Path)
    return parser.parse_args(argv)


def _load_yaml(path: Path) -> object:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise ScoreError(f"cannot read {path}: {exc}") from exc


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


def _load_flaws(workspace: Path) -> list[dict]:
    candidates = [workspace / "flaws.yaml", workspace / "architecture" / "flaws.yaml"]
    path = next((candidate for candidate in candidates if candidate.is_file()), None)
    if path is None:
        raise ScoreError(f"flaws.yaml not found in {workspace}")
    document = _load_yaml(path)
    if isinstance(document, dict):
        document = document.get("flaws")
    if not isinstance(document, list):
        raise ScoreError("flaws.yaml must contain a list of flaws")
    flaws: list[dict] = []
    for position, item in enumerate(document, start=1):
        if not isinstance(item, dict):
            raise ScoreError(f"flaw {position} must be a mapping")
        flaws.append(item)
    return flaws


def _load_review(workspace: Path) -> tuple[list[dict], list[dict]]:
    path = workspace / "review" / "review.yaml"
    if not path.is_file():
        raise ScoreError(f"review file not found: {path}")
    document = _load_yaml(path)
    if not isinstance(document, dict):
        raise ScoreError("review.yaml must be a mapping")
    findings = document.get("findings", [])
    verdicts = document.get("verdicts", [])
    if not isinstance(findings, list):
        raise ScoreError("review.yaml field 'findings' must be a list")
    if not isinstance(verdicts, list):
        raise ScoreError("review.yaml field 'verdicts' must be a list")
    return (
        [finding for finding in findings if isinstance(finding, dict)],
        [verdict for verdict in verdicts if isinstance(verdict, dict)],
    )


def _flaw_id(flaw: dict, position: int) -> str:
    value = flaw.get("id")
    return str(value) if isinstance(value, (str, int)) and str(value) else f"FL-{position:02d}"


def _flaw_item_id(flaw: dict) -> str:
    for key in ("item_id", "item", "target_id", "target"):
        value = flaw.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _flaw_what(flaw: dict) -> str:
    for key in ("what", "what_changed", "description", "change"):
        value = flaw.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _flaw_files(flaw: dict) -> set[str]:
    files: set[str] = set()
    for key in ("file", "source_file", "target_file", "architecture_file"):
        value = flaw.get(key)
        if isinstance(value, str) and value.strip():
            files.add(value.strip())
    return files


def _flaw_locations(flaw: dict) -> list[tuple[str, int, int]]:
    files = _flaw_files(flaw)
    ranges: list[tuple[int, int]] = []
    for key in ("source_lines", "lines", "changed_lines"):
        lines = _valid_lines(flaw.get(key))
        if lines is not None and lines not in ranges:
            ranges.append(lines)
    evidence = flaw.get("evidence")
    if isinstance(evidence, dict):
        file_name = evidence.get("file")
        lines = _valid_lines(evidence.get("lines"))
        if isinstance(file_name, str) and file_name and lines is not None:
            files.add(file_name)
            if lines not in ranges:
                ranges.append(lines)
    return [(file_name, start, end) for file_name in sorted(files) for start, end in ranges]


def _finding_matches_flaw(finding: dict, flaw: dict) -> bool:
    item_id = _flaw_item_id(flaw)
    target = finding.get("target")
    if item_id and isinstance(target, str) and target.strip() == item_id:
        return True

    # Gap findings point at missing/extra items by their evidence location or
    # by naming the item in the explanation because validate_review requires
    # gap findings to use target: none.
    is_gap = finding.get("type") == "gap" or (
        isinstance(target, str) and target.strip() == "none"
    )
    if not is_gap:
        return False

    explanation = finding.get("explanation")
    if item_id and isinstance(explanation, str) and explanation:
        pattern = rf"(?<![A-Za-z0-9-]){re.escape(item_id)}(?![A-Za-z0-9-])"
        if re.search(pattern, explanation):
            return True

    locations = _flaw_locations(flaw)
    if not locations:
        return False
    evidence = finding.get("evidence")
    if not isinstance(evidence, dict):
        return False
    file_name = evidence.get("file")
    lines = _valid_lines(evidence.get("lines"))
    if not isinstance(file_name, str) or not file_name or lines is None:
        return False
    for flaw_file, start, end in locations:
        if flaw_file == file_name and max(start, lines[0]) <= min(end, lines[1]):
            return True
    return False


def _verdict_matches_flaw(verdict: dict, flaw: dict) -> bool:
    item_id = _flaw_item_id(flaw)
    verdict_id = verdict.get("id")
    if not item_id or not isinstance(verdict_id, str):
        return False
    if verdict_id.strip() != item_id:
        return False
    value = verdict.get("verdict")
    return value is False or (isinstance(value, str) and value.strip().lower() == "false")


WARNING_PHRASES = (
    "share file and lines",
    "point to this item (more than 40%)",
    "component has no entry point and no data flow",
    "but no security control protects it",
)


def _load_absence_claim_ids(workspace: Path) -> set[str]:
    path = workspace / "review" / "absence_hits.json"
    if not path.is_file():
        return set()
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ScoreError(f"cannot read {path}: {exc}") from exc
    hits = document.get("hits") if isinstance(document, dict) else document
    if not isinstance(hits, list):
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


def _load_validation_error_lines(workspace: Path) -> list[str]:
    candidates = (
        workspace / "review" / "validation.txt",
        workspace / "review" / "validate_architecture.txt",
        workspace / "validation.txt",
    )
    path = next((c for c in candidates if c.is_file()), None)
    if path is None:
        return []
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ScoreError(f"cannot read {path}: {exc}") from exc
    return [
        line
        for line in text.splitlines()
        if line.strip()
        and not any(phrase in line for phrase in WARNING_PHRASES)
        and not line.startswith(("Summary:", "Coverage:", "Mapped by category:", "  "))
    ]


def _script_matches_flaw(
    flaw: dict, claim_ids: set[str], error_lines: list[str]
) -> bool:
    item_ids = {
        value.strip()
        for value in (
            _flaw_item_id(flaw),
            str(flaw.get("original_item_id") or ""),
        )
        if value and value.strip()
    }
    if not item_ids:
        return False
    if item_ids & claim_ids:
        return True
    for item_id in item_ids:
        pattern = rf"(?<![A-Za-z0-9-]){re.escape(item_id)}(?![A-Za-z0-9-])"
        if any(re.search(pattern, line) for line in error_lines):
            return True
    return False


def _table_row(columns: list[str], widths: list[int]) -> str:
    return "  ".join(
        value.ljust(width) for value, width in zip(columns, widths)
    ).rstrip()


def score(workspace: Path) -> tuple[list[dict], int, int]:
    flaws = _load_flaws(workspace)
    findings, verdicts = _load_review(workspace)
    absence_claim_ids = _load_absence_claim_ids(workspace)
    validation_error_lines = _load_validation_error_lines(workspace)

    results: list[dict] = []
    finding_matches: list[list[str]] = [[] for _ in findings]
    for position, flaw in enumerate(flaws, start=1):
        flaw_id = _flaw_id(flaw, position)
        bases: list[str] = []
        for finding in findings:
            if _finding_matches_flaw(finding, flaw):
                if "finding" not in bases:
                    bases.append("finding")
        for verdict in verdicts:
            if _verdict_matches_flaw(verdict, flaw):
                if "false verdict" not in bases:
                    bases.append("false verdict")
        for index, finding in enumerate(findings):
            if _finding_matches_flaw(finding, flaw) and flaw_id not in finding_matches[index]:
                finding_matches[index].append(flaw_id)
        reviewer_caught = bool(bases)
        script_caught = _script_matches_flaw(
            flaw, absence_claim_ids, validation_error_lines
        )
        combined = (
            "caught by script"
            if script_caught
            else "caught by reviewer"
            if reviewer_caught
            else "missed by both"
        )
        results.append(
            {
                "id": flaw_id,
                "item_id": _flaw_item_id(flaw),
                "file": str(flaw.get("file") or flaw.get("architecture_file") or ""),
                "what": _flaw_what(flaw),
                "caught": reviewer_caught,
                "reviewer_caught": reviewer_caught,
                "script_caught": script_caught,
                "combined": combined,
                "bases": bases,
            }
        )

    caught = sum(1 for result in results if result["caught"])
    extra = sum(1 for matches in finding_matches if not matches)
    return results, caught, extra


def _print_results(results: list[dict], caught: int, extra: int) -> None:
    headers = ["Flaw", "Item", "File", "Result", "Combined", "What changed"]
    rows: list[list[str]] = []
    for result in results:
        status = "caught" if result["caught"] else "missed"
        if result["caught"]:
            status += f" ({', '.join(result['bases'])})"
        combined = result.get("combined") or (
            "caught by script"
            if result.get("script_caught")
            else "caught by reviewer"
            if result.get("caught")
            else "missed by both"
        )
        what = " ".join(result["what"].split())
        if len(what) > 90:
            what = what[:89].rstrip() + "…"
        file_name = result["file"]
        if len(file_name) > 28:
            file_name = "…" + file_name[-27:]
        rows.append(
            [
                result["id"],
                result["item_id"] or "-",
                file_name or "-",
                status,
                combined,
                what,
            ]
        )
    widths = []
    for index, header in enumerate(headers):
        width = len(header)
        for row in rows:
            width = max(width, len(row[index]))
        widths.append(width)
    print(_table_row(headers, widths))
    print(_table_row(["-" * width for width in widths], widths))
    for row in rows:
        print(_table_row(row, widths))
    print()
    print(f"Caught: {caught}/{len(results)}")
    script_caught = sum(1 for result in results if result.get("script_caught"))
    missed_both = sum(
        1
        for result in results
        if not result.get("script_caught") and not result.get("caught")
    )
    print(f"Caught by script: {script_caught}/{len(results)}")
    print(f"Missed by both: {missed_both}")
    print(f"Extra findings: {extra}")


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        results, caught, extra = score(args.flawed_workspace)
    except ScoreError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    _print_results(results, caught, extra)
    return 0


if __name__ == "__main__":
    sys.exit(main())
