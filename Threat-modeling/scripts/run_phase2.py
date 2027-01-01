#!/usr/bin/env python3
"""Run the Phase 2 chunked analyst/check/blind/verify/fix pipeline.

The default adapter is OpenCode.  The fake adapter exists for tests and is
selected only when explicitly requested.  The DSH adapter code is parked and
unused.  Chunks that share components are combined up to the configured size
limit before the analyst runs; every entry point and sink stays covered.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import yaml
from jsonschema import Draft202012Validator

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from map_links import load_architecture
from model_adapter import (
    FakeModelAdapter,
    ModelAdapter,
    ModelAdapterError,
    ModelRateLimitError,
    ModelRequest,
    OpenCodeAdapter,
)

CHECK_THREATS = SCRIPT_DIR / "check_threats.py"
FIND_PATHS = SCRIPT_DIR / "find_paths.py"
DEFAULT_FAMILIES = ROOT / "config" / "model_families.local.yaml"
SCHEMAS = ROOT / "schemas"
PAYLOAD_FILES = {
    "threats": "threats.yaml",
    "scenarios": "scenarios.yaml",
    "coverage": "coverage.yaml",
    "map_problems": "map_problems.yaml",
}
PAYLOAD_IDS = {
    "threats": "id",
    "scenarios": "id",
    "coverage": "map_id",
    "map_problems": "id",
}

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2
EXIT_RATE_LIMIT = 3
EXIT_NEEDS_HUMAN = 4
EXIT_STALE = 5


def detect_running_harness() -> str | None:
    """Detect which tool is running this command, without any HARNESS=.

    Returns "dsh" when the DeepSeek Harness shell markers are present
    (DSH_SHELL / DSH_PROFILE), or None when unsure.  Callers must not guess:
    None means stop and say so.
    """
    if os.environ.get("DSH_SHELL") or os.environ.get("DSH_PROFILE") or os.environ.get("DSH_HOME"):
        return "dsh"
    return None


def default_adapter_for_harness(harness: str | None) -> str:
    """Adapter chosen by the detected harness; ``"fake"`` when unsure."""
    if harness == "dsh":
        return "dsh"
    return "fake"


class Phase2Error(RuntimeError):
    pass


class StaleProgress(Phase2Error):
    pass


class StopPipeline(RuntimeError):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code


def load_schema(filename: str) -> dict[str, Any]:
    path = SCHEMAS / filename
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise Phase2Error(f"schema is not a mapping: {path}")
    return document


def validate_findings(findings: Any, label: str) -> list[dict[str, Any]]:
    if not isinstance(findings, list):
        raise Phase2Error(f"{label}: reviewer findings must be a list")
    schema = load_schema("reviewer_findings.schema.yaml")
    validator = Draft202012Validator(schema)
    for problem in sorted(
        validator.iter_errors(findings), key=lambda error: list(error.absolute_path)
    ):
        location = ".".join(str(part) for part in problem.absolute_path) or "<root>"
        raise Phase2Error(
            f"{label}: reviewer findings schema violation at {location}: "
            f"{problem.message}"
        )
    return findings


def validate_finding_responses(
    findings: list[dict[str, Any]],
    responses: Any,
    label: str,
) -> list[dict[str, Any]]:
    """Validate responses and fail when any finding has no response."""
    if not isinstance(responses, list):
        raise Phase2Error(f"{label}: reviewer responses must be a list")
    schema = load_schema("reviewer_responses.schema.yaml")
    validator = Draft202012Validator(schema)
    for problem in sorted(
        validator.iter_errors(responses), key=lambda error: list(error.absolute_path)
    ):
        location = ".".join(str(part) for part in problem.absolute_path) or "<root>"
        raise Phase2Error(
            f"{label}: reviewer responses schema violation at {location}: "
            f"{problem.message}"
        )
    responded = {
        response.get("finding_id")
        for response in responses
        if isinstance(response, dict)
    }
    missing = [
        str(finding.get("id"))
        for finding in findings
        if isinstance(finding, dict) and finding.get("id") not in responded
    ]
    if missing:
        raise Phase2Error(
            f"{label}: reviewer finding(s) without response: " + ", ".join(missing)
        )
    return responses


@dataclass
class PipelineConfig:
    architecture_dir: Path
    target_repo: Path
    run_dir: Path
    candidate_paths: Path
    families_path: Path
    chunk_size: int
    analyst_model: str
    reviewer_model: str
    chain_model: str
    adapter: str = "opencode"
    opencode_command: str = "opencode"
    trial: bool = False
    trial_chunk: str | None = None
    review_trial: bool = False
    analyst_family_override: str | None = None
    reviewer_family_override: str | None = None
    chain_family_override: str | None = None


def combine_chunks(chunks: list[dict[str, Any]], max_size: int) -> list[dict[str, Any]]:
    """Combine small chunks that share components, up to the size limit.

    Chunks are merged when they share a start (entry point or unreachable
    sink group) or share a component, as long as the merged chunk does not
    exceed ``max_size`` path groups.  Every EP and SNK is still covered.
    """
    if max_size < 1:
        raise Phase2Error("chunk size must be a positive integer")

    # Union-find over chunk indices, joining chunks that share components.
    parent = list(range(len(chunks)))

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(left: int, right: int) -> None:
        left_root, right_root = find(left), find(right)
        if left_root != right_root:
            parent[right_root] = left_root

    owners: dict[str, list[int]] = defaultdict(list)
    for index, chunk in enumerate(chunks):
        for map_id in chunk.get("map_ids", []):
            owners[map_id].append(index)
    for indices in owners.values():
        if len(indices) > 1:
            first = indices[0]
            for other in indices[1:]:
                union(first, other)

    groups: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for index, chunk in enumerate(chunks):
        groups[find(index)].append(chunk)

    combined: list[dict[str, Any]] = []
    for group in groups.values():
        merged = _merge_group(group, max_size)
        combined.extend(merged)
    combined = _renumber_chunks(combined)

    input_entry_points = {
        item for chunk in chunks for item in chunk.get("entry_points", [])
    }
    input_sinks = {item for chunk in chunks for item in chunk.get("sink_ids", [])}
    combined_entry_points = {
        item for chunk in combined for item in chunk.get("entry_points", [])
    }
    combined_sinks = {
        item for chunk in combined for item in chunk.get("sink_ids", [])
    }
    if input_entry_points - combined_entry_points:
        raise Phase2Error(
            "combine_chunks dropped entry points: "
            + ", ".join(sorted(input_entry_points - combined_entry_points))
        )
    if input_sinks - combined_sinks:
        raise Phase2Error(
            "combine_chunks dropped sinks: "
            + ", ".join(sorted(input_sinks - combined_sinks))
        )
    for chunk in combined:
        if _chunk_size(chunk) > max_size:
            raise Phase2Error(
                f"combine_chunks produced oversized chunk {chunk.get('id')}: "
                f"size {_chunk_size(chunk)} > {max_size}"
            )
    return combined


def _chunk_size(chunk: dict[str, Any]) -> int:
    paths = chunk.get("paths") or []
    if paths:
        return len(paths)
    return len(chunk.get("sink_ids") or chunk.get("entry_points") or chunk.get("map_ids") or [])


def _merge_group(group: list[dict[str, Any]], max_size: int) -> list[dict[str, Any]]:
    """Merge one component-sharing group greedily into chunks <= max_size."""
    # Keep chunks of distinct start kinds separate so unreachable sink groups
    # stay their own context.
    by_kind: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for chunk in group:
        by_kind[chunk.get("start_kind", "entry_point")].append(chunk)

    result: list[dict[str, Any]] = []
    for kind_chunks in by_kind.values():
        # Large chunks stay standalone.
        small = [c for c in kind_chunks if _chunk_size(c) < max_size]
        large = [c for c in kind_chunks if _chunk_size(c) >= max_size]
        result.extend(large)

        # Greedily pack small chunks into bins up to max_size.
        current: dict[str, Any] | None = None
        for chunk in sorted(small, key=_chunk_size):
            if current is None:
                current = _copy_chunk(chunk)
                continue
            candidate = _merge_two(current, chunk)
            if _chunk_size(candidate) <= max_size:
                current = candidate
            else:
                result.append(current)
                current = _copy_chunk(chunk)
        if current is not None:
            result.append(current)
    return result


def _copy_chunk(chunk: dict[str, Any]) -> dict[str, Any]:
    return {
        "start": chunk.get("start"),
        "start_kind": chunk.get("start_kind", "entry_point"),
        "entry_points": list(chunk.get("entry_points", [])),
        "sink_ids": list(chunk.get("sink_ids", [])),
        "map_ids": list(chunk.get("map_ids", [])),
        "paths": list(chunk.get("paths", [])),
        "size": _chunk_size(chunk),
        "limit": chunk.get("limit"),
    }


def _merge_two(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    entry_points = list(left.get("entry_points", []))
    for item in right.get("entry_points", []):
        if item not in entry_points:
            entry_points.append(item)
    sink_ids = list(left.get("sink_ids", []))
    for item in right.get("sink_ids", []):
        if item not in sink_ids:
            sink_ids.append(item)
    map_ids = set(left.get("map_ids", [])) | set(right.get("map_ids", []))
    paths = list(left.get("paths", [])) + list(right.get("paths", []))
    merged = {
        "start": left.get("start") if left.get("start") is not None else right.get("start"),
        "start_kind": left.get("start_kind", right.get("start_kind", "entry_point")),
        "entry_points": entry_points,
        "sink_ids": sink_ids,
        "map_ids": sorted(map_ids),
        "paths": paths,
        "size": len(paths) if paths else len(sink_ids or entry_points or map_ids),
        "limit": left.get("limit", right.get("limit")),
    }
    return merged


def _renumber_chunks(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    for number, chunk in enumerate(chunks, start=1):
        chunk["id"] = f"CH-{number:02d}"
    return chunks


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
    except Exception:
        try:
            temp_path.unlink()
        except OSError:
            pass
        raise


def dump_yaml(document: Any) -> str:
    return yaml.safe_dump(
        document,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
        width=1000,
    )


def atomic_write_yaml(path: Path, document: Any) -> None:
    atomic_write_text(path, dump_yaml(document))


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


FENCED_YAML_PATTERN = re.compile(
    r"```[ \t]*(?:yaml|yml)[ \t]*\r?\n(.*?)```",
    flags=re.DOTALL | re.IGNORECASE,
)
NO_FENCED_YAML_ERROR = (
    "no fenced yaml block found; return the data in one fenced yaml block"
)


def extract_fenced_yaml(response: str) -> str:
    """Return the last fenced yaml block, or fail without guessing."""
    blocks = [
        match.group(1)
        for match in FENCED_YAML_PATTERN.finditer(response or "")
    ]
    if not blocks:
        raise Phase2Error(NO_FENCED_YAML_ERROR)
    block = blocks[-1].strip()
    if not block:
        raise Phase2Error(
            "empty fenced yaml block; return the data in one fenced yaml block"
        )
    return block


def parse_stage_yaml(response: str) -> Any:
    """Parse only the last fenced yaml block from a model response."""
    return yaml.safe_load(extract_fenced_yaml(response))


def validate_payload_schemas(payload: dict[str, Any], label: str) -> None:
    for key, filename in (
        ("threats", "threat.schema.yaml"),
        ("scenarios", "scenario.schema.yaml"),
        ("coverage", "coverage.schema.yaml"),
        ("map_problems", "map_problems.schema.yaml"),
    ):
        schema = load_schema(filename)
        if schema.get("type") == "array":
            validation_schema = schema
        else:
            validation_schema = {"type": "array", "items": schema}
        validator = Draft202012Validator(validation_schema)
        for problem in sorted(
            validator.iter_errors(payload.get(key, [])),
            key=lambda error: list(error.absolute_path),
        ):
            path = ".".join(str(part) for part in problem.absolute_path) or "<root>"
            raise Phase2Error(
                f"{label}: {key} schema violation at {path}: "
                f"{problem.message}"
            )


def hash_directory(path: Path) -> str:
    digest = hashlib.sha256()
    for item in sorted(path.rglob("*")):
        if not item.is_file():
            continue
        relative = item.relative_to(path).as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(item.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def git_head(target_repo: Path) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(target_repo), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def load_family_map(path: Path) -> dict[str, str]:
    document = load_yaml(path)
    if not isinstance(document, dict):
        raise Phase2Error(f"model families file is not a mapping: {path}")
    source = document.get("families", document)
    if not isinstance(source, dict):
        raise Phase2Error(f"model families file has no families mapping: {path}")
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
    if not families:
        raise Phase2Error(f"model families file is empty: {path}")
    return families


def model_family(model: str, families: dict[str, str], families_path: Path) -> str:
    lowered = model.strip().lower()
    matches = [
        (len(alias), alias, family)
        for alias, family in families.items()
        if alias and alias in lowered
    ]
    if not matches:
        raise Phase2Error(
            f"unknown model family for {model!r}; add a pattern to {families_path} "
            "or pass an explicit family override "
            "(--analyst-family/ANALYST_FAMILY=, --reviewer-family/REVIEWER_FAMILY=, "
            "--chain-family/CHAIN_FAMILY=); refusing to guess"
        )
    matches.sort(key=lambda item: (-item[0], item[1]))
    return matches[0][2]


def _adapter_kind(config: PipelineConfig, adapter: ModelAdapter) -> str:
    """Classify the adapter actually in use: ``fake`` or a real adapter kind.

    The adapter instance is authoritative (``FakeModelAdapter`` subclasses
    count as fake); for custom adapter objects the configured adapter name
    is the fallback.
    """
    if isinstance(adapter, FakeModelAdapter):
        return "fake"
    if isinstance(adapter, OpenCodeAdapter):
        return "opencode"
    configured = str(getattr(config, "adapter", "") or "").strip().lower()
    if configured:
        return configured
    name = type(adapter).__name__.lower()
    return "fake" if "fake" in name else (name or "unknown")


def _infer_legacy_adapter_kind(document: dict[str, Any]) -> str | None:
    """Infer the adapter kind of a progress file written before it was recorded."""
    models = [
        str(step["model"]).lower()
        for step in document.get("steps", []) or []
        if isinstance(step, dict) and step.get("model")
    ]
    if not models:
        return None
    if all(model.startswith("fake/") or model.startswith("fake-") for model in models):
        return "fake"
    if any(model.startswith("fake/") or model.startswith("fake-") for model in models):
        return "fake"
    return "opencode"


def resolve_model_family(
    model: str,
    override: str | None,
    families: dict[str, str],
    families_path: Path,
) -> str:
    """Family from detection; override only for unrecognised model ids.

    An explicit family override is applied only when the model id matches no
    pattern in the families file.  A recognised model id always uses its
    detected family, and the override is ignored.  Never guesses: an unknown
    model id without an override raises.
    """
    detected: str | None = None
    try:
        detected = model_family(model, families, families_path)
    except Phase2Error:
        detected = None
    if detected is not None:
        return detected
    if override is not None and override.strip():
        return override.strip().lower()
    raise Phase2Error(
        f"unknown model family for {model!r}; add a pattern to {families_path} "
        "or pass an explicit family override "
        "(--analyst-family/ANALYST_FAMILY=, --reviewer-family/REVIEWER_FAMILY=, "
        "--chain-family/CHAIN_FAMILY=); refusing to guess"
    )


def build_chunks(
    architecture: dict[str, list[dict[str, Any]]],
    candidate_document: dict[str, Any],
    max_size: int,
) -> list[dict[str, Any]]:
    if max_size < 1:
        raise Phase2Error("chunk size must be a positive integer")
    entry_point_ids = sorted(
        {
            item["id"]
            for item in architecture.get("entry_points.yaml", [])
            if isinstance(item.get("id"), str)
        }
    )
    data_store_ids = sorted(
        {
            item["id"]
            for item in architecture.get("components.yaml", [])
            if item.get("type") == "datastore" and isinstance(item.get("id"), str)
        }
    )
    sink_ids = {
        item["id"]
        for item in architecture.get("sinks.yaml", [])
        if isinstance(item.get("id"), str)
    }
    starts = [(value, "entry_point") for value in entry_point_ids] + [
        (value, "data_store") for value in data_store_ids
    ]
    groups_by_start: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for group in candidate_document.get("groups", []) or []:
        if not isinstance(group, dict):
            continue
        start = group.get("start")
        if not isinstance(start, str):
            continue
        if start not in {value for value, _ in starts}:
            raise Phase2Error(
                f"candidate_paths contains unknown start {start!r}"
            )
        groups_by_start[start].append(group)

    chunks: list[dict[str, Any]] = []

    def add_chunk(
        start: str | None,
        start_kind: str,
        groups: list[dict[str, Any]],
        entry_points: list[str],
        sinks: list[str],
        map_ids: set[str],
    ) -> None:
        chunks.append(
            {
                "start": start,
                "start_kind": start_kind,
                "entry_points": entry_points,
                "sink_ids": sinks,
                "map_ids": sorted(map_ids),
                "paths": groups,
                "size": len(groups) if groups else len(sinks),
                "limit": max_size,
            }
        )

    for start, start_kind in starts:
        all_groups = sorted(
            groups_by_start.get(start, []),
            key=lambda group: (
                str(group.get("end", "")),
                group.get("shortest", []),
            ),
        )
        entry_points = [start] if start_kind == "entry_point" else []
        if not all_groups:
            add_chunk(
                start,
                start_kind,
                [],
                entry_points,
                [],
                {start} if start else set(),
            )
            continue
        for index in range(0, len(all_groups), max_size):
            subset = all_groups[index : index + max_size]
            map_ids: set[str] = {start}
            sinks: set[str] = set()
            for group in subset:
                shortest = group.get("shortest")
                if isinstance(shortest, list):
                    map_ids.update(
                        value for value in shortest if isinstance(value, str)
                    )
                end = group.get("end")
                if isinstance(end, str):
                    map_ids.add(end)
                    if end in sink_ids:
                        sinks.add(end)
            add_chunk(
                start,
                start_kind,
                subset,
                entry_points,
                sorted(sinks),
                map_ids,
            )

    covered_sinks = {
        sink
        for chunk in chunks
        for sink in chunk.get("sink_ids", [])
    }
    unreachable_sinks = sorted(sink_ids - covered_sinks)
    for index in range(0, len(unreachable_sinks), max_size):
        subset = unreachable_sinks[index : index + max_size]
        add_chunk(
            None,
            "unreachable_sinks",
            [],
            [],
            subset,
            set(subset),
        )

    for number, chunk in enumerate(chunks, start=1):
        chunk["id"] = f"CH-{number:02d}"

    covered_sinks = {
        sink
        for chunk in chunks
        for sink in chunk.get("sink_ids", [])
    }
    covered_entry_points = {
        ep
        for chunk in chunks
        for ep in chunk.get("entry_points", [])
    }
    if set(entry_point_ids) - covered_entry_points:
        raise Phase2Error("not every entry point was placed in a chunk")
    if sink_ids - covered_sinks:
        raise Phase2Error("not every sink was placed in a chunk")
    return chunks


def evidence_candidates(
    architecture: dict[str, list[dict[str, Any]]],
    chunk: dict[str, Any],
) -> list[dict[str, Any]]:
    by_id: dict[str, dict[str, Any]] = {}
    for items in architecture.values():
        for item in items:
            item_id = item.get("id")
            if isinstance(item_id, str) and item_id not in by_id:
                by_id[item_id] = item
    evidence: list[dict[str, Any]] = []
    for map_id in chunk.get("map_ids", []):
        item = by_id.get(map_id)
        if not isinstance(item, dict):
            continue
        file_name = item.get("file")
        lines = item.get("lines")
        if (
            isinstance(file_name, str)
            and file_name
            and isinstance(lines, list)
            and len(lines) in {1, 2}
        ):
            entry = {"file": file_name, "lines": list(lines)}
            if entry not in evidence:
                evidence.append(entry)
    return evidence


def architecture_entries(
    architecture: dict[str, list[dict[str, Any]]],
    chunk: dict[str, Any],
) -> list[dict[str, Any]]:
    """Return the Phase 1 entries whose IDs are in the chunk."""
    map_ids = set(chunk.get("map_ids", []))
    entries: list[dict[str, Any]] = []
    for filename, items in architecture.items():
        for item in items:
            if isinstance(item, dict) and item.get("id") in map_ids:
                entry = {"file": filename}
                entry.update(item)
                entries.append(entry)
    return entries


def _ensure_candidate_paths(candidate_paths: Path, architecture_dir: Path) -> None:
    """Create candidate_paths.yaml when missing by running find_paths."""
    if candidate_paths.is_file():
        return
    try:
        subprocess.run(
            [
                sys.executable,
                str(FIND_PATHS),
                str(architecture_dir),
                str(candidate_paths.parent),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise Phase2Error(
            f"cannot create candidate_paths.yaml at {candidate_paths}: {exc}"
        ) from exc
    if not candidate_paths.is_file():
        raise Phase2Error(
            f"find_paths did not create {candidate_paths}"
        )


def blank_utils_hints(text: str) -> str:
    """Blank dvla's utils.py hint text while keeping every line number.


    The instructions box and the static database-schema hint are replaced with
    empty content; the number of lines is unchanged.
    """
    lines = text.splitlines(keepends=True)
    start = next(
        (
            index
            for index, line in enumerate(lines)
            if '<div class="instructions-box">' in line
        ),
        None,
    )
    if start is not None:
        open_index = next(
            (
                index
                for index in range(start, -1, -1)
                if '"""' in lines[index]
            ),
            None,
        )
        close_index = next(
            (
                index
                for index in range(start + 1, len(lines))
                if '"""' in lines[index]
            ),
            None,
        )
        if open_index is not None and close_index is not None:
            for index in range(open_index + 1, close_index):
                lines[index] = "\n" if lines[index].endswith("\n") else ""
    text = "".join(lines)
    return re.sub(
        r"(st\.sidebar\.info\()(['\"])[^\n]*?\2(\))",
        r"\1''\3",
        text,
    )


