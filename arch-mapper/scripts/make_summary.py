#!/usr/bin/env python3
"""Write a deterministic one-page phase-1 summary without any LLM involvement.

Usage:
    python scripts/make_summary.py [--workspace runs/<name>] [--target <target>] \
        [--architecture <dir>] [--review <review.yaml>] \
        [--sample <sample.json>] [--surface <surface.json>] \
        [--config config/gates.yaml] [--state <phase1.json>] \
        [--out <workspace>/summary.md]

With --workspace the architecture, review, sample, surface, state and output
paths default to the workspace. The first line is a deterministic phase-1
decision (PASS, RETEST or NEEDS HUMAN), followed by the next step, at most
eight items to read by hand, the key numbers, the models and run date, and a
plain-word trust section.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = Path(__file__).resolve().parent
GATE = SCRIPTS_DIR / "gate_phase1.py"
VALIDATOR = SCRIPTS_DIR / "validate_architecture.py"
FAMILIES_CONFIG = ROOT / "config" / "families.yaml"

CRITERION_RE = re.compile(
    r"^(?P<name>[a-z_]+): (?P<body>.*): (?P<result>PASS|FAIL)"
    r"(?: \[.*\])?$"
)
COVERAGE_RE = re.compile(
    r"Coverage:\s+(\d+)\s+surface item\(s\),\s+(\d+)\s+mapped,\s+"
    r"(\d+)\s+dismissed,\s+(\d+)\s+unaccounted"
)
VALIDATOR_SUMMARY_RE = re.compile(r"Summary:\s+(\d+)\s+error\(s\)")
RESOLVED_STATUSES = {"resolved", "rebuttal_accepted"}
NONE_RECORDED = "none recorded"
FINDING_STATUSES = {
    "resolved",
    "still_open",
    "rebuttal_accepted",
    "rebuttal_rejected",
}

ARCH_ITEM_FILES = (
    "components.yaml",
    "trust_boundaries.yaml",
    "entry_points.yaml",
    "data_flows.yaml",
    "security_controls.yaml",
    "sinks.yaml",
)
ARCH_COUNT_FILES = ARCH_ITEM_FILES + ("accounting.yaml",)
BLIND_LIST_FIELDS = (
    "entry_points",
    "dangerous_operations",
    "trust_boundaries",
    "secrets_handling",
)

SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".tox",
    ".nox",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".eggs",
    "__pycache__",
    "node_modules",
    "venv",
    ".venv",
    "virtualenv",
    "env",
    "site-packages",
    "dist",
    "build",
}
SOURCE_LANGUAGE_SUFFIXES = {
    ".py": "python",
    ".pyw": "python",
    ".pyi": "python",
    ".js": "js",
    ".jsx": "js",
    ".mjs": "js",
    ".cjs": "js",
    ".ts": "ts",
    ".mts": "ts",
    ".cts": "ts",
    ".tsx": "tsx",
    ".go": "go",
    ".java": "java",
    ".rb": "rb",
    ".php": "php",
    ".rs": "rs",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".hpp": "cpp",
    ".hh": "cpp",
    ".hxx": "cpp",
    ".cs": "cs",
}
NON_PYTHON_LANGUAGES = (
    "js",
    "ts",
    "tsx",
    "go",
    "java",
    "rb",
    "php",
    "rs",
    "c",
    "cpp",
    "cs",
)
META_LANGUAGE_KEYS = (
    "source_files_by_language",
    "counts_by_language",
    "source_files",
    "language_counts",
    "languages",
)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Write a deterministic phase-1 summary."
    )
    parser.add_argument("--workspace", type=Path, default=None)
    parser.add_argument("--target", type=Path, default=None)
    parser.add_argument("--architecture", type=Path, default=None)
    parser.add_argument("--review", type=Path, default=None)
    parser.add_argument("--sample", type=Path, default=None)
    parser.add_argument("--surface", type=Path, default=None)
    parser.add_argument(
        "--config", type=Path, default=ROOT / "config" / "gates.yaml"
    )
    parser.add_argument("--state", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    if args.workspace is None:
        name = args.target.name if args.target is not None else "default"
        args.workspace = Path("runs") / name
    if args.target is None:
        args.target = Path("targets") / args.workspace.name
    if args.architecture is None:
        args.architecture = args.workspace / "architecture"
    if args.review is None:
        args.review = args.workspace / "review" / "review.yaml"
    if args.sample is None:
        args.sample = args.workspace / "review" / "sample.json"
    if args.surface is None:
        candidate = args.workspace / "facts" / "surface.json"
        args.surface = candidate if candidate.is_file() else None
    if args.state is None:
        args.state = args.workspace / ".state" / "phase1.json"
    if args.out is None:
        args.out = args.workspace / "summary.md"
    return args


def _load_yaml(path: Path) -> object:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _load_state(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    return document if isinstance(document, dict) else {}


def _finding_status(finding: dict) -> str:
    if finding.get("resolved") is True:
        return "resolved"
    status = finding.get("status")
    if isinstance(status, str) and status in FINDING_STATUSES:
        return status
    return "still_open"


def _finding_open(finding: dict) -> bool:
    return _finding_status(finding) not in RESOLVED_STATUSES


def _verdict_value(value: object) -> str | None:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str) and value in {"true", "false", "unverifiable"}:
        return value
    return None


def _model_provider_and_name(model: object) -> tuple[str, str]:
    text = str(model).strip()
    if "/" in text:
        provider, name = text.split("/", 1)
    else:
        provider, name = "", text
    return provider.strip().lower(), name.strip().lower()


def _load_family_map(path: Path = FAMILIES_CONFIG) -> dict[str, str]:
    try:
        document = _load_yaml(path)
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
    model: object, families: dict[str, str] | None = None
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


def _model_conflict(mapper: object, reviewer: object) -> str | None:
    families = _load_family_map()
    mapper_family = _model_family(mapper, families)
    reviewer_family = _model_family(reviewer, families)
    if not mapper_family or not reviewer_family:
        return "have unknown model family"
    if mapper_family == reviewer_family:
        return f"share model family '{mapper_family}'"
    return None


def _gate_results(
    args: argparse.Namespace,
) -> tuple[list[tuple[str, str, str]], str]:
    command = [
        sys.executable,
        str(GATE),
        "--config",
        str(args.config),
        "--workspace",
        str(args.workspace),
        "--target",
        str(args.target),
        "--architecture",
        str(args.architecture),
        "--review",
        str(args.review),
        "--sample",
        str(args.sample),
    ]
    if args.surface is not None:
        command.extend(["--surface", str(args.surface)])
    result = subprocess.run(command, capture_output=True, text=True)
    output = (result.stdout + result.stderr).strip()
    criteria: list[tuple[str, str, str]] = []
    overall = "FAIL"
    for line in output.splitlines():
        match = CRITERION_RE.match(line.strip())
        if match:
            criteria.append(
                (
                    match.group("name"),
                    match.group("body"),
                    match.group("result"),
                )
            )
        elif line.strip().startswith("OVERALL:"):
            overall = line.split(":", 1)[1].strip()
    return criteria, overall


def _coverage(args: argparse.Namespace) -> dict[str, int]:
    command = [
        sys.executable,
        str(VALIDATOR),
        str(args.architecture),
        str(args.target),
    ]
    if args.surface is not None:
        command.extend(["--surface", str(args.surface)])
    result = subprocess.run(command, capture_output=True, text=True)
    output = result.stdout
    coverage = COVERAGE_RE.search(output)
    errors = VALIDATOR_SUMMARY_RE.search(output)
    return {
        "surface_items": int(coverage.group(1)) if coverage else 0,
        "mapped": int(coverage.group(2)) if coverage else 0,
        "dismissed": int(coverage.group(3)) if coverage else 0,
        "unaccounted": int(coverage.group(4)) if coverage else 0,
        "validator_errors": int(errors.group(1)) if errors else 0,
    }


def _fix_rounds(state: dict) -> list[tuple[int, dict]]:
    steps = state.get("steps")
    if not isinstance(steps, dict):
        return []
    rounds: list[tuple[int, dict]] = []
    for key, value in steps.items():
        match = re.fullmatch(r"fix_round_(\d+)", key)
        if match and isinstance(value, dict):
            rounds.append((int(match.group(1)), value))
    return sorted(rounds, key=lambda item: item[0])


def _one_line(value: object, limit: int = 160) -> str:
    text = " ".join(str(value).split())
    if len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text


def _valid_lines(value: object) -> tuple[int, int] | None:
    if (
        isinstance(value, list)
        and len(value) == 2
        and all(
            isinstance(number, int) and not isinstance(number, bool)
            for number in value
        )
    ):
        return value[0], value[1]
    return None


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


def _format_location(file_name: object, lines: object) -> str:
    parsed = _valid_lines(lines)
    if isinstance(file_name, str) and file_name:
        if parsed is not None:
            return f"{file_name}:{parsed[0]}-{parsed[1]}"
        return file_name
    return "(no file:lines)"


def _load_item_list(path: Path) -> list | None:
    if not path.is_file():
        return None
    try:
        document = _load_yaml(path)
    except (OSError, UnicodeError, yaml.YAMLError):
        return None
    if document is None:
        return []
    return document if isinstance(document, list) else None


def _architecture_data(
    architecture: Path,
) -> tuple[
    dict[str, int],
    dict[str, str],
    list[dict],
    list[tuple[str, int, int]],
]:
    counts: dict[str, int] = {}
    locations_by_id: dict[str, str] = {}
    items: list[dict] = []
    all_ranges: list[tuple[str, int, int]] = []
    for filename in ARCH_COUNT_FILES:
        document = _load_item_list(architecture / filename)
        counts[filename] = len(document) if document is not None else 0
        if filename == "accounting.yaml" or document is None:
            continue
        for item in document:
            if not isinstance(item, dict):
                continue
            ranges = _item_locations(item)
            all_ranges.extend(range_ for range_ in ranges if range_ not in all_ranges)
            item_id = item.get("id")
            if not isinstance(item_id, str) or not item_id:
                continue
            first = ranges[0] if ranges else None
            location = (
                _format_location(first[0], [first[1], first[2]])
                if first is not None
                else "(no file:lines)"
            )
            locations_by_id.setdefault(item_id, location)
            items.append(
                {
                    "id": item_id,
                    "file": first[0] if first is not None else None,
                    "lines": [first[1], first[2]] if first is not None else None,
                    "filename": filename,
                    "basis": item.get("basis"),
                }
            )
    return counts, locations_by_id, items, all_ranges


def _meta_language_counts(meta: object) -> dict[str, int] | None:
    if not isinstance(meta, dict):
        return None
    for key in META_LANGUAGE_KEYS:
        value = meta.get(key)
        if not isinstance(value, dict):
            continue
        counts: dict[str, int] = {}
        for language, count in value.items():
            if (
                isinstance(language, str)
                and isinstance(count, int)
                and not isinstance(count, bool)
                and count >= 0
            ):
                counts[language.strip().lower()] = count
        return counts
    return None


def _surface_data(
    surface: Path | None,
) -> tuple[dict[str, str], list[str], dict[str, int] | None]:
    locations: dict[str, str] = {}
    files: list[str] = []
    language_counts: dict[str, int] | None = None
    if surface is None or not surface.is_file():
        return locations, files, language_counts
    try:
        document = json.loads(surface.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return locations, files, language_counts
    if not isinstance(document, dict):
        return locations, files, language_counts
    language_counts = _meta_language_counts(document.get("meta"))
    items = document.get("items")
    if not isinstance(items, list):
        return locations, files, language_counts
    for item in items:
        if not isinstance(item, dict):
            continue
        file_name = item.get("file")
        if isinstance(file_name, str) and file_name:
            files.append(file_name)
        item_id = item.get("id")
        if isinstance(item_id, str) and item_id:
            locations[item_id] = _format_location(
                file_name, item.get("lines")
            )
    return locations, files, language_counts


def _source_language(file_name: str) -> str | None:
    return SOURCE_LANGUAGE_SUFFIXES.get(Path(file_name).suffix.lower())


def _count_source_files(
    target: Path, surface_files: list[str]
) -> dict[str, int]:
    counts: dict[str, int] = {}
    seen: set[str] = set()

    def add(file_name: str) -> None:
        normalized = file_name.replace(os.sep, "/")
        if normalized in seen:
            return
        language = _source_language(file_name)
        if language is None:
            return
        seen.add(normalized)
        counts[language] = counts.get(language, 0) + 1

    if target.is_dir():
        for root, dirs, files in os.walk(target):
            dirs[:] = sorted(
                directory
                for directory in dirs
                if directory not in SKIP_DIRS
                and not directory.endswith(".egg-info")
            )
            for name in sorted(files):
                path = Path(root) / name
                try:
                    with path.open("rb") as handle:
                        chunk = handle.read(8192)
                except OSError:
                    continue
                if b"\x00" in chunk:
                    continue
                add(str(path.relative_to(target)))
    for file_name in surface_files:
        add(file_name)
    return counts


def _weak_languages(
    target: Path,
    surface_files: list[str],
    language_counts: dict[str, int] | None = None,
) -> list[str]:
    counts = (
        language_counts
        if language_counts is not None
        else _count_source_files(target, surface_files)
    )
    source_total = counts.get("python", 0) + sum(
        counts.get(language, 0) for language in NON_PYTHON_LANGUAGES
    )
    non_python_total = sum(
        counts.get(language, 0) for language in NON_PYTHON_LANGUAGES
    )
    if source_total <= 0 or non_python_total * 5 <= source_total:
        return []
    return sorted(
        language
        for language in NON_PYTHON_LANGUAGES
        if counts.get(language, 0) > 0
    )


def _blind_entries(directory: Path) -> list[tuple[str, int, dict]] | None:
    path = directory / "blind.yaml"
    if not path.is_file():
        return None
    try:
        document = _load_yaml(path)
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


def _blind_differences(
    args: argparse.Namespace,
    architecture_ranges: list[tuple[str, int, int]],
    review: dict,
) -> list[tuple[str, str, str]]:
    entries = _blind_entries(args.review.parent)
    if entries is None:
        # No blind.yaml is available; fall back to the observations recorded in
        # review.yaml so a wholly empty blind pass can still be recognised.
        blind_pass = review.get("blind_pass")
        if not isinstance(blind_pass, list):
            return []
        return [
            (
                f"blind-pass-{position}",
                "review/review.yaml",
                "blind-pass observation: " + _one_line(value, 100),
            )
            for position, value in enumerate(blind_pass, start=1)
            if isinstance(value, str) and value.strip()
        ]

    differences: list[tuple[str, str, str]] = []
    for field, position, entry in entries:
        file_name = entry.get("file")
        lines = _valid_lines(entry.get("lines"))
        if not isinstance(file_name, str) or not file_name or lines is None:
            differences.append(
                (
                    f"blind-{field}-{position}",
                    "(no file:lines)",
                    f"malformed blind-pass observation in {field}",
                )
            )
            continue
        covered = any(
            arch_file == file_name
            and max(arch_start, lines[0]) <= min(arch_end, lines[1])
            for arch_file, arch_start, arch_end in architecture_ranges
        )
        if covered:
            continue
        description = entry.get("description")
        why = "blind-pass observation not covered by the map"
        if isinstance(description, str) and description.strip():
            why += ": " + _one_line(description, 100)
        differences.append(
            (
                f"blind-{field}-{position}",
                _format_location(file_name, entry.get("lines")),
                why,
            )
        )
    return differences


def _read_unknowns(architecture: Path) -> str:
    path = architecture / "unknowns.md"
    if not path.is_file():
        return ""
    try:
        content = path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        return ""
    if content == NONE_RECORDED:
        return ""
    return content


def _sample_summary(sample_path: Path) -> str:
    if not sample_path.is_file():
        return "no sample file"
    try:
        document = json.loads(sample_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return "sample file unreadable"
    if not isinstance(document, dict):
        return "sample file unreadable"
    count = document.get("sampled_count")
    if isinstance(count, int) and not isinstance(count, bool):
        return f"{count} sampled item(s)"
    ids = document.get("sampled_ids")
    if isinstance(ids, list):
        return f"{len(ids)} sampled item(s)"
    return "sample count unknown"


def _run_date(state: dict, meta: dict) -> str:
    for candidate in (state.get("started_at"), meta.get("mapped_at")):
        if isinstance(candidate, str) and candidate.strip():
            value = candidate.strip()
            match = re.match(r"(\d{4}-\d{2}-\d{2})", value)
            return match.group(1) if match else value
    return datetime.now(timezone.utc).date().isoformat()


def _finding_location(
    finding: dict,
    arch_locations: dict[str, str],
    surface_locations: dict[str, str],
) -> str:
    evidence = finding.get("evidence")
    if isinstance(evidence, dict):
        location = _format_location(
            evidence.get("file"), evidence.get("lines")
        )
        if location != "(no file:lines)":
            return location
    target = finding.get("target")
    if isinstance(target, str):
        if target in arch_locations:
            return arch_locations[target]
        if target in surface_locations:
            return surface_locations[target]
    return "(no file:lines)"


def _finding_label(finding: dict) -> str:
    finding_id = str(finding.get("id", "?"))
    target = finding.get("target")
    if target not in (None, "", "none"):
        return f"{finding_id} -> {target}"
    return f"{finding_id} (target none)"


def _manual_items(
    findings: list[dict],
    verdicts: list[dict],
    architecture_items: list[dict],
    arch_locations: dict[str, str],
    surface_locations: dict[str, str],
    blind_differences: list[tuple[str, str, str]],
) -> list[tuple[str, str, str]]:
    items: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str, str]] = set()

    def add(item_id: str, location: str, why: str) -> None:
        key = (item_id, location, why)
        if key in seen:
            return
        seen.add(key)
        items.append(key)

    def id_location(item_id: str) -> str:
        if item_id in arch_locations:
            return arch_locations[item_id]
        if item_id in surface_locations:
            return surface_locations[item_id]
        return "(no file:lines)"

    for verdict in verdicts:
        value = _verdict_value(verdict.get("verdict"))
        item_id = str(verdict.get("id", "?"))
        note = verdict.get("note")
        suffix = (
            ": " + _one_line(note, 100)
            if isinstance(note, str) and note.strip()
            else ""
        )
        if value == "false":
            add(item_id, id_location(item_id), "false verdict" + suffix)
        elif value == "unverifiable":
            add(item_id, id_location(item_id), "unverifiable verdict" + suffix)

    for finding in findings:
        if _finding_status(finding) == "rebuttal_rejected":
            note = finding.get("note")
            suffix = (
                ": " + _one_line(note, 100)
                if isinstance(note, str) and note.strip()
                else ""
            )
            add(
                _finding_label(finding),
                _finding_location(finding, arch_locations, surface_locations),
                "rejected rebuttal (open finding)" + suffix,
            )
    for finding in findings:
        if (
            _finding_open(finding)
            and _finding_status(finding) != "rebuttal_rejected"
        ):
            add(
                _finding_label(finding),
                _finding_location(finding, arch_locations, surface_locations),
                "open finding "
                f"({finding.get('severity', '?')}, {finding.get('type', '?')})",
            )
    for item_id, location, why in blind_differences:
        add(item_id, location, why)
    for finding in findings:
        if _finding_status(finding) == "resolved":
            add(
                _finding_label(finding),
                _finding_location(finding, arch_locations, surface_locations),
                "fixed finding; verify the fix",
            )
    for finding in findings:
        if _finding_status(finding) == "rebuttal_accepted":
            note = finding.get("note")
            suffix = (
                ": " + _one_line(note, 100)
                if isinstance(note, str) and note.strip()
                else ""
            )
            add(
                _finding_label(finding),
                _finding_location(finding, arch_locations, surface_locations),
                "accepted rebuttal; verify the rebuttal" + suffix,
            )
    for item in architecture_items:
        if item.get("basis") != "inferred":
            continue
        if _valid_lines(item.get("lines")) is None:
            continue
        add(
            str(item.get("id", "?")),
            _format_location(item.get("file"), item.get("lines")),
            "inferred basis; not directly observed",
        )
    return items


def build_summary(args: argparse.Namespace) -> str:
    meta: dict = {}
    meta_path = args.architecture / "meta.yaml"
    if meta_path.is_file():
        try:
            document = _load_yaml(meta_path)
        except (OSError, UnicodeError, yaml.YAMLError):
            document = None
        if isinstance(document, dict):
            meta = document

    review: dict = {}
    if args.review.is_file():
        try:
            document = _load_yaml(args.review)
        except (OSError, UnicodeError, yaml.YAMLError):
            document = None
        if isinstance(document, dict):
            review = document

    findings = [
        finding
        for finding in review.get("findings", [])
        if isinstance(finding, dict)
    ]
    verdicts = [
        verdict
        for verdict in review.get("verdicts", [])
        if isinstance(verdict, dict)
    ]
    verdict_counts = {"true": 0, "false": 0, "unverifiable": 0}
    for verdict in verdicts:
        value = _verdict_value(verdict.get("verdict"))
        if value is not None:
            verdict_counts[value] += 1

    criteria, overall = _gate_results(args)
    coverage = _coverage(args)
    state = _load_state(args.state)
    counts, arch_locations, architecture_items, arch_ranges = (
        _architecture_data(args.architecture)
    )
    surface_locations, surface_files, language_counts = _surface_data(
        args.surface
    )
    known_notes = _read_unknowns(args.architecture)
    weak_languages = _weak_languages(
        args.target, surface_files, language_counts
    )
    blind_differences = _blind_differences(args, arch_ranges, review)
    gap_findings = [
        finding for finding in findings if finding.get("type") == "gap"
    ]
    if gap_findings:
        blind_gap_found = len(gap_findings)
        blind_gap_fixed = sum(
            1
            for finding in gap_findings
            if _finding_status(finding) == "resolved"
        )
        blind_gap_rebutted = sum(
            1
            for finding in gap_findings
            if _finding_status(finding) == "rebuttal_accepted"
        )
        blind_gap_open = blind_gap_found - blind_gap_fixed - blind_gap_rebutted
    elif (args.review.parent / "blind.yaml").is_file():
        blind_gap_found = len(blind_differences)
        blind_gap_fixed = 0
        blind_gap_rebutted = 0
        blind_gap_open = blind_gap_found
    else:
        blind_gap_found = 0
        blind_gap_fixed = 0
        blind_gap_rebutted = 0
        blind_gap_open = 0

    mapper_model = str(meta.get("mapper_model", "unknown"))
    reviewer_model = str(review.get("reviewer_model", "unknown"))

    fixed_count = sum(
        1 for finding in findings if _finding_status(finding) == "resolved"
    )
    rebutted_count = sum(
        1
        for finding in findings
        if _finding_status(finding) == "rebuttal_accepted"
    )
    open_count = sum(1 for finding in findings if _finding_open(finding))
    rejected_rebuttal_count = sum(
        1
        for finding in findings
        if _finding_status(finding) == "rebuttal_rejected"
    )

    failed_criteria = [
        name for name, _body, result in criteria if result == "FAIL"
    ]
    gate_failed = overall != "PASS" or bool(failed_criteria)
    if not criteria and overall != "PASS":
        failed_criteria = ["gate evaluation"]
    if not failed_criteria and overall != "PASS":
        failed_criteria = ["gate"]

    model_conflict = _model_conflict(mapper_model, reviewer_model)
    zero_findings_and_blind_diff = (
        len(findings) == 0 and len(blind_differences) == 0
    )
    flags: list[str] = []
    if model_conflict:
        flags.append(f"mapper and reviewer {model_conflict}")
    if verdict_counts["false"]:
        flags.append(f"{verdict_counts['false']} false verdict(s)")
    if verdict_counts["unverifiable"]:
        flags.append(
            f"{verdict_counts['unverifiable']} unverifiable verdict(s)"
        )
    if open_count or rejected_rebuttal_count:
        detail = f"{open_count} open finding(s)"
        if rejected_rebuttal_count:
            detail += f" incl. {rejected_rebuttal_count} rejected rebuttal(s)"
        flags.append(detail)
    if known_notes:
        flags.append("unknowns.md is non-empty")
    if zero_findings_and_blind_diff:
        flags.append(
            "reviewer produced zero findings and zero blind-pass differences"
        )
    if weak_languages:
        flags.append(
            "scanner covered non-Python input ("
            + ", ".join(weak_languages)
            + ")"
        )

    if gate_failed:
        decision = "RETEST"
        reason = "gate failed on " + ", ".join(failed_criteria)
    elif flags:
        decision = "NEEDS HUMAN"
        reason = "gate passed but " + "; ".join(flags)
    else:
        decision = "PASS"
        reason = "gate passed and no human-review flags were raised"

    manual = _manual_items(
        findings,
        verdicts,
        architecture_items,
        arch_locations,
        surface_locations,
        [] if gap_findings else blind_differences,
    )
    shown = manual[:8]
    hidden_count = len(manual) - len(shown)

    if decision == "RETEST":
        next_step = "Fix the failed gate criteria, then re-run phase 1"
    elif decision == "NEEDS HUMAN":
        if model_conflict:
            if shown:
                next_step = (
                    "Re-run with a different reviewer, then read items "
                    f"1-{len(shown)} below by hand before phase 2"
                )
            else:
                next_step = "Re-run with a different reviewer before phase 2"
        elif shown:
            next_step = (
                f"Read items 1-{len(shown)} below by hand, then proceed to phase 2"
            )
        else:
            next_step = "Have a human review the flagged items before phase 2"
    elif shown:
        next_step = (
            f"Read items 1-{len(shown)} below, then proceed to phase 2"
        )
    else:
        next_step = "Proceed to phase 2"

    reviewer_sample = _sample_summary(args.sample)
    run_date = _run_date(state, meta)
    lines = [
        f"DECISION: {decision} — {reason}.",
        "",
        "## Next step",
        f"Next step: {next_step}",
        "",
        "## Read these by hand",
    ]
    if shown:
        for index, (item_id, location, why) in enumerate(shown, start=1):
            lines.append(f"{index}. {item_id} — {location} — {why}")
        if hidden_count:
            lines.append(
                f"- {hidden_count} more item(s) not listed; inspect workspace files."
            )
    else:
        lines.append("- None.")
    lines.extend(
        [
            "",
            "## Numbers",
            f"- Coverage: {coverage['mapped']} mapped / "
            f"{coverage['dismissed']} dismissed / "
            f"{coverage['unaccounted']} unaccounted "
            f"({coverage['surface_items']} surface items)",
            f"- Verdicts: {verdict_counts['true']} true / "
            f"{verdict_counts['false']} false / "
            f"{verdict_counts['unverifiable']} unverifiable",
            f"- Findings: {fixed_count} fixed / "
            f"{rebutted_count} rebutted / {open_count} open",
            "- Architecture files: "
            + ", ".join(
                f"{filename}: {counts.get(filename, 0)}"
                for filename in ARCH_COUNT_FILES
            ),
            "",
            "## Blind-pass gaps",
            f"- Found: {blind_gap_found}",
            f"- Fixed: {blind_gap_fixed}",
            f"- Rebutted: {blind_gap_rebutted}",
            f"- Open: {blind_gap_open}",
            "",
            "## Models",
            f"- Mapper: {mapper_model}",
            f"- Reviewer: {reviewer_model}",
            f"- Run date: {run_date}",
            "",
            "## Trust",
            "- Checked by scripts: architecture schema, anchors, references, "
            "accounting coverage, review shape, sample verdict completeness, "
            "and gate thresholds "
            f"(validator errors: {coverage['validator_errors']}, "
            f"unaccounted: {coverage['unaccounted']}, "
            f"failed criteria: {', '.join(failed_criteria) or 'none'}).",
            f"- Checked by the reviewer sample: {reviewer_sample} in "
            "review/sample.json, reviewed by the reviewer model; "
            "this is a sample, not a full re-read of the map.",
            "- Not checked at all: absence claims (including `(searched: ...)` "
            "clauses), recorded unknowns in unknowns.md, runtime behaviour or "
            "secret values, vulnerability or exploitability, and anything the "
            "scanner cannot see (dynamic code, external services, binary or "
            "skipped files).",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if not args.review.is_file():
        print(
            f"error: review file not found: {args.review}",
            file=sys.stderr,
        )
        return 1
    if not args.architecture.is_dir():
        print(
            f"error: architecture directory not found: {args.architecture}",
            file=sys.stderr,
        )
        return 1
    try:
        summary = build_summary(args)
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        print(f"error: cannot build summary: {exc}", file=sys.stderr)
        return 1
    try:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(summary, encoding="utf-8")
    except OSError as exc:
        print(f"error: cannot write {args.out}: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
