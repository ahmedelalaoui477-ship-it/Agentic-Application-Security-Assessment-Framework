#!/usr/bin/env python3
"""Run the phase-1 mapping and independent review pipeline.

Usage:
    python scripts/run_phase1.py <target> --mapper-model <provider/model> \
        --reviewer-model <provider/model> [--workspace runs/<name>] [--fresh]
    python scripts/run_phase1.py --target <target> --mapper-model \
        <provider/model> --reviewer-model <provider/model> [--workspace ...]

The pipeline is resumable through <workspace>/.state/phase1.json. Every
OpenCode call is logged under <workspace>/logs/ with a timestamp. Mapper stages
use --mapper-model and reviewer stages use --reviewer-model. The workspace
defaults to runs/<target folder name>. A rate-limited OpenCode call saves the
checkpoint and exits with code 3 so the run can resume with a different model.
A complete workspace is archived with --fresh before a new run starts.

After the first review, every unresolved finding (any severity) starts a fix
round: the mapper fixes <workspace>/architecture/ or records a rebuttal in
<workspace>/fix/findings.yaml, then the reviewer re-checks the finding targets
and every architecture item the mapper changed. At most two rounds run; any
finding still open afterwards stays open. A deterministic summary is written
to <workspace>/summary.md by scripts/make_summary.py at the end of the run.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent
FAMILIES_CONFIG = ROOT / "config" / "families.yaml"
SURFACE_SCAN = SCRIPTS_DIR / "surface_scan.py"
VALIDATE_ARCHITECTURE = SCRIPTS_DIR / "validate_architecture.py"
REVIEW_SAMPLE = SCRIPTS_DIR / "review_sample.py"
VALIDATE_REVIEW = SCRIPTS_DIR / "validate_review.py"
GATE = SCRIPTS_DIR / "gate_phase1.py"
MAKE_SUMMARY = SCRIPTS_DIR / "make_summary.py"

MAX_MAPPER_RETRIES = 2
MAX_FIX_ROUNDS = 2
FIX_FINDINGS = Path("fix") / "findings.yaml"
RESOLVED_STATUSES = {"resolved", "rebuttal_accepted"}
FINDING_STATUSES = {
    "resolved",
    "still_open",
    "rebuttal_accepted",
    "rebuttal_rejected",
}
SNAPSHOT_FILES = (
    "components.yaml",
    "trust_boundaries.yaml",
    "entry_points.yaml",
    "data_flows.yaml",
    "security_controls.yaml",
    "sinks.yaml",
    "accounting.yaml",
)
RATE_LIMIT_MARKERS = (
    "429",
    "too many requests",
    "rate limit",
    "rate_limit",
    "ratelimit",
)
BLIND_LIST_FIELDS = (
    "entry_points",
    "dangerous_operations",
    "trust_boundaries",
    "secrets_handling",
)
MEDIUM_BLIND_FIELDS = set(BLIND_LIST_FIELDS)
MEDIUM_BLIND_KEYWORDS = (
    "entry point",
    "entrypoint",
    "sink",
    "trust boundary",
    "secret",
    "credential",
    "password",
    "api key",
    "token",
)


class PhaseError(RuntimeError):
    pass


class RateLimitError(PhaseError):
    def __init__(self, stage: str, role: str, model: str) -> None:
        super().__init__(f"rate limit in stage {stage}")
        self.stage = stage
        self.role = role
        self.model = model


def _model_provider_and_name(model: str) -> tuple[str, str]:
    model = model.strip()
    if "/" in model:
        provider, name = model.split("/", 1)
    else:
        provider, name = "", model
    return provider.strip().lower(), name.strip().lower()


def _load_family_map(path: Path = FAMILIES_CONFIG) -> dict[str, str]:
    try:
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError):
        return {}
    if not isinstance(document, dict):
        return {}
    source = document.get("families")
    if not isinstance(source, dict):
        source = document
    families: dict[str, str] = {}
    for key, value in source.items():
        if not isinstance(key, str) or not key.strip():
            continue
        alias = key.strip().lower()
        if isinstance(value, str) and value.strip():
            families[alias] = value.strip().lower()
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, str) and item.strip():
                    families[item.strip().lower()] = alias
    return families


def _model_family(
    model: str, families: dict[str, str] | None = None
) -> str:
    if families is None:
        families = _load_family_map()
    _, name = _model_provider_and_name(model)
    matches = [
        (len(alias), alias, family)
        for alias, family in families.items()
        if alias and alias in name
    ]
    if not matches:
        return ""
    matches.sort(key=lambda item: (-item[0], item[1]))
    return matches[0][2]


def _model_conflict(
    mapper: str, reviewer: str, families: dict[str, str] | None = None
) -> str | None:
    if families is None:
        families = _load_family_map()
    mapper_family = _model_family(mapper, families)
    reviewer_family = _model_family(reviewer, families)
    if not mapper_family or not reviewer_family:
        return "have unknown model family"
    if mapper_family == reviewer_family:
        return f"share model family '{mapper_family}'"
    return None


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")


def _checkpoint_complete(state_path: Path) -> bool:
    if not state_path.is_file():
        return False
    try:
        document = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return False
    if not isinstance(document, dict):
        return False
    steps = document.get("steps")
    if not isinstance(steps, dict):
        return False
    gate = steps.get("gate")
    return isinstance(gate, dict) and gate.get("status") == "done"


def _finding_status(finding: dict) -> str:
    """Return the effective status of a review finding."""
    if finding.get("resolved") is True:
        return "resolved"
    status = finding.get("status")
    if isinstance(status, str) and status in FINDING_STATUSES:
        return status
    return "still_open"


def _finding_open(finding: dict) -> bool:
    return _finding_status(finding) not in RESOLVED_STATUSES


def _load_yaml(path: Path) -> object:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _snapshot_architecture(architecture: Path) -> dict[str, str]:
    """Map every architecture item to a canonical representation.

    Item keys are ``<file>:<id>``; accounting items use their surface id.
    Missing or unreadable files are skipped so a broken map can still be
    diffed after the mapper repairs it.
    """
    snapshot: dict[str, str] = {}
    for filename in SNAPSHOT_FILES:
        path = architecture / filename
        if not path.is_file():
            continue
        try:
            document = _load_yaml(path)
        except (OSError, UnicodeError, yaml.YAMLError):
            continue
        if not isinstance(document, list):
            continue
        for item in document:
            if not isinstance(item, dict):
                continue
            item_id = (
                item.get("surface_id")
                if filename == "accounting.yaml"
                else item.get("id")
            )
            if isinstance(item_id, str) and item_id:
                snapshot[f"{filename}:{item_id}"] = json.dumps(
                    item, sort_keys=True, default=str
                )
    return snapshot


def _changed_item_ids(
    before: dict[str, str], after: dict[str, str]
) -> list[str]:
    """Return item ids added, removed or modified between two snapshots."""
    changed: set[str] = set()
    for key in set(before) | set(after):
        if before.get(key) != after.get(key):
            changed.add(key.split(":", 1)[1])
    return sorted(changed)


def _archive_workspace(workspace: Path) -> Path:
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    archive = workspace.with_name(f"{workspace.name}.{stamp}")
    counter = 1
    while archive.exists():
        archive = workspace.with_name(f"{workspace.name}.{stamp}-{counter}")
        counter += 1
    shutil.move(str(workspace), str(archive))
    return archive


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


def _item_locations(item: dict) -> list[tuple[str, int, int]]:
    locations: list[tuple[str, int, int]] = []

    def add(value: object) -> None:
        if not isinstance(value, dict):
            return
        file_name = value.get("file")
        lines = _valid_lines(value.get("lines"))
        if isinstance(file_name, str) and file_name and lines is not None:
            location = (file_name, lines[0], lines[1])
            if location not in locations:
                locations.append(location)

    add(item)
    also = item.get("also")
    if isinstance(also, list):
        for candidate in also:
            add(candidate)
    elif isinstance(also, dict):
        add(also)
    return locations


def _architecture_ranges(architecture: Path) -> list[tuple[str, int, int]]:
    ranges: list[tuple[str, int, int]] = []
    for filename in SNAPSHOT_FILES:
        if filename == "accounting.yaml":
            continue
        path = architecture / filename
        if not path.is_file():
            continue
        try:
            document = _load_yaml(path)
        except (OSError, UnicodeError, yaml.YAMLError):
            continue
        if not isinstance(document, list):
            continue
        for item in document:
            if not isinstance(item, dict):
                continue
            for location in _item_locations(item):
                if location not in ranges:
                    ranges.append(location)
    return ranges


def _blind_entries(
    blind_path: Path,
) -> list[tuple[str, int, dict]]:
    if not blind_path.is_file():
        return []
    try:
        document = _load_yaml(blind_path)
    except (OSError, UnicodeError, yaml.YAMLError):
        return []
    entries: list[tuple[str, int, dict]] = []
    if isinstance(document, dict):
        fields = list(BLIND_LIST_FIELDS) + sorted(
            key for key in document if key not in BLIND_LIST_FIELDS
        )
        for field in fields:
            values = document.get(field)
            if not isinstance(values, list):
                continue
            for position, value in enumerate(values, start=1):
                if isinstance(value, dict):
                    entries.append((field, position, value))
    elif isinstance(document, list):
        for position, value in enumerate(document, start=1):
            if isinstance(value, dict):
                entries.append(("blind", position, value))
    return entries


def _blind_severity(field: str, description: str) -> str:
    if field in MEDIUM_BLIND_FIELDS:
        return "medium"
    text = f"{field} {description}".lower()
    if any(keyword in text for keyword in MEDIUM_BLIND_KEYWORDS):
        return "medium"
    return "low"


def _valid_target_evidence(
    target: Path, file_name: str, lines: tuple[int, int]
) -> bool:
    candidate = Path(file_name)
    if candidate.is_absolute():
        return False
    try:
        resolved = (target / candidate).resolve()
        resolved.relative_to(target.resolve())
    except (OSError, ValueError):
        return False
    if not resolved.is_file():
        return False
    try:
        line_count = len(resolved.read_text(encoding="utf-8").splitlines())
    except (OSError, UnicodeError):
        return False
    return 1 <= lines[0] <= lines[1] <= line_count


def _blind_differences(
    blind_path: Path, architecture: Path, target: Path
) -> list[dict]:
    ranges = _architecture_ranges(architecture)
    differences: list[dict] = []
    for field, position, entry in _blind_entries(blind_path):
        file_name = entry.get("file")
        lines = _valid_lines(entry.get("lines"))
        if not isinstance(file_name, str) or not file_name or lines is None:
            continue
        if not _valid_target_evidence(target, file_name, lines):
            continue
        covered = any(
            arch_file == file_name
            and max(arch_start, lines[0]) <= min(arch_end, lines[1])
            for arch_file, arch_start, arch_end in ranges
        )
        if covered:
            continue
        description = entry.get("description")
        differences.append(
            {
                "field": field,
                "position": position,
                "file": file_name,
                "lines": [lines[0], lines[1]],
                "description": (
                    description.strip()
                    if isinstance(description, str) and description.strip()
                    else ""
                ),
            }
        )
    return differences


def _clip_text(value: str, limit: int = 300) -> str:
    text = " ".join(value.split())
    if len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the resumable phase-1 map and review pipeline."
    )
    parser.add_argument("target_positional", nargs="?", metavar="target")
    parser.add_argument("--target")
    parser.add_argument(
        "--workspace",
        type=Path,
        default=None,
        help="workspace directory (default: runs/<target folder name>)",
    )
    parser.add_argument(
        "--fresh",
        action="store_true",
        help="archive an existing workspace before starting a new run",
    )
    parser.add_argument("--architecture", type=Path, default=None)
    parser.add_argument("--surface", type=Path, default=None)
    parser.add_argument("--review", type=Path, default=None)
    parser.add_argument("--sample", type=Path, default=None)
    parser.add_argument("--logs", type=Path, default=None)
    parser.add_argument("--state", type=Path, default=None)
    parser.add_argument(
        "--summary",
        type=Path,
        default=None,
        help="summary path (default: <workspace>/summary.md)",
    )
    parser.add_argument(
        "--mapper-model",
        required=True,
        metavar="PROVIDER/MODEL",
        help="model for mapper stages (from MAPPER=)",
    )
    parser.add_argument(
        "--reviewer-model",
        required=True,
        metavar="PROVIDER/MODEL",
        help="model for reviewer stages (from REVIEWER=)",
    )
    parser.add_argument(
        "--gates-config",
        type=Path,
        default=Path("config/gates.yaml"),
    )
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--opencode", default="opencode")
    args = parser.parse_args(argv)

    if (
        args.target_positional
        and args.target
        and args.target_positional != args.target
    ):
        parser.error("target positional argument disagrees with --target")
    args.target = args.target or args.target_positional
    if not args.target:
        parser.error("a target is required (positional or --target)")
    for option, value in (
        ("--mapper-model", args.mapper_model),
        ("--reviewer-model", args.reviewer_model),
    ):
        if not value.strip():
            parser.error(
                f"{option} must be a non-empty <provider/model> "
                "(set MAPPER= and REVIEWER= when using make)"
            )
    args.mapper_model = args.mapper_model.strip()
    args.reviewer_model = args.reviewer_model.strip()

    target_path = Path(args.target)
    if args.workspace is None:
        args.workspace = Path("runs") / (
            target_path.name or target_path.resolve().name
        )
    if args.architecture is None:
        args.architecture = args.workspace / "architecture"
    if args.surface is None:
        args.surface = args.workspace / "facts" / "surface.json"
    if args.review is None:
        args.review = args.workspace / "review" / "review.yaml"
    if args.sample is None:
        args.sample = args.workspace / "review" / "sample.json"
    if args.logs is None:
        args.logs = args.workspace / "logs"
    if args.state is None:
        args.state = args.workspace / ".state" / "phase1.json"
    if args.summary is None:
        args.summary = args.workspace / "summary.md"
    return args


class Phase1Runner:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.target = args.target
        self.workspace = args.workspace
        self.state_path = args.state
        self.logs_dir = args.logs
        self.blind_path = args.review.parent / "blind.yaml"
        self.fix_findings_path = args.workspace / FIX_FINDINGS
        self.state = self._load_state()
        self.log_index = 0
        conflict = _model_conflict(args.mapper_model, args.reviewer_model)
        if conflict:
            print(
                f"WARNING: mapper and reviewer {conflict} "
                f"({args.mapper_model} vs {args.reviewer_model}); "
                "the review may not be independent.",
                file=sys.stderr,
            )

    def _load_state(self) -> dict:
        if self.state_path.is_file():
            try:
                document = json.loads(self.state_path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                print(
                    f"warning: cannot read checkpoint {self.state_path}: {exc}",
                    file=sys.stderr,
                )
                document = None
            if (
                isinstance(document, dict)
                and document.get("target") == self.target
                and document.get("architecture") == str(self.args.architecture)
            ):
                return document
            if isinstance(document, dict):
                print(
                    "checkpoint target/architecture changed; starting a fresh phase1 run"
                )
        return {
            "version": 1,
            "target": self.target,
            "architecture": str(self.args.architecture),
            "started_at": _now(),
            "updated_at": _now(),
            "steps": {},
        }

    def _save_state(self) -> None:
        self.state["updated_at"] = _now()
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(
            json.dumps(self.state, indent=2) + "\n",
            encoding="utf-8",
        )

    def _step_done(self, step: str, *artifacts: Path) -> bool:
        marker = self.state.get("steps", {}).get(step)
        if not isinstance(marker, dict) or marker.get("status") != "done":
            return False
        return all(artifact.exists() for artifact in artifacts)

    def _mark(self, step: str) -> None:
        self.state.setdefault("steps", {})[step] = {
            "status": "done",
            "at": _now(),
        }
        self._save_state()

    @staticmethod
    def _set_yaml_field(
        path: Path,
        field: str,
        value: str,
        *,
        overwrite: bool = True,
    ) -> None:
        if not path.is_file():
            return
        try:
            document = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, yaml.YAMLError) as exc:
            raise PhaseError(f"cannot update {path}: {exc}") from exc
        if not isinstance(document, dict):
            raise PhaseError(f"cannot update {path}: expected a YAML mapping")
        if field in document and not overwrite:
            return
        document[field] = value
        path.write_text(
            yaml.safe_dump(document, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )

    def _record_mapper_model(self, *, overwrite: bool = True) -> None:
        self._set_yaml_field(
            self.args.architecture / "meta.yaml",
            "mapper_model",
            self.args.mapper_model,
            overwrite=overwrite,
        )

    def _record_reviewer_model(self, *, overwrite: bool = True) -> None:
        self._set_yaml_field(
            self.args.review,
            "reviewer_model",
            self.args.reviewer_model,
            overwrite=overwrite,
        )

    def _ensure_model_fields(self) -> None:
        self._record_mapper_model(overwrite=False)
        self._record_reviewer_model(overwrite=False)

    def _run(self, command: list[object]) -> subprocess.CompletedProcess:
        return subprocess.run(
            [str(part) for part in command],
            capture_output=True,
            text=True,
        )

    def _require(self, result: subprocess.CompletedProcess, description: str) -> None:
        if result.returncode == 0:
            return
        output = (result.stdout + result.stderr).strip()
        raise PhaseError(
            f"{description} failed with exit {result.returncode}"
            + (f":\n{output}" if output else "")
        )

    @staticmethod
    def _is_rate_limit(result: subprocess.CompletedProcess) -> bool:
        if result.returncode == 0:
            return False
        output = (result.stdout + result.stderr).lower()
        return any(marker in output for marker in RATE_LIMIT_MARKERS)

    def _log_opencode(
        self,
        label: str,
        command: list[str],
        role: str,
        model: str,
        prompt: str,
        result: subprocess.CompletedProcess,
    ) -> None:
        self.log_index += 1
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{_timestamp()}-{label}-{self.log_index:03d}.log"
        path = self.logs_dir / filename
        path.write_text(
            "\n".join(
                [
                    f"timestamp: {_now()}",
                    f"role: {role}",
                    f"model: {model}",
                    f"agent: {role}",
                    f"label: {label}",
                    f"command: {json.dumps(command)}",
                    f"exit_code: {result.returncode}",
                    "",
                    "--- prompt ---",
                    prompt,
                    "",
                    "--- stdout ---",
                    result.stdout,
                    "",
                    "--- stderr ---",
                    result.stderr,
                    "",
                ]
            ),
            encoding="utf-8",
        )
        print(f"[opencode] {role} ({model}) log: {path}")

    def _call_opencode(
        self,
        role: str,
        model: str,
        prompt: str,
        label: str,
    ) -> subprocess.CompletedProcess:
        command = [
            self.args.opencode,
            "run",
            "--agent",
            role,
            "--model",
            model,
            prompt,
        ]
        print(f"[opencode] {role} with {model}")
        result = self._run(command)
        self._log_opencode(label, command, role, model, prompt, result)
        return result

    def _model_for(self, role: str) -> str:
        if role == "mapper":
            return self.args.mapper_model
        if role == "reviewer":
            return self.args.reviewer_model
        raise PhaseError(f"unknown agent role {role!r}")

    def _run_agent(
        self, role: str, prompt: str, label: str
    ) -> subprocess.CompletedProcess:
        model = self._model_for(role)
        result = self._call_opencode(role, model, prompt, label)
        if self._is_rate_limit(result):
            raise RateLimitError(label, role, model)
        return result

    def _validate_architecture(self) -> subprocess.CompletedProcess:
        return self._run(
            [
                sys.executable,
                VALIDATE_ARCHITECTURE,
                self.args.architecture,
                self.target,
                "--workspace",
                self.workspace,
                "--surface",
                self.args.surface,
            ]
        )

    def _validate_review(self) -> subprocess.CompletedProcess:
        return self._run(
            [
                sys.executable,
                VALIDATE_REVIEW,
                self.args.review,
                "--architecture",
                self.args.architecture,
                "--target",
                self.target,
                "--sample",
                self.args.sample,
                "--workspace",
                self.workspace,
            ]
        )

    def _run_gate(self) -> subprocess.CompletedProcess:
        return self._run(
            [
                sys.executable,
                GATE,
                "--config",
                self.args.gates_config,
                "--workspace",
                self.workspace,
                "--architecture",
                self.args.architecture,
                "--target",
                self.target,
                "--review",
                self.args.review,
                "--sample",
                self.args.sample,
                "--surface",
                self.args.surface,
            ]
        )

    @staticmethod
    def _criterion_failed(output: str, name: str) -> bool:
        for line in output.splitlines():
            if line.startswith(name + ":") and "FAIL" in line:
                return True
        return False

    def _load_review(self) -> dict | None:
        try:
            document = _load_yaml(self.args.review)
        except (OSError, UnicodeError, yaml.YAMLError):
            return None
        return document if isinstance(document, dict) else None

    def _add_blind_gap_findings(self) -> int:
        review = self._load_review()
        if review is None:
            return 0
        findings = review.get("findings")
        if not isinstance(findings, list):
            findings = []
            review["findings"] = findings
        differences = _blind_differences(
            self.args.review.parent / "blind.yaml",
            self.args.architecture,
            Path(self.target),
        )
        if not differences:
            return 0
        existing_gaps = [
            finding
            for finding in findings
            if isinstance(finding, dict)
            and finding.get("type") == "gap"
        ]

        next_number = 1
        for finding in findings:
            if not isinstance(finding, dict):
                continue
            finding_id = finding.get("id")
            if isinstance(finding_id, str):
                match = re.fullmatch(r"RV-(\d+)", finding_id)
                if match:
                    next_number = max(next_number, int(match.group(1)) + 1)

        added = 0
        changed = False
        for difference in differences:
            file_name = difference["file"]
            lines = difference["lines"]
            field = difference["field"]
            severity = _blind_severity(field, difference["description"])
            overlapping: list[dict] = []
            for finding in existing_gaps:
                evidence = finding.get("evidence")
                if not isinstance(evidence, dict):
                    continue
                if evidence.get("file") != file_name:
                    continue
                existing_lines = _valid_lines(evidence.get("lines"))
                if existing_lines is None:
                    continue
                if max(existing_lines[0], lines[0]) <= min(
                    existing_lines[1], lines[1]
                ):
                    overlapping.append(finding)
            if overlapping:
                for existing in overlapping:
                    if existing.get("severity") != severity:
                        existing["severity"] = severity
                        changed = True
                continue
            explanation = (
                f"Blind-pass {field} observation not covered by the map"
            )
            if difference["description"]:
                explanation += ": " + difference["description"]
            finding = {
                "id": f"RV-{next_number:02d}",
                "type": "gap",
                "target": "none",
                "severity": severity,
                "evidence": {"file": file_name, "lines": list(lines)},
                "explanation": _clip_text(explanation),
            }
            findings.append(finding)
            next_number += 1
            added += 1
            changed = True
        if changed:
            self.args.review.write_text(
                yaml.safe_dump(
                    review, sort_keys=False, allow_unicode=True
                ),
                encoding="utf-8",
            )
            if added:
                print(f"added {added} blind-pass gap finding(s)")
        return added

    def _open_findings(self) -> list[dict]:
        document = self._load_review()
        if document is None:
            return []
        findings = document.get("findings")
        if not isinstance(findings, list):
            return []
        return [
            finding
            for finding in findings
            if isinstance(finding, dict) and _finding_open(finding)
        ]

    def _write_fix_findings(self, findings: list[dict]) -> None:
        document = {"findings": [dict(finding) for finding in findings]}
        self.fix_findings_path.parent.mkdir(parents=True, exist_ok=True)
        self.fix_findings_path.write_text(
            yaml.safe_dump(document, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )

    def _rebuttal_notes(self) -> dict[str, str]:
        try:
            document = _load_yaml(self.fix_findings_path)
        except (OSError, UnicodeError, yaml.YAMLError):
            return {}
        if not isinstance(document, dict):
            return {}
        findings = document.get("findings")
        if not isinstance(findings, list):
            return {}
        notes: dict[str, str] = {}
        for finding in findings:
            if not isinstance(finding, dict):
                continue
            finding_id = finding.get("id")
            note = finding.get("note")
            if (
                isinstance(finding_id, str)
                and isinstance(note, str)
                and note.strip()
            ):
                notes[finding_id] = note.strip()
        return notes

    def _merge_finding_notes(self, notes: dict[str, str]) -> None:
        if not notes:
            return
        document = self._load_review()
        if document is None:
            return
        findings = document.get("findings")
        if not isinstance(findings, list):
            return
        for finding in findings:
            if not isinstance(finding, dict):
                continue
            note = notes.get(finding.get("id"))
            if note:
                finding["note"] = note
        self.args.review.write_text(
            yaml.safe_dump(document, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )

    def _reviewer_recheck(
        self,
        findings: list[dict],
        changed: list[str],
        round_number: int,
    ) -> None:
        notes = self._rebuttal_notes()
        detail = ", ".join(
            f"{finding.get('id')} ({finding.get('target')})"
            for finding in findings
        )
        prompt = (
            f"/review-check --target {self.target} "
            f"--workspace {self.workspace}\n"
            "Re-check only these finding targets: "
            f"{detail or '(none)'}"
            "\nArchitecture items changed by the mapper: "
            f"{', '.join(changed) if changed else '(none)'}"
            "\nFindings with mapper rebuttals: "
            f"{', '.join(sorted(notes)) if notes else '(none)'}"
            "\nSet each finding's status in review.yaml to resolved, "
            "still_open, rebuttal_accepted or rebuttal_rejected. Keep all "
            "other verdicts unchanged. Do not edit the architecture."
        )
        result = self._run_agent(
            "reviewer", prompt, f"reviewer-recheck-round-{round_number}"
        )
        self._require(result, "reviewer re-check")
        self._record_reviewer_model()

    def _finish_gate(self, output: str) -> int:
        self.state.setdefault("steps", {})["gate"] = {
            "status": "done",
            "at": _now(),
            "output": output,
        }
        self.state["gate_output"] = output
        self._save_state()
        print(output.rstrip())
        print("PHASE1: PASS")
        return 0

    def _surface_scan(self) -> None:
        if self._step_done("surface_scan", self.args.surface):
            print("[1/8] surface scan: already complete")
            return
        print("[1/8] surface scan")
        result = self._run(
            [
                sys.executable,
                SURFACE_SCAN,
                self.target,
                "--workspace",
                self.workspace,
                "--out",
                self.args.surface,
            ]
        )
        self._require(result, "surface scan")
        if not self.args.surface.is_file():
            raise PhaseError(f"surface scan did not write {self.args.surface}")
        self._mark("surface_scan")

    def _mapper(self) -> None:
        if self._step_done("mapper", self.args.architecture):
            print("[2/8] map: already complete")
            self._record_mapper_model(overwrite=False)
            return
        print("[2/8] map")
        result = self._run_agent(
            "mapper",
            f"/map --target {self.target} --workspace {self.workspace}",
            "mapper-map",
        )
        self._require(result, "mapper /map")
        self._record_mapper_model()
        self._mark("mapper")

    def _validate_architecture_until_clean(self, label: str) -> None:
        retries = 0
        while True:
            result = self._validate_architecture()
            if result.returncode == 0:
                print((result.stdout or "").rstrip())
                return
            output = (result.stdout + result.stderr).strip()
            if retries >= MAX_MAPPER_RETRIES:
                raise PhaseError(
                    "validate_architecture still fails after "
                    f"{MAX_MAPPER_RETRIES} mapper retries ({label}):\n{output}"
                )
            retries += 1
            print(f"validation failed; asking mapper to fix (retry {retries})")
            prompt = (
                f"/map --target {self.target} --workspace {self.workspace}\n\n"
                "Fix these validate_architecture.py errors:\n"
                f"{output}"
            )
            mapper_result = self._run_agent(
                "mapper",
                prompt,
                f"{label}-validate-retry-{retries}",
            )
            self._require(mapper_result, "mapper validation retry")
            self._record_mapper_model()
            self.state.setdefault("steps", {})[
                f"{label}_validate_retry_{retries}"
            ] = {"status": "done", "at": _now()}
            self._save_state()

    def _validate_architecture_step(self) -> None:
        if self._step_done("validate_architecture"):
            print("[3/8] validate architecture: already complete")
            return
        print("[3/8] validate architecture")
        self._validate_architecture_until_clean("mapper")
        self._mark("validate_architecture")

    def _review_sample(self) -> None:
        if self._step_done("review_sample", self.args.sample):
            print("[4/8] review sample: already complete")
            return
        print("[4/8] review sample")
        result = self._run(
            [
                sys.executable,
                REVIEW_SAMPLE,
                self.args.architecture,
                "--workspace",
                self.workspace,
                "--seed",
                self.args.seed,
                "--out",
                self.args.sample,
            ]
        )
        self._require(result, "review sample")
        if not self.args.sample.is_file():
            raise PhaseError(f"review sample did not write {self.args.sample}")
        self._mark("review_sample")

    def _review_blind(self) -> None:
        if self._step_done("review_blind", self.blind_path):
            print("[5/8] blind review: already complete")
            return
        print("[5/8] blind review")
        self.args.review.parent.mkdir(parents=True, exist_ok=True)
        result = self._run_agent(
            "reviewer",
            f"/review-blind --target {self.target} --workspace {self.workspace}",
            "reviewer-blind",
        )
        self._require(result, "reviewer /review-blind")
        if not self.blind_path.is_file():
            raise PhaseError(f"blind review did not write {self.blind_path}")
        self._mark("review_blind")

    def _review_check(self) -> None:
        if self._step_done("review_check", self.args.review):
            print("[6/8] review check: already complete")
            self._add_blind_gap_findings()
            self._record_reviewer_model(overwrite=False)
            return
        print("[6/8] review check")
        result = self._run_agent(
            "reviewer",
            f"/review-check --target {self.target} --workspace {self.workspace}",
            "reviewer-check",
        )
        self._require(result, "reviewer /review-check")
        if not self.args.review.is_file():
            raise PhaseError(f"review check did not write {self.args.review}")
        self._add_blind_gap_findings()
        self._record_reviewer_model()
        self._mark("review_check")

    def _validate_review_until_clean(self, label: str) -> None:
        result = self._validate_review()
        if result.returncode == 0:
            print((result.stdout or "").rstrip())
            return

        output = (result.stdout + result.stderr).strip()
        print("review validation failed; asking reviewer to repair it once")
        prompt = (
            f"/review-check --target {self.target} "
            f"--workspace {self.workspace}\n\n"
            "Fix these validate_review.py errors:\n"
            f"{output}"
        )
        retry = self._run_agent(
            "reviewer", prompt, f"{label}-review-repair"
        )
        self._require(retry, "reviewer /review-check repair")
        self._add_blind_gap_findings()
        self._record_reviewer_model()
        self.state.setdefault("steps", {})[f"{label}_review_repair"] = {
            "status": "done",
            "at": _now(),
        }
        self._save_state()

        result = self._validate_review()
        if result.returncode != 0:
            output = (result.stdout + result.stderr).strip()
            raise PhaseError(
                "validate_review still fails after one reviewer repair:\n"
                f"{output}"
            )
        print((result.stdout or "").rstrip())

    def _validate_review_step(self) -> None:
        if self._step_done("validate_review"):
            print("[7/8] validate review: already complete")
            return
        print("[7/8] validate review")
        self._validate_review_until_clean("review")
        self._mark("validate_review")

    def _gate_and_fix(self) -> int:
        if self._step_done("gate"):
            output = self.state.get("gate_output")
            if isinstance(output, str) and output:
                print(output.rstrip())
            print("PHASE1: PASS (resumed)")
            return 0

        print("[8/8] gate")
        gate_result = self._run_gate()
        output = (gate_result.stdout + gate_result.stderr).strip()
        open_findings = self._open_findings()
        if gate_result.returncode == 0 and not open_findings:
            return self._finish_gate(output)
        if gate_result.returncode != 0:
            print(output)

        for round_number in range(1, MAX_FIX_ROUNDS + 1):
            if not open_findings:
                break
            print(
                f"{len(open_findings)} open finding(s); fix round "
                f"{round_number}/{MAX_FIX_ROUNDS}"
            )
            before = _snapshot_architecture(self.args.architecture)
            self._write_fix_findings(open_findings)

            prompt = (
                f"/fix-review --target {self.target} "
                f"--workspace {self.workspace}\n\n"
                f"Open findings are listed in {self.fix_findings_path}. "
                "For each finding, either fix the architecture map or record "
                "a short rebuttal in that finding's note. Blind-pass gap "
                "findings must be added to the architecture (secrets/config "
                "handling can be one component) or rebutted with a reason "
                "(for example: template with placeholders only). Never edit "
                "the review directory."
            )
            fix_result = self._run_agent(
                "mapper",
                prompt,
                f"mapper-fix-review-round-{round_number}",
            )
            self._require(fix_result, "mapper /fix-review")
            self._record_mapper_model()

            self._validate_architecture_until_clean(
                f"fix-round-{round_number}"
            )
            after = _snapshot_architecture(self.args.architecture)
            changed = _changed_item_ids(before, after)
            notes = self._rebuttal_notes()
            self._merge_finding_notes(notes)

            self._reviewer_recheck(open_findings, changed, round_number)
            self._add_blind_gap_findings()
            self._merge_finding_notes(notes)
            self._validate_review_until_clean(
                f"fix-round-{round_number}"
            )

            self.state.setdefault("steps", {})[
                f"fix_round_{round_number}"
            ] = {
                "status": "done",
                "at": _now(),
                "findings": [
                    finding.get("id") for finding in open_findings
                ],
                "changed": changed,
                "rebuttals": sorted(notes),
            }
            self._save_state()

            gate_result = self._run_gate()
            output = (gate_result.stdout + gate_result.stderr).strip()
            if gate_result.returncode != 0:
                print(output)
            open_findings = self._open_findings()

        if gate_result.returncode == 0:
            return self._finish_gate(output)
        print("PHASE1: FAIL")
        return 1

    def _write_summary(self) -> None:
        result = self._run(
            [
                sys.executable,
                MAKE_SUMMARY,
                "--workspace",
                self.workspace,
                "--target",
                self.target,
                "--architecture",
                self.args.architecture,
                "--review",
                self.args.review,
                "--sample",
                self.args.sample,
                "--surface",
                self.args.surface,
                "--config",
                self.args.gates_config,
                "--state",
                self.state_path,
                "--out",
                self.args.summary,
            ]
        )
        output = (result.stdout + result.stderr).strip()
        if result.returncode != 0:
            print(
                f"warning: summary generation failed: {output}",
                file=sys.stderr,
            )
            return
        print(f"summary: {self.args.summary}")
        try:
            lines = self.args.summary.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            return
        for line in lines[:12]:
            print(line)
        self.state.setdefault("steps", {})["summary"] = {
            "status": "done",
            "at": _now(),
            "path": str(self.args.summary),
        }
        self._save_state()

    def run(self) -> int:
        self._ensure_model_fields()
        self._save_state()
        self._surface_scan()
        self._mapper()
        self._validate_architecture_step()
        self._review_sample()
        self._review_blind()
        self._review_check()
        self._validate_review_step()
        result = self._gate_and_fix()
        self._write_summary()
        return result


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if args.workspace.exists():
        complete = _checkpoint_complete(args.state)
        if complete and not args.fresh:
            print(
                f"error: workspace {args.workspace} already has a complete "
                "phase1 checkpoint; use --fresh to archive it and start over",
                file=sys.stderr,
            )
            return 2
        if args.fresh:
            archive = _archive_workspace(args.workspace)
            print(f"archived {args.workspace} -> {archive}")
    runner = Phase1Runner(args)
    try:
        return runner.run()
    except RateLimitError as exc:
        runner._save_state()
        print(
            f"rate limit in stage '{exc.stage}' using {exc.role} model "
            f"{exc.model}; checkpoint saved to {runner.state_path}",
            file=sys.stderr,
        )
        print(
            "Re-run the same command with a different MAPPER= or REVIEWER= "
            "to resume",
            file=sys.stderr,
        )
        return 3
    except PhaseError as exc:
        print(f"error: {exc}", file=sys.stderr)
        try:
            runner._write_summary()
        except Exception:  # pragma: no cover - summary is best effort here
            pass
        print("PHASE1: FAIL")
        return 1


if __name__ == "__main__":
    sys.exit(main())