def _expected_overall(threat: dict[str, Any]) -> str | None:
    likelihood = threat.get("likelihood")
    impact = threat.get("impact")
    if not isinstance(likelihood, dict) or not isinstance(impact, dict):
        return None
    left = likelihood.get("level")
    right = impact.get("level")
    if left not in {"High", "Medium", "Low"} or right not in {"High", "Medium", "Low"}:
        return None
    levels = {left, right}
    if "High" in levels and "Low" not in levels:
        return "High"
    if levels == {"Medium"} or levels == {"High", "Low"}:
        return "Medium"
    return "Low"


def write_chunk_payload(chunk_dir: Path, payload: dict[str, Any]) -> None:
    mapping = {
        "threats": "threats.yaml",
        "scenarios": "scenarios.yaml",
        "coverage": "coverage.yaml",
        "map_problems": "map_problems.yaml",
    }
    for key, filename in mapping.items():
        value = payload.get(key)
        if not isinstance(value, list):
            raise Phase2Error(f"chunk payload {key!r} must be a list")
        atomic_write_yaml(chunk_dir / filename, value)


def read_chunk_payload(chunk_dir: Path) -> dict[str, Any]:
    return {
        "threats": load_yaml(chunk_dir / "threats.yaml"),
        "scenarios": load_yaml(chunk_dir / "scenarios.yaml"),
        "coverage": load_yaml(chunk_dir / "coverage.yaml"),
        "map_problems": load_yaml(chunk_dir / "map_problems.yaml"),
    }


