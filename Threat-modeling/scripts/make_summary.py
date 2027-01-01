#!/usr/bin/env python3
"""Write summary.md for a Phase 2 run directory.

Reads progress.yaml and the merged run documents (threats, scenarios,
coverage, map_problems, reviewer findings/responses, full_check) and
produces a short, plain summary.md:

  DECISION: PASS | NEEDS HUMAN | RETEST
  - top 10 threats (by overall, then confidence)
  - map problems
  - low-confidence items
  - models and families used

Usage:
    python scripts/make_summary.py RUN_DIR
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

OVERALL_ORDER = {"High": 0, "Medium": 1, "Low": 2}
CONF_ORDER = {"High": 0, "Medium": 1, "Low": 2}


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _threat_sort_key(threat: dict[str, Any]) -> tuple[int, int, str]:
    overall = threat.get("overall") or ""
    confidence = threat.get("confidence", {}) if isinstance(threat, dict) else {}
    conf_level = confidence.get("level", "") if isinstance(confidence, dict) else ""
    return (
        OVERALL_ORDER.get(overall, 99),
        CONF_ORDER.get(conf_level, 99),
        str(threat.get("id", "")),
    )


def _confidence_level(threat: dict[str, Any]) -> str:
    confidence = threat.get("confidence")
    if isinstance(confidence, dict):
        return str(confidence.get("level", "unknown"))
    return "unknown"


def _overall_level(threat: dict[str, Any]) -> str:
    return str(threat.get("overall") or "unset")


def _decision(progress: dict[str, Any], run_dir: Path) -> str:
    """Return PASS, NEEDS HUMAN, or RETEST."""
    status = str(progress.get("status", ""))

    # NEEDS HUMAN: unresolved reviewer findings or failed chunks.
    if status == "needs_human":
        return "NEEDS HUMAN"

    # Check chunk statuses for failures / needs_human.
    chunks = progress.get("chunks", {}) or {}
    for chunk_id, chunk_progress in chunks.items():
        if not isinstance(chunk_progress, dict):
            continue
        if str(chunk_progress.get("status", "")) in {"needs_human", "failed"}:
            return "NEEDS HUMAN"

    # Check for unresolved reviewer findings (findings without responses).
    findings_path = run_dir / "reviewer_findings.yaml"
    responses_path = run_dir / "reviewer_responses.yaml"
    if findings_path.is_file():
        findings = load_yaml(findings_path) or []
        responded: set[str] = set()
        if responses_path.is_file():
            responses = load_yaml(responses_path) or []
            for response in responses:
                if isinstance(response, dict):
                    fid = response.get("finding_id")
                    if isinstance(fid, str):
                        responded.add(fid)
        for finding in findings:
            if isinstance(finding, dict):
                fid = finding.get("id")
                if isinstance(fid, str) and fid not in responded:
                    return "NEEDS HUMAN"

    # Also check per-chunk reviewer findings for unresolved items.
    blind_dir = run_dir / "blind"
    if blind_dir.is_dir():
        for chunk_dir in sorted(blind_dir.iterdir()):
            cf = chunk_dir / "reviewer_findings.yaml"
            if cf.is_file():
                findings = load_yaml(cf) or []
                for finding in findings:
                    if isinstance(finding, dict):
                        fid = finding.get("id")
                        if isinstance(fid, str) and fid not in responded:
                            return "NEEDS HUMAN"

    # RETEST: incomplete run or final check failed.
    if status in {"running", "stale", "rate_limited"}:
        return "RETEST"
    if status == "failed":
        return "RETEST"

    # complete: verify the full check passed.
    if status == "complete":
        full_check_path = run_dir / "full_check.yaml"
        if full_check_path.is_file():
            check = load_yaml(full_check_path)
            if isinstance(check, dict) and check.get("pass") is not True:
                return "RETEST"
        # Check every chunk has a passing check.
        for chunk_id in chunks:
            check_path = run_dir / "chunks" / chunk_id / "check.yaml"
            if check_path.is_file():
                check = load_yaml(check_path)
                if isinstance(check, dict) and check.get("pass") is not True:
                    return "RETEST"
        return "PASS"

    # Unknown status: treat as incomplete.
    return "RETEST"


def _top_threats(run_dir: Path) -> list[dict[str, Any]]:
    threats_path = run_dir / "threats.yaml"
    if not threats_path.is_file():
        return []
    threats = load_yaml(threats_path) or []
    if not isinstance(threats, list):
        return []
    sorted_threats = sorted(
        [t for t in threats if isinstance(t, dict)],
        key=_threat_sort_key,
    )
    return sorted_threats[:10]


def _map_problems(run_dir: Path) -> list[dict[str, Any]]:
    path = run_dir / "map_problems.yaml"
    if not path.is_file():
        return []
    problems = load_yaml(path) or []
    if not isinstance(problems, list):
        return []
    return [p for p in problems if isinstance(p, dict)]


def _low_confidence(run_dir: Path) -> list[dict[str, Any]]:
    threats_path = run_dir / "threats.yaml"
    if not threats_path.is_file():
        return []
    threats = load_yaml(threats_path) or []
    if not isinstance(threats, list):
        return []
    return [
        t
        for t in threats
        if isinstance(t, dict) and _confidence_level(t) == "Low"
    ]


def _models_and_families(progress: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    steps = progress.get("steps", []) or []
    seen: set[tuple[str, str, str]] = set()
    for step in steps:
        if not isinstance(step, dict):
            continue
        model = step.get("model")
        family = step.get("family")
        role = step.get("role")
        stage = step.get("stage")
        key = (str(model or "-"), str(family or "-"), f"{role}:{stage}")
        if key in seen:
            continue
        seen.add(key)
        lines.append(
            f"  - {model or '-'} (family: {family or '-'}) — {role}/{stage}"
        )
    if not lines:
        lines.append("  (none recorded)")
    return lines


def write_summary(run_dir: Path) -> str:
    progress_path = run_dir / "progress.yaml"
    if not progress_path.is_file():
        raise FileNotFoundError(f"progress.yaml not found in {run_dir}")
    progress = load_yaml(progress_path)
    if not isinstance(progress, dict):
        raise ValueError(f"progress.yaml is not a mapping: {progress_path}")

    decision = _decision(progress, run_dir)
    top_threats = _top_threats(run_dir)
    map_problems = _map_problems(run_dir)
    low_confidence = _low_confidence(run_dir)
    models = _models_and_families(progress)

    lines: list[str] = []
    lines.append(f"# Phase 2 summary — {run_dir.name}")
    lines.append("")
    lines.append(f"Started: {progress.get('started_at', 'unknown')}")
    lines.append(f"Updated: {progress.get('updated_at', 'unknown')}")
    lines.append(f"Adapter: {progress.get('adapter', 'unknown')}")
    lines.append("")
    lines.append(f"DECISION: {decision}")
    lines.append("")

    lines.append("## Top threats (by overall, then confidence)")
    if top_threats:
        for threat in top_threats:
            lines.append(
                f"- {threat.get('id', '?')}: {threat.get('title', '(no title)')} "
                f"[{threat.get('attacker', '?')}] "
                f"overall={_overall_level(threat)} "
                f"confidence={_confidence_level(threat)}"
            )
    else:
        lines.append("(none)")
    lines.append("")

    lines.append("## Map problems")
    if map_problems:
        for problem in map_problems:
            lines.append(
                f"- {problem.get('id', '?')}: {problem.get('problem', '(no description)')}"
            )
    else:
        lines.append("(none)")
    lines.append("")

    lines.append("## Low-confidence items")
    if low_confidence:
        for threat in low_confidence:
            confidence = threat.get("confidence", {})
            unknown = (
                confidence.get("unknown", "not recorded")
                if isinstance(confidence, dict)
                else "not recorded"
            )
            lines.append(
                f"- {threat.get('id', '?')}: {threat.get('title', '(no title)')} "
                f"(unknown: {unknown})"
            )
    else:
        lines.append("(none)")
    lines.append("")

    lines.append("## Models and families used")
    lines.extend(models)
    lines.append("")

    summary_path = run_dir / "summary.md"
    summary_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return decision


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) != 1:
        print("usage: python scripts/make_summary.py RUN_DIR", file=sys.stderr)
        return 2
    run_dir = Path(argv[0])
    if not run_dir.is_dir():
        print(f"ERROR: run directory not found: {run_dir}", file=sys.stderr)
        return 2
    try:
        decision = write_summary(run_dir)
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(decision)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
