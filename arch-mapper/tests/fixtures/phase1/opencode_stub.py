#!/usr/bin/env python3
"""Minimal OpenCode stub used only by the phase-1 orchestration tests."""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path

import yaml


def _value(name: str) -> str | None:
    arguments = sys.argv[1:]
    for index, argument in enumerate(arguments):
        if argument == name and index + 1 < len(arguments):
            return arguments[index + 1]
        if argument.startswith(name + "="):
            return argument.split("=", 1)[1]
    return None


def _prompt_value(prompt: str, name: str) -> str | None:
    match = re.search(
        rf"(?:^|\s){re.escape(name)}(?:\s+|=)(\S+)", prompt
    )
    return match.group(1) if match else None


def _workspace(prompt: str) -> Path:
    value = _prompt_value(prompt, "--workspace")
    return Path(value) if value else Path(".")


def _increment(path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = int(path.read_text(encoding="utf-8")) if path.is_file() else 0
    count += 1
    path.write_text(str(count), encoding="utf-8")
    return count


def _load_yaml(path: Path) -> object:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError):
        return None


def _write_yaml(path: Path, document: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.safe_dump(document, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )


def _sample_ids(workspace: Path) -> list[str]:
    document = json.loads(
        (workspace / "review/sample.json").read_text(encoding="utf-8")
    )
    items = document.get("items", []) if isinstance(document, dict) else []
    ids: list[str] = []
    for item in items:
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            ids.append(item["id"])
    return ids


def _write_review(
    workspace: Path,
    model: str,
    include_finding: bool,
    drop_verdict: bool,
) -> None:
    ids = _sample_ids(workspace)
    findings = []
    if include_finding:
        target = ids[0] if ids else "CMP-01"
        findings.append(
            {
                "id": "RV-01",
                "type": "wrong_claim",
                "target": target,
                "severity": os.environ.get("STUB_FINDING_SEVERITY", "high"),
                "evidence": {"file": "app.py", "lines": [1, 2]},
                "explanation": "Stub finding that the fix loop must resolve.",
            }
        )
    verdicts = [
        {"id": item_id, "verdict": True, "note": "stub verdict"}
        for item_id in ids
    ]
    if drop_verdict and verdicts:
        verdicts = verdicts[:-1]
    review = {
        "reviewer_model": model or "stub-reviewer",
        "blind_pass": ["stub blind pass"],
        "findings": findings,
        "verdicts": verdicts,
    }
    _write_yaml(workspace / "review/review.yaml", review)


def _fix_findings(workspace: Path) -> Path:
    return workspace / "fix/findings.yaml"


def _mapper_fix(workspace: Path) -> int:
    mode = os.environ.get("STUB_FIX_MODE", "fix")
    if mode == "rebuttal":
        document = _load_yaml(_fix_findings(workspace))
        if not isinstance(document, dict):
            print("stub: fix/findings.yaml missing", file=sys.stderr)
            return 1
        findings = document.get("findings")
        if not isinstance(findings, list):
            return 1
        for finding in findings:
            if isinstance(finding, dict):
                finding["note"] = (
                    "Stub rebuttal: app.py:1-2 supports the current map."
                )
        _write_yaml(_fix_findings(workspace), document)
        return 0

    components_path = workspace / "architecture/components.yaml"
    document = _load_yaml(components_path)
    if not isinstance(document, list) or not document:
        print("stub: cannot fix components.yaml", file=sys.stderr)
        return 1
    first = document[0]
    if isinstance(first, dict):
        description = str(first.get("description", ""))
        if "(stub fix)" not in description:
            first["description"] = description + " (stub fix)"

    fix_document = _load_yaml(_fix_findings(workspace))
    if isinstance(fix_document, dict):
        findings = fix_document.get("findings")
        if isinstance(findings, list):
            next_number = 1
            for component in document:
                if not isinstance(component, dict):
                    continue
                component_id = component.get("id")
                if isinstance(component_id, str):
                    match = re.fullmatch(r"CMP-(\d+)", component_id)
                    if match:
                        next_number = max(next_number, int(match.group(1)) + 1)
            for finding in findings:
                if not isinstance(finding, dict) or finding.get("type") != "gap":
                    continue
                evidence = finding.get("evidence")
                if not isinstance(evidence, dict):
                    continue
                file_name = evidence.get("file")
                lines = evidence.get("lines")
                if (
                    not isinstance(file_name, str)
                    or not isinstance(lines, list)
                    or len(lines) != 2
                ):
                    continue
                covered = False
                for component in document:
                    if not isinstance(component, dict):
                        continue
                    if component.get("file") != file_name:
                        continue
                    existing = component.get("lines")
                    if (
                        isinstance(existing, list)
                        and len(existing) == 2
                        and max(existing[0], lines[0]) <= min(existing[1], lines[1])
                    ):
                        covered = True
                        break
                if covered:
                    continue
                document.append(
                    {
                        "id": f"CMP-{next_number:02d}",
                        "name": "Helper value note component",
                        "description": "Stub helper value note gap component.",
                        "type": "internal",
                        "file": file_name,
                        "lines": lines,
                        "basis": "observed",
                    }
                )
                next_number += 1
    _write_yaml(components_path, document)
    return 0


def _reviewer_recheck(workspace: Path, model: str) -> int:
    review = _load_yaml(workspace / "review/review.yaml")
    if not isinstance(review, dict):
        print("stub: review.yaml missing", file=sys.stderr)
        return 1
    fix_document = _load_yaml(_fix_findings(workspace))
    notes: dict[str, str] = {}
    if isinstance(fix_document, dict):
        for finding in fix_document.get("findings", []):
            if not isinstance(finding, dict):
                continue
            note = finding.get("note")
            if isinstance(note, str) and note.strip():
                notes[finding["id"]] = note.strip()
    accept = os.environ.get("STUB_REBUTTAL_ACCEPTED", "1") != "0"
    for finding in review.get("findings", []):
        if not isinstance(finding, dict):
            continue
        note = notes.get(finding.get("id"))
        if note:
            finding["status"] = (
                "rebuttal_accepted" if accept else "rebuttal_rejected"
            )
            finding["note"] = note
        else:
            finding["status"] = "resolved"
    review["reviewer_model"] = model or "stub-reviewer"
    _write_yaml(workspace / "review/review.yaml", review)
    return 0


def main() -> int:
    arguments = sys.argv[1:]
    if not arguments or arguments[0] != "run":
        return 2

    agent = _value("--agent") or ""
    model = _value("--model") or ""
    prompt = arguments[-1] if arguments else ""
    workspace = _workspace(prompt)

    invocation_path = os.environ.get("STUB_INVOCATIONS")
    if invocation_path:
        path = Path(invocation_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(
                    {"agent": agent, "model": model, "prompt": prompt}
                )
                + "\n"
            )

    state_dir = Path(os.environ.get("STUB_STATE_DIR", ".stub"))
    source = os.environ.get("STUB_ARCH_SOURCE")
    broken_source = os.environ.get("STUB_BROKEN_ARCH_SOURCE")

    if agent == "mapper":
        mapper_calls = _increment(state_dir / "mapper_calls")
        if (
            os.environ.get("STUB_RATE_LIMIT_MAPPER") == "1"
            and mapper_calls == 1
        ):
            print("HTTP 429 Too Many Requests", file=sys.stderr)
            return 1

        if "/fix-review" in prompt:
            return _mapper_fix(workspace)

        if "/map" in prompt:
            selected = source
            if (
                os.environ.get("STUB_BROKEN_MAPPER_ONCE") == "1"
                and mapper_calls == 1
            ):
                selected = broken_source
            if not selected:
                print("stub: STUB_ARCH_SOURCE is not set", file=sys.stderr)
                return 1
            destination = workspace / "architecture"
            if destination.exists():
                shutil.rmtree(destination)
            shutil.copytree(Path(selected), destination)
            return 0

    if agent == "reviewer":
        reviewer_calls = _increment(state_dir / "reviewer_calls")
        if (
            os.environ.get("STUB_RATE_LIMIT_REVIEWER") == "1"
            and reviewer_calls == 1
        ):
            print("rate limit exceeded", file=sys.stderr)
            return 1

        if "/review-blind" in prompt:
            blind_path = workspace / "review/blind.yaml"
            blind = {
                "entry_points": [
                    {
                        "description": "stub CLI entry",
                        "file": "app.py",
                        "lines": [12, 13],
                    }
                ],
                "dangerous_operations": [],
                "trust_boundaries": [],
                "secrets_handling": [],
            }
            if os.environ.get("STUB_BLIND_GAP") == "1":
                blind["entry_points"].append(
                    {
                        "description": "stub uncovered entry point",
                        "file": "extra.py",
                        "lines": [1, 1],
                    }
                )
                blind["secrets_handling"].append(
                    {
                        "description": "stub uncovered secret",
                        "file": "extra.py",
                        "lines": [2, 2],
                    }
                )
                blind["other_observations"] = [
                    {
                        "description": "stub uncovered note",
                        "file": "extra.py",
                        "lines": [3, 3],
                    }
                ]
            _write_yaml(blind_path, blind)
            return 0

        if "/review-check" in prompt:
            check_calls = _increment(state_dir / "review_check_calls")
            recheck = "Re-check only these finding targets:" in prompt
            if check_calls > 1:
                existing = _load_yaml(workspace / "review/review.yaml")
                has_status = isinstance(existing, dict) and any(
                    isinstance(finding, dict) and finding.get("status")
                    for finding in existing.get("findings", [])
                )
                if recheck or has_status:
                    return _reviewer_recheck(workspace, model)
                # A validation repair rewrites the whole review.
                _write_review(workspace, model, False, False)
                return 0
            include_finding = os.environ.get("STUB_OPEN_FINDING_ONCE") == "1"
            drop_verdict = os.environ.get("STUB_INVALID_REVIEW_ONCE") == "1"
            _write_review(workspace, model, include_finding, drop_verdict)
            return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