def merge_coverage(payloads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    coverage_by_map: dict[str, dict[str, Any]] = {}
    for payload in payloads:
        for row in payload.get("coverage", []) or []:
            if not isinstance(row, dict):
                continue
            map_id = row.get("map_id")
            if not isinstance(map_id, str):
                continue
            existing = coverage_by_map.get(map_id)
            if existing is None:
                coverage_by_map[map_id] = dict(row)
                continue
            if isinstance(row.get("threat_ids"), list):
                if not isinstance(existing.get("threat_ids"), list):
                    existing.pop("no_threat_reason", None)
                    existing["threat_ids"] = []
                for threat_id in row["threat_ids"]:
                    if threat_id not in existing["threat_ids"]:
                        existing["threat_ids"].append(threat_id)
            elif (
                not isinstance(existing.get("threat_ids"), list)
                and "no_threat_reason" not in existing
            ):
                existing["no_threat_reason"] = row.get("no_threat_reason")
    return [coverage_by_map[map_id] for map_id in sorted(coverage_by_map)]


class Phase2Runner:
    def __init__(self, config: PipelineConfig, adapter: ModelAdapter) -> None:
        self.config = config
        self.adapter = adapter
        self.adapter_kind = _adapter_kind(config, adapter)
        self.run_dir = config.run_dir
        self.progress_path = self.run_dir / "progress.yaml"
        self.arch_errors: list[str] = []
        self.architecture = load_architecture(
            config.architecture_dir, self.arch_errors.append
        )
        if self.arch_errors:
            raise Phase2Error("; ".join(self.arch_errors))
        self.meta = load_yaml(config.architecture_dir / "meta.yaml")
        if not isinstance(self.meta, dict):
            raise Phase2Error("meta.yaml is not a mapping")
        commit = self.meta.get("commit_or_hash")
        if not isinstance(commit, str) or not commit.strip():
            raise Phase2Error("meta.yaml has no commit_or_hash")
        self.commit = commit.strip()
        _ensure_candidate_paths(config.candidate_paths, config.architecture_dir)
        self.snapshot = {
            "architecture_hash": hash_directory(config.architecture_dir),
            "commit_or_hash": self.commit,
            "target_head": git_head(config.target_repo),
            "candidate_paths_hash": hashlib.sha256(
                config.candidate_paths.read_bytes()
            ).hexdigest(),
        }
        self.families = load_family_map(config.families_path)
        self.analyst_family = resolve_model_family(
            config.analyst_model,
            config.analyst_family_override,
            self.families,
            config.families_path,
        )
        self.reviewer_family = resolve_model_family(
            config.reviewer_model,
            config.reviewer_family_override,
            self.families,
            config.families_path,
        )
        if config.chain_model == config.analyst_model:
            self.chain_family = self.analyst_family
        else:
            self.chain_family = resolve_model_family(
                config.chain_model,
                config.chain_family_override,
                self.families,
                config.families_path,
            )
        _ensure_candidate_paths(config.candidate_paths, config.architecture_dir)
        self.candidate_document = load_yaml(config.candidate_paths)
        if not isinstance(self.candidate_document, dict):
            raise Phase2Error("candidate_paths.yaml is not a mapping")
        self.chunks = combine_chunks(
            build_chunks(
                self.architecture, self.candidate_document, config.chunk_size
            ),
            config.chunk_size,
        )
        if config.trial or config.review_trial:
            if config.trial_chunk:
                selected = [
                    chunk
                    for chunk in self.chunks
                    if chunk["id"] == config.trial_chunk
                ]
                if not selected:
                    raise Phase2Error(
                        f"unknown trial chunk {config.trial_chunk!r}"
                    )
                self.chunks = selected
            else:
                self.chunks = self.chunks[:1]
        self.chunk_by_id = {chunk["id"]: chunk for chunk in self.chunks}
        self.progress = self._load_or_create_progress()
        self._write_chunks()

    def _load_or_create_progress(self) -> dict[str, Any]:
        if self.progress_path.is_file():
            document = load_yaml(self.progress_path)
            if not isinstance(document, dict):
                raise Phase2Error(f"progress file is not a mapping: {self.progress_path}")
            recorded_kind = document.get("adapter")
            if recorded_kind is None:
                recorded_kind = _infer_legacy_adapter_kind(document)
                if recorded_kind is not None:
                    document["adapter"] = recorded_kind
            if (
                isinstance(recorded_kind, str)
                and recorded_kind.strip().lower() == "fake"
                and self.adapter_kind != "fake"
            ):
                raise Phase2Error(
                    f"run folder {self.run_dir} was made with the fake adapter; "
                    f"refusing to resume it with a real run ({self.adapter_kind}); "
                    "start a fresh run folder instead"
                )
            stored = document.get("input", {})
            changed = []
            if not isinstance(stored, dict):
                changed.append("input")
            else:
                for key in ("architecture_hash", "commit_or_hash", "target_head"):
                    if stored.get(key) != self.snapshot.get(key):
                        changed.append(key)
            if changed:
                document["status"] = "stale"
                document["stale"] = True
                document["stale_reason"] = (
                    "map or repo commit changed: " + ", ".join(changed)
                )
                atomic_write_yaml(self.progress_path, document)
                raise StaleProgress(document["stale_reason"])
            if document.get("stale"):
                document["stale"] = False
                document.pop("stale_reason", None)
                if document.get("status") == "stale":
                    document["status"] = "running"
            document.setdefault("steps", [])
            document.setdefault("chunks", {})
            document.setdefault("adapter", self.adapter_kind)
            return document
        document = {
            "version": 1,
            "status": "running",
            "stale": False,
            "started_at": now(),
            "updated_at": now(),
            "input": self.snapshot,
            "adapter": self.adapter_kind,
            "model_families_file": str(self.config.families_path),
            "chunks": {},
            "steps": [],
        }
        self.run_dir.mkdir(parents=True, exist_ok=True)
        atomic_write_yaml(self.progress_path, document)
        return document

    def _write_chunks(self) -> None:
        document = {
            "architecture": str(self.config.architecture_dir),
            "candidate_paths": str(self.config.candidate_paths),
            "chunk_size": self.config.chunk_size,
            "chunks": self.chunks,
        }
        atomic_write_yaml(self.run_dir / "chunks.yaml", document)
        for chunk in self.chunks:
            chunk_dir = self.run_dir / "chunks" / chunk["id"]
            chunk_dir.mkdir(parents=True, exist_ok=True)
            atomic_write_yaml(chunk_dir / "chunk.yaml", chunk)
            self.progress.get("chunks", {}).setdefault(
                chunk["id"], {"status": "pending"}
            )
        self.save_progress()

    def save_progress(self) -> None:
        self.progress["updated_at"] = now()
        atomic_write_yaml(self.progress_path, self.progress)

    def _set_overall(self, status: str, reason: str | None = None) -> None:
        self.progress["status"] = status
        if reason:
            self.progress["status_reason"] = reason
        else:
            self.progress.pop("status_reason", None)
        self.save_progress()

    def _find_step(self, step_id: str) -> dict[str, Any] | None:
        for step in self.progress.get("steps", []):
            if isinstance(step, dict) and step.get("id") == step_id:
                return step
        return None

    def _step_done(self, step_id: str, outputs: list[str]) -> bool:
        step = self._find_step(step_id)
        if not step or step.get("status") != "done":
            return False
        recorded = step.get("outputs")
        if not isinstance(recorded, list):
            return False
        if set(outputs) - set(recorded):
            return False
        return all((self.run_dir / output).is_file() for output in outputs)

    def _mark_step(
        self,
        step_id: str,
        *,
        stage: str,
        role: str,
        model: str | None,
        family: str | None,
        status: str,
        chunk_id: str | None = None,
        outputs: list[str] | None = None,
        error: str | None = None,
    ) -> dict[str, Any]:
        step = self._find_step(step_id)
        if step is None:
            step = {"id": step_id}
            self.progress.setdefault("steps", []).append(step)
        step.update(
            {
                "stage": stage,
                "role": role,
                "model": model,
                "family": family,
                "status": status,
            }
        )
        if chunk_id is not None:
            step["chunk"] = chunk_id
        if outputs is not None:
            step["outputs"] = outputs
        if error:
            step["error"] = error
        else:
            step.pop("error", None)
        if status == "running":
            step["started_at"] = now()
        if status in {"done", "failed", "rate_limited"}:
            step["finished_at"] = now()
        self.save_progress()
        return step

    def _handle_model_error(
        self,
        step_id: str,
        stage: str,
        role: str,
        model: str,
        family: str,
        chunk_id: str | None,
        outputs: list[str],
        exc: Exception,
    ) -> None:
        status = "rate_limited" if isinstance(exc, ModelRateLimitError) else "failed"
        self._mark_step(
            step_id,
            stage=stage,
            role=role,
            model=model,
            family=family,
            status=status,
            chunk_id=chunk_id,
            outputs=outputs,
            error=str(exc),
        )
        self._set_overall(status, str(exc))
        code = EXIT_RATE_LIMIT if status == "rate_limited" else EXIT_FAILED
        raise StopPipeline(code, str(exc))

    def _run_model_step(
        self,
        step_id: str,
        stage: str,
        role: str,
        model: str,
        family: str,
        chunk_id: str | None,
        outputs: list[str],
        context: dict[str, Any],
        parse: Callable[[str], Any],
        load_artifact: Callable[[], Any],
        cwd: Path | None = None,
    ) -> Any:
        if self._step_done(step_id, outputs):
            return load_artifact()
        self._mark_step(
            step_id,
            stage=stage,
            role=role,
            model=model,
            family=family,
            status="running",
            chunk_id=chunk_id,
            outputs=outputs,
        )
        # Output from ANY model step may be re-tried up to 2 times (3 attempts
        # total) when it cannot be parsed or validated. Each retry sends the
        # exact errors back to the model so it can correct its output.
        max_attempts = 3
        needs_human_on_failure = stage == "analyst"
        context = dict(context)
        last_errors: list[str] = []
        for attempt in range(1, max_attempts + 1):
            prompt = self._stage_prompt(stage, chunk_id, context)
            if last_errors:
                prompt += (
                    "\n\nPrevious attempts failed with these exact errors:\n"
                    + "\n".join(f"{index}. {error}" for index, error in enumerate(last_errors, start=1))
                    + "\nFix the output and return only the requested YAML mapping."
                )
            request = ModelRequest(
                stage=stage,
                model=model,
                prompt=prompt,
                context=context,
                cwd=cwd,
            )
            try:
                response = self.adapter.generate(request)
            except Exception as exc:
                self._handle_model_error(
                    step_id, stage, role, model, family, chunk_id, outputs, exc
                )
                raise AssertionError("unreachable")
            try:
                result = parse(response)
            except Exception as exc:
                error_message = f"cannot parse/write stage output: {exc}"
                last_errors.append(error_message)
                if attempt == max_attempts:
                    self._mark_step(
                        step_id,
                        stage=stage,
                        role=role,
                        model=model,
                        family=family,
                        status="failed",
                        chunk_id=chunk_id,
                        outputs=outputs,
                        error="; ".join(last_errors),
                    )
                    if needs_human_on_failure:
                        self._set_overall("needs_human", "; ".join(last_errors))
                        code = EXIT_NEEDS_HUMAN
                    else:
                        self._set_overall("failed", "; ".join(last_errors))
                        code = EXIT_FAILED
                    raise StopPipeline(code, f"{stage}: " + "; ".join(last_errors)) from exc
                context["last_errors"] = list(last_errors)
                continue
            self._mark_step(
                step_id,
                stage=stage,
                role=role,
                model=model,
                family=family,
                status="done",
                chunk_id=chunk_id,
                outputs=outputs,
            )
            return result
        raise AssertionError("unreachable")

    def _stage_prompt(
        self,
        stage: str,
        chunk_id: str | None,
        context: dict[str, Any],
    ) -> str:
        lines = [
            f"Phase 2 stage {stage} for chunk {chunk_id or 'all-chunks'}.",
            "Return the data for this stage in exactly one fenced ```yaml code "
            "block (```yaml ... ```). The runner parses only that block, "
            "taking the last one if several are present; prose outside it is "
            "ignored.",
        ]
        if stage in {"analyst", "fix"}:
            lines.append(
                "Load the ground-rules and stride skills before working."
            )
            lines.append(
                "Print only one fenced ```yaml block with the YAML mapping "
                "described in agents/analyst.md to stdout; do not write "
                "output files."
            )
        if stage == "blind":
            lines.append(
                "Load the ground-rules and blind-pass skills before working."
            )
            lines.append(
                "Load the ai-threats skill for OWASP LLM and agentic threats."
            )
            lines.append(
                "Load the reviewer agent instructions from "
                ".opencode/agents/reviewer.md in the current workspace "
                "directory; do not read outside this workspace."
            )
            lines.append(
                "Print only one fenced ```yaml block with the YAML findings "
                "mapping described in agents/reviewer.md to stdout; do not "
                "write output files."
            )
        if stage == "verify":
            lines.append(
                "Load the ground-rules and verification skills before working."
            )
            lines.append(
                "Load the ai-threats skill for OWASP LLM and agentic threats."
            )
            lines.append(
                "Print only one fenced ```yaml block with the YAML findings "
                "mapping described in agents/reviewer.md to stdout; do not "
                "edit analyst files or write output files."
            )
        if stage == "recheck":
            lines.append(
                "Load the ground-rules and verification skills before working."
            )
            lines.append(
                "Print only one fenced ```yaml block with the YAML review "
                "mapping with a verdict to stdout; do not edit analyst files "
                "or write output files. "
                f"Recheck findings for chunk {chunk_id}."
            )
        if context.get("trial"):
            lines.append(
                "The Phase 1 entries for this chunk are provided inline as "
                "map_entries; do not read outside the project."
            )
        lines.append("")
        lines.append("Context (YAML):")
        lines.append(dump_yaml(context))
        return "\n".join(lines)

    def _chunk_dir(self, chunk_id: str) -> Path:
        return self.run_dir / "chunks" / chunk_id

    def _payload_parser(self, chunk_dir: Path) -> Callable[[str], Any]:
        def parse(response: str) -> Any:
            payload = parse_stage_yaml(response)
            if not isinstance(payload, dict):
                raise Phase2Error("model payload is not a mapping")
            for key in ("threats", "scenarios", "coverage", "map_problems"):
                if not isinstance(payload.get(key), list):
                    raise Phase2Error(f"model payload {key!r} must be a list")
            validate_payload_schemas(payload, "model payload")
            write_chunk_payload(chunk_dir, payload)
            return payload

        return parse

    def _review_parser(self, path: Path) -> Callable[[str], Any]:
        def parse(response: str) -> Any:
            review = parse_stage_yaml(response)
            if not isinstance(review, dict):
                raise Phase2Error("review output is not a mapping")
            if review.get("verdict") not in {"pass", "issues"}:
                raise Phase2Error("review verdict must be pass or issues")
            atomic_write_yaml(path, review)
            return review

        return parse

    def _findings_parser(self, path: Path, label: str) -> Callable[[str], Any]:
        """Parse a reviewer step into a findings list.

        The model may return either a bare findings list or a mapping with a
        "findings" list (and an optional verdict).  Findings are validated
        against the reviewer_findings schema and stored as a list.
        """

        def parse(response: str) -> Any:
            document = parse_stage_yaml(response)
            if isinstance(document, dict):
                findings = document.get("findings", [])
                verdict = document.get("verdict")
                if verdict is not None and verdict not in {"pass", "issues"}:
                    raise Phase2Error(f"{label} verdict must be pass or issues")
                if not findings and verdict == "issues":
                    raise Phase2Error(
                        f"{label} verdict is issues but no findings were returned"
                    )
            elif isinstance(document, list):
                findings = document
            else:
                raise Phase2Error(f"{label} output is not a list or mapping")
            findings = validate_findings(findings, label)
            atomic_write_yaml(path, findings)
            return {
                "findings": findings,
                "verdict": "issues" if findings else "pass",
            }

        return parse

    def _fix_parser(
        self,
        payload_dir: Path,
        responses_path: Path,
        findings: list[dict[str, Any]],
        label: str,
    ) -> Callable[[str], Any]:
        """Parse a fix step: payload plus a response for every finding."""

        def parse(response: str) -> Any:
            payload = parse_stage_yaml(response)
            if not isinstance(payload, dict):
                raise Phase2Error(f"{label}: fix payload is not a mapping")
            for key in ("threats", "scenarios", "coverage", "map_problems"):
                if not isinstance(payload.get(key), list):
                    raise Phase2Error(
                        f"{label}: fix payload {key!r} must be a list"
                    )
            validate_payload_schemas(payload, label)
            responses = payload.get("responses", [])
            validate_finding_responses(findings, responses, label)
            write_chunk_payload(payload_dir, payload)
            atomic_write_yaml(responses_path, responses)
            return {**payload, "responses": responses}

        return parse

    def _run_check_command(self, chunk: dict[str, Any] | None) -> dict[str, Any]:
        if chunk is None:
            command = [
                sys.executable,
                str(CHECK_THREATS),
                str(self.config.architecture_dir),
                str(self.config.target_repo),
                str(self.run_dir),
            ]
        else:
            chunk_dir = self._chunk_dir(chunk["id"])
            command = [
                sys.executable,
                str(CHECK_THREATS),
                str(self.config.architecture_dir),
                str(self.config.target_repo),
                str(chunk_dir),
                "--chunk",
                str(chunk_dir / "chunk.yaml"),
            ]
        try:
            result = subprocess.run(
                command, capture_output=True, text=True, check=False
            )
        except OSError as exc:
            raise Phase2Error(f"cannot run check_threats: {exc}") from exc
        errors = [
            line
            for line in ((result.stderr or "") + "\n" + (result.stdout or "")).splitlines()
            if line.strip()
        ]
        return {
            "pass": result.returncode == 0,
            "returncode": result.returncode,
            "errors": errors,
        }

    def _run_check_step(self, chunk: dict[str, Any]) -> dict[str, Any]:
        step_id = f"{chunk['id']}:check"
        outputs = [f"chunks/{chunk['id']}/check.yaml"]
        check_path = self.run_dir / outputs[0]
        if self._step_done(step_id, outputs):
            result = load_yaml(check_path)
            return result if isinstance(result, dict) else {"pass": False}
        self._mark_step(
            step_id,
            stage="check",
            role="checker",
            model=None,
            family=None,
            status="running",
            chunk_id=chunk["id"],
            outputs=outputs,
        )
        result = self._run_check_command(chunk)
        atomic_write_yaml(check_path, result)
        self._mark_step(
            step_id,
            stage="check",
            role="checker",
            model=None,
            family=None,
            status="done",
            chunk_id=chunk["id"],
            outputs=outputs,
        )
        return result

    def _run_recheck_step(
        self,
        chunk: dict[str, Any],
        round_number: int,
        check_result: dict[str, Any],
        review_result: dict[str, Any],
    ) -> dict[str, Any]:
        step_id = f"{chunk['id']}:recheck:{round_number}"
        outputs = [f"chunks/{chunk['id']}/recheck-{round_number}.yaml"]
        path = self.run_dir / outputs[0]
        if self._step_done(step_id, outputs):
            result = load_yaml(path)
            return result if isinstance(result, dict) else {"check": {"pass": False}, "review": {"verdict": "issues"}}

        deterministic_check = self._run_check_command(chunk)
        context = {
            "chunk": chunk,
            "payload": read_chunk_payload(self._chunk_dir(chunk["id"])),
            "check": deterministic_check,
            "previous_check": check_result,
            "review": review_result,
        }

        def parse(response: str) -> Any:
            review = parse_stage_yaml(response)
            if not isinstance(review, dict):
                raise Phase2Error("recheck output is not a mapping")
            if review.get("verdict") not in {"pass", "issues"}:
                raise Phase2Error("recheck verdict must be pass or issues")
            result = {"check": deterministic_check, "review": review}
            atomic_write_yaml(path, result)
            return result

        return self._run_model_step(
            step_id,
            "recheck",
            "reviewer",
            self.config.reviewer_model,
            self.reviewer_family,
            chunk["id"],
            outputs,
            context,
            parse,
            lambda: load_yaml(path)
            or {"check": {"pass": False}, "review": {"verdict": "issues"}},
        )

    @staticmethod
    def _is_within(path: Path, parent: Path) -> bool:
        try:
            path.resolve().relative_to(parent.resolve())
            return True
        except ValueError:
            return False

    def _blind_workspace_base(self, chunk_id: str) -> Path:
        """Create a temporary directory outside the project."""
        project = ROOT.resolve()
        candidates = [Path(tempfile.gettempdir()), Path("/tmp")]
        for parent in candidates:
            try:
                parent.mkdir(parents=True, exist_ok=True)
                path = Path(
                    tempfile.mkdtemp(
                        prefix=f"phase2-blind-{chunk_id}-", dir=str(parent)
                    )
                )
            except OSError:
                continue
            if self._is_within(path, project) or self._is_within(
                path, self.config.target_repo
            ):
                shutil.rmtree(path, ignore_errors=True)
                continue
            return path
        raise Phase2Error(
            "cannot create blind workspace outside the project; check TMPDIR"
        )

    def _extract_repo_at_commit(self, destination: Path) -> None:
        repository = self.config.target_repo
        resolved = subprocess.run(
            [
                "git",
                "-C",
                str(repository),
                "rev-parse",
                "--verify",
                f"{self.commit}^{{commit}}",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if resolved.returncode != 0:
            raise Phase2Error(
                f"cannot resolve pinned commit {self.commit!r} in {repository}"
            )
        commit = resolved.stdout.strip()
        archive = subprocess.run(
            ["git", "-C", str(repository), "archive", "--format=tar", commit],
            capture_output=True,
            check=False,
        )
        if archive.returncode != 0:
            raise Phase2Error(
                f"cannot export repo at commit {commit}: "
                f"{archive.stderr.decode('utf-8', 'replace').strip()}"
            )
        destination.mkdir(parents=True, exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as bundle:
            try:
                bundle.extractall(destination, filter="data")
            except TypeError:
                bundle.extractall(destination)

    def _copy_reviewer_resources(self, destination: Path) -> None:
        source = ROOT / "resources"
        if not source.is_dir():
            raise Phase2Error(f"reviewer resources directory not found: {source}")

        def link_or_copy(src: str, dst: str) -> Any:
            try:
                os.link(src, dst)
            except OSError:
                shutil.copy2(src, dst)

        shutil.copytree(source, destination, copy_function=link_or_copy)

    def _sanitize_repo_copy(self, destination: Path) -> None:
        """Remove README.md and blank hint text in an extracted repo copy."""
        readme = destination / "README.md"
        if readme.exists():
            readme.unlink()
        utils = destination / "utils.py"
        if utils.exists():
            utils.write_text(
                blank_utils_hints(utils.read_text(encoding="utf-8")),
                encoding="utf-8",
            )

    def _reviewer_repo(self) -> Path:
        """Return the shared sanitized repo copy inside the run folder.

        Analyst and reviewer steps are given this copy (at the pinned
        commit, no README, hint text blanked) instead of the original
        target repo, which is outside their allowed read scope.
        """
        cached = getattr(self, "_reviewer_repo_path", None)
        if cached is not None and cached.is_dir():
            return cached
        destination = self.run_dir / "reviewer-repo"
        if not self._is_within(destination, self.run_dir):
            raise Phase2Error(
                f"reviewer repo copy escapes the run folder: {destination}"
            )
        if self._is_within(
            destination, self.config.target_repo
        ) or self._is_within(self.config.target_repo, destination):
            raise Phase2Error(
                "reviewer repo copy must not overlap the original target repo"
            )
        if not destination.exists():
            self._extract_repo_at_commit(destination)
            self._sanitize_repo_copy(destination)
        self._reviewer_repo_path = destination
        return destination

    def _copy_reviewer_setup(self, workspace: Path) -> None:
        """Copy reviewer agent/skill setups into the blind workspace.

        The blind step runs with the workspace as its working directory,
        outside this project, so the OpenCode and DeepSeek setups are
        copied (not linked) under ``.opencode/`` and ``.dsh/`` there.
        """
        copies = [
            ("agents/reviewer.md", ".opencode/agents/reviewer.md"),
            ("skills/ground-rules/SKILL.md", ".opencode/skills/ground-rules/SKILL.md"),
            ("skills/blind-pass/SKILL.md", ".opencode/skills/blind-pass/SKILL.md"),
            ("skills/verification/SKILL.md", ".opencode/skills/verification/SKILL.md"),
            ("skills/stride/SKILL.md", ".opencode/skills/stride/SKILL.md"),
            ("skills/ai-threats/SKILL.md", ".opencode/skills/ai-threats/SKILL.md"),
            ("skills/attack-chains/SKILL.md", ".opencode/skills/attack-chains/SKILL.md"),
            ("skills/rating/SKILL.md", ".opencode/skills/rating/SKILL.md"),
            ("skills/scenarios/SKILL.md", ".opencode/skills/scenarios/SKILL.md"),
            ("skills/ground-rules/SKILL.md", ".dsh/skills/ground-rules/SKILL.md"),
            ("skills/blind-pass/SKILL.md", ".dsh/skills/blind-pass/SKILL.md"),
            ("skills/verification/SKILL.md", ".dsh/skills/verification/SKILL.md"),
            ("skills/stride/SKILL.md", ".dsh/skills/stride/SKILL.md"),
            ("skills/ai-threats/SKILL.md", ".dsh/skills/ai-threats/SKILL.md"),
            ("skills/attack-chains/SKILL.md", ".dsh/skills/attack-chains/SKILL.md"),
            ("skills/rating/SKILL.md", ".dsh/skills/rating/SKILL.md"),
            ("skills/scenarios/SKILL.md", ".dsh/skills/scenarios/SKILL.md"),
        ]
        for source_rel, dest_rel in copies:
            source = ROOT / source_rel
            if not source.is_file():
                raise Phase2Error(f"reviewer setup file not found: {source}")
            destination = workspace / dest_rel
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        thin = workspace / ".dsh" / "skills" / "reviewer" / "SKILL.md"
        thin.parent.mkdir(parents=True, exist_ok=True)
        thin.write_text(
            "---\n"
            "name: reviewer\n"
            "description: Load the shared Phase 2 reviewer agent instructions "
            "from .opencode/agents/reviewer.md.\n"
            "---\n\n"
            "Read `.opencode/agents/reviewer.md` and follow it. That file is "
            "the single source for the reviewer role.\n",
            encoding="utf-8",
        )

    def _create_blind_workspace(self, chunk: dict[str, Any]) -> Path:
        workspace = self._blind_workspace_base(chunk["id"])
        try:
            atomic_write_yaml(workspace / "chunk.yaml", chunk)
            self._extract_repo_at_commit(workspace / "repo")
            self._sanitize_repo_copy(workspace / "repo")
            self._copy_reviewer_resources(workspace / "resources")
            self._copy_reviewer_setup(workspace)
        except Exception:
            shutil.rmtree(workspace, ignore_errors=True)
            raise
        return workspace

    def _blind_findings_path(self, chunk_id: str) -> Path:
        return self.run_dir / "blind" / chunk_id / "reviewer_findings.yaml"

    def _load_blind_findings(self, chunk_id: str) -> list[dict[str, Any]]:
        path = self._blind_findings_path(chunk_id)
        if not path.is_file():
            raise Phase2Error(
                f"blind findings not found for chunk {chunk_id}: {path}"
            )
        document = load_yaml(path)
        if not isinstance(document, list):
            raise Phase2Error(f"blind findings are not a list: {path}")
        return validate_findings(document, f"{chunk_id}:blind")

    def _run_blind_pass(self, chunk: dict[str, Any]) -> list[dict[str, Any]]:
        chunk_id = chunk["id"]
        step_id = f"{chunk_id}:blind"
        output_rel = f"blind/{chunk_id}/reviewer_findings.yaml"
        output_path = self.run_dir / output_rel
        if self._step_done(step_id, [output_rel]):
            findings = validate_findings(
                load_yaml(output_path) or [], step_id
            )
            chunk_progress = self.progress.setdefault("chunks", {}).setdefault(
                chunk_id, {"status": "pending"}
            )
            chunk_progress["blind_findings"] = findings
            return findings

        workspace = self._create_blind_workspace(chunk)
        try:
            workspace_file = workspace / "reviewer_findings.yaml"
            unknowns_path = self.config.architecture_dir / "unknowns.md"
            unknowns = (
                unknowns_path.read_text(encoding="utf-8")
                if unknowns_path.is_file()
                else "not recorded"
            )
            context = {
                "chunk": chunk,
                "map_entries": architecture_entries(self.architecture, chunk),
                "unknowns": unknowns,
                "work_dir": str(workspace),
                "target_repo": str(workspace / "repo"),
                "resources": str(workspace / "resources"),
                "commit_or_hash": self.commit,
            }
            result = self._run_model_step(
                step_id,
                "blind",
                "reviewer",
                self.config.reviewer_model,
                self.reviewer_family,
                chunk_id,
                [str(workspace_file)],
                context,
                self._findings_parser(workspace_file, step_id),
                lambda: {
                    "findings": load_yaml(workspace_file) or [],
                    "verdict": "issues"
                    if (load_yaml(workspace_file) or [])
                    else "pass",
                },
                cwd=workspace,
            )
            findings = validate_findings(result.get("findings", []), step_id)
            # Copy only the findings back into the project run folder.
            atomic_write_yaml(output_path, findings)
            self._mark_step(
                step_id,
                stage="blind",
                role="reviewer",
                model=self.config.reviewer_model,
                family=self.reviewer_family,
                status="done",
                chunk_id=chunk_id,
                outputs=[output_rel],
            )
            chunk_progress = self.progress.setdefault("chunks", {}).setdefault(
                chunk_id, {"status": "pending"}
            )
            chunk_progress["blind_findings"] = findings
            self.save_progress()
            return findings
        finally:
            shutil.rmtree(workspace, ignore_errors=True)

    def _run_chunk(self, chunk: dict[str, Any]) -> None:
        chunk_id = chunk["id"]
        chunk_progress = self.progress.setdefault("chunks", {}).setdefault(
            chunk_id, {"status": "pending"}
        )
        if chunk_progress.get("status") == "done":
            return
        if chunk_progress.get("status") == "needs_human":
            reason = f"chunk {chunk_id} is marked NEEDS HUMAN"
            self._set_overall("needs_human", reason)
            raise StopPipeline(EXIT_NEEDS_HUMAN, reason)
        chunk_dir = self._chunk_dir(chunk_id)
        payload_outputs = [
            f"chunks/{chunk_id}/threats.yaml",
            f"chunks/{chunk_id}/scenarios.yaml",
            f"chunks/{chunk_id}/coverage.yaml",
            f"chunks/{chunk_id}/map_problems.yaml",
        ]
        base_context = {
            "chunk": chunk,
            "threat_id": f"THR-{int(chunk_id.split('-')[1]):02d}",
            "scenario_id": f"SCN-{int(chunk_id.split('-')[1]):02d}",
            "evidence": evidence_candidates(self.architecture, chunk),
            # Sanitized copy at the pinned commit inside the run folder:
            # the analyst/fix agents may read inside the project, but not
            # the original target repo outside it.
            "target_repo": str(self._reviewer_repo()),
            "commit_or_hash": self.commit,
        }

        analyst_step_id = f"{chunk_id}:analyst"
        self._run_model_step(
            analyst_step_id,
            "analyst",
            "analyst",
            self.config.analyst_model,
            self.analyst_family,
            chunk_id,
            payload_outputs,
            base_context,
            self._payload_parser(chunk_dir),
            lambda: None,
        )
        analyst_step = self._find_step(analyst_step_id) or {}
        chunk_progress["analyst_model"] = analyst_step.get("model")
        chunk_progress["analyst_family"] = analyst_step.get("family")
        self.save_progress()

        self._fill_overall(chunk_dir)
        check_result = self._run_check_step(chunk)

        # Blind findings were produced before any analyst step.
        blind_findings = self._load_blind_findings(chunk_id)
        chunk_progress["blind_findings"] = blind_findings

        # --- Verify review ------------------------------------------------
        # Verify checks the blind findings against analyst output and the map.
        verify_file = chunk_dir / "reviewer_findings.yaml"
        verify_rel = verify_file.relative_to(self.run_dir).as_posix()
        verify_context = {
            "chunk": chunk,
            "map_entries": architecture_entries(self.architecture, chunk),
            "payload": read_chunk_payload(chunk_dir),
            "check": check_result,
            "blind_findings": blind_findings,
            "target_repo": str(self._reviewer_repo()),
            "commit_or_hash": self.commit,
        }
        verify_result = self._run_model_step(
            f"{chunk_id}:verify",
            "verify",
            "reviewer",
            self.config.reviewer_model,
            self.reviewer_family,
            chunk_id,
            [verify_rel],
            verify_context,
            self._findings_parser(verify_file, f"{chunk_id}:verify"),
            lambda: {
                "findings": load_yaml(verify_file) or [],
                "verdict": "issues" if (load_yaml(verify_file) or []) else "pass",
            },
        )

        check_pass = check_result.get("pass") is True
        findings = verify_result.get("findings", [])
        if check_pass and not findings:
            chunk_progress["status"] = "done"
            chunk_progress["reviewer_model"] = self.config.reviewer_model
            chunk_progress["reviewer_family"] = self.reviewer_family
            chunk_progress["fix_rounds"] = 0
            self.save_progress()
            return

        # Fix rounds: analyst responds to every finding and updates payload.
        for round_number in range(1, 3):
            responses_file = chunk_dir / "reviewer_responses.yaml"
            responses_rel = responses_file.relative_to(self.run_dir).as_posix()
            fix_outputs = payload_outputs + [responses_rel]
            self._run_model_step(
                f"{chunk_id}:fix:{round_number}",
                "fix",
                "analyst",
                self.config.analyst_model,
                self.analyst_family,
                chunk_id,
                fix_outputs,
                {
                    **base_context,
                    "payload": read_chunk_payload(chunk_dir),
                    "check": check_result,
                    "verify": verify_result,
                    "findings": findings,
                    "blind_findings": blind_findings,
                },
                self._fix_parser(
                    chunk_dir,
                    responses_file,
                    findings,
                    f"{chunk_id}:fix:{round_number}",
                ),
                lambda: None,
            )
            self._fill_overall(chunk_dir)
            check_result = self._run_check_step(chunk)
            verify_result = self._run_model_step(
                f"{chunk_id}:verify:{round_number}",
                "verify",
                "reviewer",
                self.config.reviewer_model,
                self.reviewer_family,
                chunk_id,
                [verify_rel],
                {
                    **verify_context,
                    "check": check_result,
                    "payload": read_chunk_payload(chunk_dir),
                    "previous_verify": verify_result,
                    "blind_findings": blind_findings,
                },
                self._findings_parser(
                    verify_file, f"{chunk_id}:verify:{round_number}"
                ),
                lambda: {
                    "findings": load_yaml(verify_file) or [],
                    "verdict": "issues" if (load_yaml(verify_file) or []) else "pass",
                },
            )
            findings = verify_result.get("findings", [])

            chunk_progress["fix_rounds"] = round_number
            chunk_progress["reviewer_model"] = self.config.reviewer_model
            chunk_progress["reviewer_family"] = self.reviewer_family
            self.save_progress()

            if check_result.get("pass") is True and not findings:
                chunk_progress["status"] = "done"
                self.save_progress()
                return

        chunk_progress["status"] = "needs_human"
        chunk_progress["reason"] = "2 fix rounds exhausted"
        self.save_progress()
        self._set_overall(
            "needs_human",
            f"chunk {chunk_id} still failing after 2 fix rounds",
        )
        raise StopPipeline(
            EXIT_NEEDS_HUMAN,
            f"chunk {chunk_id} still failing after 2 fix rounds",
        )

    def _prepare_trial_repo(self) -> Path:
        """Create the sanitized repo copy used by the trial analyst."""
        destination = self.run_dir / "analyst-repo"
        if not self._is_within(destination, self.run_dir):
            raise Phase2Error(
                f"trial repo copy escapes the run folder: {destination}"
            )
        if self._is_within(
            destination, self.config.target_repo
        ) or self._is_within(self.config.target_repo, destination):
            raise Phase2Error(
                "trial repo copy must not overlap the original target repo"
            )
        if destination.exists():
            shutil.rmtree(destination)
        self._extract_repo_at_commit(destination)
        self._sanitize_repo_copy(destination)
        return destination

    def _fill_overall(self, chunk_dir: Path) -> None:
        """Fill the ``overall`` value in threats.yaml from likelihood/impact.

        The analyst must not write ``overall``; the script derives it here
        before the check step runs.
        """
        threats_path = chunk_dir / "threats.yaml"
        if not threats_path.is_file():
            return
        threats = load_yaml(threats_path)
        if not isinstance(threats, list):
            return
        changed = False
        for threat in threats:
            if not isinstance(threat, dict):
                continue
            expected = _expected_overall(threat)
            if expected is not None and threat.get("overall") != expected:
                threat["overall"] = expected
                changed = True
        if changed:
            atomic_write_yaml(threats_path, threats)

    def _run_trial(self) -> int:
        """One chunk: analyst only, then check. No reviewer, fix or chain."""
        self._set_overall("running")
        chunk = self.chunks[0]
        chunk_id = chunk["id"]
        chunk_dir = self._chunk_dir(chunk_id)
        trial_repo = self._prepare_trial_repo()
        payload_outputs = [
            f"chunks/{chunk_id}/threats.yaml",
            f"chunks/{chunk_id}/scenarios.yaml",
            f"chunks/{chunk_id}/coverage.yaml",
            f"chunks/{chunk_id}/map_problems.yaml",
        ]
        unknowns_path = self.config.architecture_dir / "unknowns.md"
        unknowns = (
            unknowns_path.read_text(encoding="utf-8")
            if unknowns_path.is_file()
            else "not recorded"
        )
        base_context = {
            "chunk": chunk,
            "threat_id": f"THR-{int(chunk_id.split('-')[1]):02d}",
            "scenario_id": f"SCN-{int(chunk_id.split('-')[1]):02d}",
            "evidence": evidence_candidates(self.architecture, chunk),
            "map_entries": architecture_entries(self.architecture, chunk),
            "unknowns": unknowns,
            "target_repo": str(trial_repo),
            "run_dir": str(self.run_dir),
            "resources": str(ROOT / "resources"),
            "trial": True,
        }
        analyst_step_id = f"{chunk_id}:analyst"
        check_step_id = f"{chunk_id}:check"
        context = dict(base_context)
        last_errors: list[str] = []
        max_attempts = 3  # one attempt plus up to two retries
        for attempt in range(1, max_attempts + 1):
            self._run_model_step(
                analyst_step_id,
                "analyst",
                "analyst",
                self.config.analyst_model,
                self.analyst_family,
                chunk_id,
                payload_outputs,
                context,
                self._payload_parser(chunk_dir),
                lambda: None,
            )
            chunk_progress = self.progress.setdefault("chunks", {}).setdefault(
                chunk_id, {"status": "pending"}
            )
            analyst_step = self._find_step(analyst_step_id) or {}
            chunk_progress["analyst_model"] = analyst_step.get("model")
            chunk_progress["analyst_family"] = analyst_step.get("family")
            chunk_progress["trial"] = True
            chunk_progress["trial_repo"] = str(trial_repo)
            self.progress["trial"] = {
                "chunk": chunk_id,
                "repo": str(trial_repo),
            }
            self.save_progress()

            self._fill_overall(chunk_dir)
            check_result = self._run_check_step(chunk)
            if check_result.get("pass") is True:
                chunk_progress["status"] = "done"
                self.save_progress()
                self._set_overall("complete")
                print("Phase 2 trial complete")
                return EXIT_OK
            last_errors = check_result.get("errors") or []
            if attempt == max_attempts:
                break
            # Send the exact check errors back to the analyst and retry.
            context = {**base_context, "last_errors": list(last_errors)}
            step = self._find_step(analyst_step_id)
            if step is not None:
                step["status"] = "pending"
                step.pop("finished_at", None)
                step.pop("error", None)
                self.save_progress()
            step = self._find_step(check_step_id)
            if step is not None:
                step["status"] = "pending"
                step.pop("finished_at", None)
                step.pop("error", None)
                self.save_progress()

        reason = "trial check failed" + (
            ": " + "; ".join(last_errors[:3]) if last_errors else ""
        )
        chunk_progress["status"] = "needs_human"
        chunk_progress["reason"] = reason
        self.save_progress()
        self._set_overall("needs_human", reason)
        raise StopPipeline(EXIT_NEEDS_HUMAN, reason)

    def _run_review_trial(self) -> int:
        """Blind then verify on an existing trial chunk.

        No analyst, fix, merge, or chain step runs; the analyst payload
        files are only read, never written. A reviewer from the same
        model family as the analyst is refused before any model call.
        """
        chunk = self.chunks[0]
        chunk_id = chunk["id"]
        chunk_dir = self._chunk_dir(chunk_id)

        analyst_step = self._find_step(f"{chunk_id}:analyst") or {}
        recorded_family = analyst_step.get("family")
        analyst_family = (
            recorded_family
            if analyst_step.get("status") == "done"
            and isinstance(recorded_family, str)
            else self.analyst_family
        )
        if self.reviewer_family == analyst_family:
            raise Phase2Error(
                f"reviewer family {self.reviewer_family!r} is the same as "
                f"analyst family {analyst_family!r} for chunk {chunk_id}; "
                "refusing review trial"
            )

        for name in ("threats.yaml", "scenarios.yaml", "coverage.yaml", "map_problems.yaml"):
            if not (chunk_dir / name).is_file():
                raise Phase2Error(
                    f"review trial requires an existing trial chunk payload: "
                    f"{chunk_dir / name} not found"
                )

        reviewer_repo = self._reviewer_repo()
        blind_findings = self._run_blind_pass(chunk)

        check_result = self._run_check_step(chunk)
        verify_file = chunk_dir / "reviewer_findings.yaml"
        verify_rel = verify_file.relative_to(self.run_dir).as_posix()
        verify_result = self._run_model_step(
            f"{chunk_id}:verify",
            "verify",
            "reviewer",
            self.config.reviewer_model,
            self.reviewer_family,
            chunk_id,
            [verify_rel],
            {
                "chunk": chunk,
                "map_entries": architecture_entries(self.architecture, chunk),
                "payload": read_chunk_payload(chunk_dir),
                "check": check_result,
                "blind_findings": blind_findings,
                "target_repo": str(reviewer_repo),
                "commit_or_hash": self.commit,
                "review_trial": True,
            },
            self._findings_parser(verify_file, f"{chunk_id}:verify"),
            lambda: {
                "findings": load_yaml(verify_file) or [],
                "verdict": "issues" if (load_yaml(verify_file) or []) else "pass",
            },
        )
        findings = verify_result.get("findings", [])

        chunk_progress = self.progress.setdefault("chunks", {}).setdefault(
            chunk_id, {"status": "pending"}
        )
        chunk_progress["reviewer_model"] = self.config.reviewer_model
        chunk_progress["reviewer_family"] = self.reviewer_family
        chunk_progress["review_trial"] = True
        self.progress["review_trial"] = {
            "chunk": chunk_id,
            "blind_findings": len(blind_findings),
            "verify_findings": len(findings),
            "reviewer_repo": str(reviewer_repo),
        }
        self.save_progress()
        self._set_overall("complete")
        print("Phase 2 review trial complete")
        return EXIT_OK

    def _merge_chunks(self) -> None:
        outputs = [
            "threats.yaml",
            "scenarios.yaml",
            "coverage.yaml",
            "map_problems.yaml",
        ]
        if self._step_done("merge", outputs):
            return
        self._mark_step(
            "merge",
            stage="merge",
            role="merge",
            model=None,
            family=None,
            status="running",
            outputs=outputs,
        )
        threats: list[Any] = []
        scenarios: list[Any] = []
        map_problems: list[Any] = []
        payloads: list[dict[str, Any]] = []
        for chunk in self.chunks:
            payload = read_chunk_payload(self._chunk_dir(chunk["id"]))
            payloads.append(payload)
            threats.extend(payload["threats"])
            scenarios.extend(payload["scenarios"])
            map_problems.extend(payload["map_problems"])
        coverage = merge_coverage(payloads)
        atomic_write_yaml(self.run_dir / "threats.yaml", threats)
        atomic_write_yaml(self.run_dir / "scenarios.yaml", scenarios)
        atomic_write_yaml(self.run_dir / "coverage.yaml", coverage)
        atomic_write_yaml(self.run_dir / "map_problems.yaml", map_problems)
        self._mark_step(
            "merge",
            stage="merge",
            role="merge",
            model=None,
            family=None,
            status="done",
            outputs=outputs,
        )

    def _read_merged_documents(self) -> dict[str, list[Any]]:
        documents: dict[str, list[Any]] = {}
        for key, filename in PAYLOAD_FILES.items():
            path = self.run_dir / filename
            document = load_yaml(path) if path.is_file() else []
            documents[key] = document if isinstance(document, list) else []
        return documents

    @staticmethod
    def _payload_changes(
        before: dict[str, list[Any]], after: dict[str, list[Any]]
    ) -> dict[str, dict[str, list[str]]]:
        changes: dict[str, dict[str, list[str]]] = {}
        for key, id_field in PAYLOAD_IDS.items():
            previous = {
                item.get(id_field): item
                for item in before.get(key, [])
                if isinstance(item, dict) and isinstance(item.get(id_field), str)
            }
            current = {
                item.get(id_field): item
                for item in after.get(key, [])
                if isinstance(item, dict) and isinstance(item.get(id_field), str)
            }
            changes[key] = {
                "added": sorted(
                    item_id for item_id in current if item_id not in previous
                ),
                "changed": sorted(
                    item_id
                    for item_id in current
                    if item_id in previous and current[item_id] != previous[item_id]
                ),
                "removed": sorted(
                    item_id for item_id in previous if item_id not in current
                ),
            }
        return changes

    def _apply_chain(self, chain_result: dict[str, Any]) -> dict[str, Any]:
        """Persist anything the chain pass added or changed."""
        before = self._read_merged_documents()
        for key, filename in PAYLOAD_FILES.items():
            value = chain_result.get(key)
            if isinstance(value, list):
                atomic_write_yaml(self.run_dir / filename, value)
        after = self._read_merged_documents()
        return self._payload_changes(before, after)

    def _run_chain(self) -> dict[str, Any]:
        outputs = ["chain.yaml"]
        path = self.run_dir / "chain.yaml"
        context = {
            "chunks": self.chunks,
            "payloads": {
                chunk["id"]: read_chunk_payload(self._chunk_dir(chunk["id"]))
                for chunk in self.chunks
            },
            "merged": self._read_merged_documents(),
        }
        return self._run_model_step(
            "chain",
            "chain",
            "chain",
            self.config.chain_model,
            self.chain_family,
            None,
            outputs,
            context,
            self._review_parser(path),
            lambda: load_yaml(path) or {"verdict": "issues"},
        )

    def _run_full_check(self, round_number: int = 0) -> dict[str, Any]:
        step_id = "full_check" if round_number == 0 else f"full_check:{round_number}"
        filename = (
            "full_check.yaml"
            if round_number == 0
            else f"full_check-{round_number}.yaml"
        )
        outputs = [filename]
        path = self.run_dir / filename
        if self._step_done(step_id, outputs):
            result = load_yaml(path)
            return result if isinstance(result, dict) else {"pass": False}
        self._mark_step(
            step_id,
            stage="full_check",
            role="checker",
            model=None,
            family=None,
            status="running",
            outputs=outputs,
        )
        result = self._run_check_command(None)
        atomic_write_yaml(path, result)
        self._mark_step(
            step_id,
            stage="full_check",
            role="checker",
            model=None,
            family=None,
            status="done",
            outputs=outputs,
        )
        return result

    def _all_evidence(self) -> list[dict[str, Any]]:
        map_ids = sorted(
            {
                item["id"]
                for items in self.architecture.values()
                for item in items
                if isinstance(item.get("id"), str)
            }
        )
        return evidence_candidates(self.architecture, {"map_ids": map_ids})

    def _run_chain_verify(
        self,
        round_number: int,
        check_result: dict[str, Any],
        changes: dict[str, Any],
        previous: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        step_id = "chain:verify" if round_number == 0 else f"chain:verify:{round_number}"
        findings_file = self.run_dir / "reviewer_findings.yaml"
        outputs = ["reviewer_findings.yaml"]
        context = {
            "scope": "chain",
            "payload": self._read_merged_documents(),
            "check": check_result,
            "changes": changes,
            "target_repo": str(self._reviewer_repo()),
            "commit_or_hash": self.commit,
        }
        if previous is not None:
            context["previous_verify"] = previous
        return self._run_model_step(
            step_id,
            "verify",
            "reviewer",
            self.config.reviewer_model,
            self.reviewer_family,
            None,
            outputs,
            context,
            self._findings_parser(findings_file, step_id),
            lambda: {
                "findings": load_yaml(findings_file) or [],
                "verdict": "issues" if (load_yaml(findings_file) or []) else "pass",
            },
        )

    def _run_chain_fix(
        self,
        round_number: int,
        check_result: dict[str, Any],
        verify_result: dict[str, Any],
        changes: dict[str, Any],
    ) -> None:
        step_id = f"chain:fix:{round_number}"
        findings = verify_result.get("findings", [])
        responses_file = self.run_dir / "reviewer_responses.yaml"
        outputs = [
            "threats.yaml",
            "scenarios.yaml",
            "coverage.yaml",
            "map_problems.yaml",
            "reviewer_responses.yaml",
        ]
        self._run_model_step(
            step_id,
            "fix",
            "analyst",
            self.config.analyst_model,
            self.analyst_family,
            None,
            outputs,
            {
                "scope": "chain",
                "payload": self._read_merged_documents(),
                "check": check_result,
                "verify": verify_result,
                "findings": findings,
                "changes": changes,
                "evidence": self._all_evidence(),
                "target_repo": str(self._reviewer_repo()),
                "commit_or_hash": self.commit,
            },
            self._fix_parser(self.run_dir, responses_file, findings, step_id),
            lambda: None,
        )

    def _run_chain_review(self, changes: dict[str, Any]) -> None:
        """Run check, verify and fix (max 2 rounds) after the chain pass."""
        self.progress.setdefault("chain_review", {})
        self.progress["chain_review"]["changes"] = changes
        self.save_progress()

        check_result = self._run_full_check(0)
        verify_result = self._run_chain_verify(0, check_result, changes)
        findings = verify_result.get("findings", [])
        if check_result.get("pass") is True and not findings:
            self.progress["chain_review"]["fix_rounds"] = 0
            self.save_progress()
            return

        for round_number in range(1, 3):
            self._run_chain_fix(
                round_number, check_result, verify_result, changes
            )
            check_result = self._run_full_check(round_number)
            verify_result = self._run_chain_verify(
                round_number, check_result, changes, verify_result
            )
            findings = verify_result.get("findings", [])
            self.progress["chain_review"]["fix_rounds"] = round_number
            self.save_progress()
            if check_result.get("pass") is True and not findings:
                return

        reason = "chain changes still failing after 2 fix rounds"
        self._set_overall("needs_human", reason)
        raise StopPipeline(EXIT_NEEDS_HUMAN, reason)

    def _check_reviewer_families(self) -> None:
        for chunk in self.chunks:
            chunk_id = chunk["id"]
            chunk_progress = self.progress.get("chunks", {}).get(chunk_id, {})
            if chunk_progress.get("status") == "done":
                continue
            analyst_step = self._find_step(f"{chunk_id}:analyst") or {}
            analyst_family = (
                analyst_step.get("family")
                if analyst_step.get("status") == "done"
                and isinstance(analyst_step.get("family"), str)
                else self.analyst_family
            )
            if analyst_family == self.reviewer_family:
                raise Phase2Error(
                    f"reviewer family {self.reviewer_family!r} is the same as "
                    f"analyst family {analyst_family!r} for chunk {chunk_id}"
                )

    def run(self) -> int:
        if self.config.review_trial:
            return self._run_review_trial()
        if self.progress.get("status") == "complete":
            print("Phase 2 run is already complete")
            return EXIT_OK
        if self.config.trial:
            return self._run_trial()
        self._check_reviewer_families()
        self._set_overall("running")
        # Every blind pass runs before the first analyst step.
        for chunk in self.chunks:
            chunk_progress = self.progress.get("chunks", {}).get(chunk["id"], {})
            if chunk_progress.get("status") == "done":
                continue
            self._run_blind_pass(chunk)
        for chunk in self.chunks:
            self._run_chunk(chunk)
        self._merge_chunks()
        chain_result = self._run_chain()
        if chain_result.get("verdict") != "pass":
            reason = "cross-chunk chain pass did not return pass"
            self._set_overall("needs_human", reason)
            raise StopPipeline(EXIT_NEEDS_HUMAN, reason)
        changes = self._apply_chain(chain_result)
        self._run_chain_review(changes)
        self._set_overall("complete")
        print("Phase 2 run complete")
        return EXIT_OK


def run_pipeline(config: PipelineConfig, adapter: ModelAdapter) -> int:
    try:
        runner = Phase2Runner(config, adapter)
        return runner.run()
    except StaleProgress as exc:
        print(f"STALE: {exc}", file=sys.stderr)
        return EXIT_STALE
    except StopPipeline as exc:
        print(f"STOP: {exc}", file=sys.stderr)
        return exc.code
    except Phase2Error as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_USAGE


def parse_args(argv: list[str] | None = None) -> PipelineConfig:
    parser = argparse.ArgumentParser(
        description="Run the resumable Phase 2 chunked pipeline with OpenCode."
    )
    parser.add_argument("architecture_dir", type=Path)
    parser.add_argument("target_repo", type=Path)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument(
        "--candidate-paths",
        type=Path,
        default=None,
        help="find_paths output (default: RUN_DIR/candidate_paths.yaml)",
    )
    parser.add_argument(
        "--families",
        type=Path,
        default=DEFAULT_FAMILIES,
        help=f"local model-family map (default: {DEFAULT_FAMILIES})",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=8,
        help="maximum path groups per chunk (default: 8)",
    )
    parser.add_argument("--analyst-model", required=True)
    parser.add_argument(
        "--reviewer-model",
        default=None,
        help="model for reviewer stages; required unless --trial is set",
    )
    parser.add_argument(
        "--chain-model",
        default=None,
        help="model for the cross-chunk chain pass; defaults to the analyst model",
    )
    parser.add_argument(
        "--analyst-family",
        default=None,
        help="explicit analyst model family; required when the analyst model "
        "id matches no pattern in the families file",
    )
    parser.add_argument(
        "--reviewer-family",
        default=None,
        help="explicit reviewer model family; required when the reviewer model "
        "id matches no pattern in the families file",
    )
    parser.add_argument(
        "--chain-family",
        default=None,
        help="explicit chain model family; required when a distinct chain "
        "model id matches no pattern in the families file",
    )
    parser.add_argument(
        "--adapter",
        choices=["opencode", "fake"],
        default="opencode",
        help="model adapter to use (default: opencode; fake is for tests only; "
        "DSH is parked and unused)",
    )
    parser.add_argument(
        "--opencode",
        default="opencode",
        help="OpenCode executable used by the opencode adapter",
    )
    parser.add_argument(
        "--trial",
        action="store_true",
        help="run one chunk with analyst and check only",
    )
    parser.add_argument(
        "--trial-chunk",
        default=None,
        help="chunk ID for --trial/--review-trial (default: first chunk)",
    )
    parser.add_argument(
        "--review-trial",
        action="store_true",
        help="run blind then verify review only on an existing trial chunk; "
        "no analyst, fix, or chain steps",
    )
    args = parser.parse_args(argv)
    run_dir = args.run_dir
    candidate_paths = (
        args.candidate_paths
        if args.candidate_paths is not None
        else run_dir / "candidate_paths.yaml"
    )
    if args.trial and args.review_trial:
        parser.error("--trial and --review-trial are mutually exclusive")
    if not args.analyst_model.strip():
        parser.error("--analyst-model must be non-empty")
    if not args.trial and (
        not args.reviewer_model or not args.reviewer_model.strip()
    ):
        parser.error("--reviewer-model is required unless --trial is set")
    reviewer_model = (
        args.reviewer_model.strip()
        if args.reviewer_model and args.reviewer_model.strip()
        else args.analyst_model.strip()
    )
    chain_model = (args.chain_model or args.analyst_model).strip()
    return PipelineConfig(
        architecture_dir=args.architecture_dir,
        target_repo=args.target_repo,
        run_dir=run_dir,
        candidate_paths=candidate_paths,
        families_path=args.families,
        chunk_size=args.chunk_size,
        analyst_model=args.analyst_model.strip(),
        reviewer_model=reviewer_model,
        chain_model=chain_model,
        adapter=args.adapter,
        opencode_command=args.opencode,
        trial=args.trial,
        trial_chunk=args.trial_chunk,
        review_trial=args.review_trial,
        analyst_family_override=args.analyst_family,
        reviewer_family_override=args.reviewer_family,
        chain_family_override=args.chain_family,
    )


def main(argv: list[str] | None = None) -> int:
    config = parse_args(argv)
    if config.adapter == "opencode":
        adapter: ModelAdapter = OpenCodeAdapter(
            command=config.opencode_command,
            log_dir=config.run_dir / "logs",
        )
    elif config.adapter == "fake":
        adapter = FakeModelAdapter()
    else:
        raise Phase2Error(f"unsupported adapter: {config.adapter}")
    return run_pipeline(config, adapter)


if __name__ == "__main__":
    raise SystemExit(main())
