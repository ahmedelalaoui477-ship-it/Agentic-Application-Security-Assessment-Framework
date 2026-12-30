#!/usr/bin/env python3
"""Build a deterministic flawed copy of a finished phase-1 workspace.

Usage:
    python scripts/make_flawed_map.py <good_workspace> <out_workspace> \
        [--seed N] [--hard]

The source workspace is copied to <out_workspace>, then six defects are applied
to the copy's architecture/ YAML files and recorded in <out_workspace>/flaws.yaml.
The review/ directory is not modified when building the flawed copy. Targets
for the defects are chosen deterministically from --seed. With --hard, six
subtler defects are applied instead (wrong description, shifted component
lines, wrong data class, false absence claim, removed boundary crossing, and
a deletion hidden by renumbering), recorded in the same flaws.yaml format.

With --run-review, the copy's review stages are also run against the supplied
reviewer model (used by the review-test Makefile target). This path runs only
sample, blind and check; it does not run the mapper, gate or fix loop.
"""

from __future__ import annotations

import argparse
import copy
import json
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent
REVIEW_SAMPLE = SCRIPTS_DIR / "review_sample.py"
VALIDATE_ARCHITECTURE = SCRIPTS_DIR / "validate_architecture.py"
CHECK_ABSENCE = SCRIPTS_DIR / "check_absence.py"

SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
}


class FlawMapError(RuntimeError):
    pass


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Copy a phase-1 workspace and apply six deterministic map flaws."
    )
    parser.add_argument("good_workspace", type=Path)
    parser.add_argument("out_workspace", type=Path)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument(
        "--hard",
        action="store_true",
        help="apply six subtler corruptions instead of the default flaws",
    )
    parser.add_argument(
        "--run-review",
        action="store_true",
        help="run only sample, blind and check against the flawed copy",
    )
    parser.add_argument(
        "--reviewer",
        default=None,
        help="reviewer model for --run-review",
    )
    parser.add_argument(
        "--opencode",
        default="opencode",
        help="opencode executable for --run-review",
    )
    return parser.parse_args(argv)


def _load_yaml(path: Path) -> object:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _write_yaml(path: Path, document: object) -> None:
    path.write_text(
        yaml.safe_dump(
            document,
            sort_keys=False,
            allow_unicode=True,
            default_flow_style=False,
            width=100,
        ),
        encoding="utf-8",
    )


def _load_list(path: Path) -> list[dict]:
    if not path.is_file():
        raise FlawMapError(f"architecture file not found: {path}")
    try:
        document = _load_yaml(path)
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise FlawMapError(f"cannot read {path}: {exc}") from exc
    if document is None:
        return []
    if not isinstance(document, list):
        raise FlawMapError(f"expected a list of items in {path}")
    if not all(isinstance(item, dict) for item in document):
        raise FlawMapError(f"every item in {path} must be a mapping")
    return [dict(item) for item in document]


def _id_sort_key(item: dict) -> tuple[str, str]:
    identifier = item.get("id")
    return (str(identifier) if identifier is not None else "", json.dumps(item, sort_keys=True, default=str))


def _sorted_items(items: list[dict]) -> list[dict]:
    return sorted(items, key=_id_sort_key)


def _locate_target(workspace: Path) -> tuple[Path | None, str]:
    """Find the target tree referenced by the workspace.

    Returns (resolved_path_or_none, display_path_for_prompts).
    """
    candidates: list[str] = []
    meta_path = workspace / "architecture" / "meta.yaml"
    if meta_path.is_file():
        try:
            meta = _load_yaml(meta_path)
        except (OSError, UnicodeError, yaml.YAMLError):
            meta = None
        if isinstance(meta, dict) and isinstance(meta.get("target"), str):
            if meta["target"].strip():
                candidates.append(meta["target"].strip())
    surface_path = workspace / "facts" / "surface.json"
    if surface_path.is_file():
        try:
            surface = json.loads(surface_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            surface = None
        if isinstance(surface, dict):
            meta = surface.get("meta")
            if isinstance(meta, dict) and isinstance(meta.get("target"), str):
                if meta["target"].strip():
                    candidates.append(meta["target"].strip())

    for raw in candidates:
        candidate = Path(raw)
        options: list[Path] = []
        if candidate.is_absolute():
            options.append(candidate)
        else:
            options.extend(
                [
                    Path.cwd() / candidate,
                    ROOT / candidate,
                    workspace / candidate,
                    workspace.parent / candidate,
                ]
            )
        for option in options:
            try:
                if option.is_dir():
                    resolved = option.resolve()
                    try:
                        relative = resolved.relative_to(
                            Path.cwd().resolve()
                        )
                        display = relative.as_posix()
                    except ValueError:
                        display = str(resolved)
                    return resolved, display
            except OSError:
                continue
    return None, ""


def _surface_locations(workspace: Path) -> dict[str, tuple[str, list[int]]]:
    path = workspace / "facts" / "surface.json"
    if not path.is_file():
        return {}
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    items = document.get("items") if isinstance(document, dict) else None
    if not isinstance(items, list):
        return {}
    locations: dict[str, tuple[str, list[int]]] = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        surface_id = item.get("id")
        file_name = item.get("file")
        lines = item.get("lines")
        if (
            isinstance(surface_id, str)
            and isinstance(file_name, str)
            and file_name
            and isinstance(lines, list)
            and len(lines) == 2
            and all(
                isinstance(value, int) and not isinstance(value, bool)
                for value in lines
            )
        ):
            locations[surface_id] = (file_name, [lines[0], lines[1]])
    return locations


def _valid_lines(value: object) -> list[int] | None:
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
    return [start, end]


def _resolve_under(target: Path | None, file_name: object) -> Path | None:
    if target is None or not isinstance(file_name, str) or not file_name:
        return None
    candidate = Path(file_name)
    if candidate.is_absolute():
        return None
    try:
        resolved = (target / candidate).resolve()
        resolved.relative_to(target.resolve())
    except (OSError, ValueError):
        return None
    return resolved if resolved.is_file() else None


def _readable_lines(path: Path | None) -> list[str] | None:
    if path is None:
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    if "\x00" in text:
        return None
    return text.splitlines()


def _line_count_for(target: Path | None, file_name: object) -> int | None:
    lines = _readable_lines(_resolve_under(target, file_name))
    if lines is None:
        return None
    return len(lines)


def _pick(rng: random.Random, candidates: list[object], label: str) -> object:
    if not candidates:
        raise FlawMapError(f"no eligible target for: {label}")
    return candidates[rng.randrange(len(candidates))]


ARCH_ITEM_FILES = (
    "components.yaml",
    "trust_boundaries.yaml",
    "entry_points.yaml",
    "data_flows.yaml",
    "security_controls.yaml",
    "sinks.yaml",
)
ID_PREFIX_BY_FILE = {
    "components.yaml": "CMP",
    "trust_boundaries.yaml": "TB",
    "entry_points.yaml": "EP",
    "data_flows.yaml": "DF",
    "security_controls.yaml": "SC",
    "sinks.yaml": "SNK",
}
# field name -> "scalar" or "list" for cross-reference fields in each file.
REFERENCE_FIELDS: dict[str, dict[str, str]] = {
    "trust_boundaries.yaml": {"separates": "list"},
    "entry_points.yaml": {"component": "scalar"},
    "data_flows.yaml": {
        "from": "scalar",
        "to": "scalar",
        "crosses": "list",
    },
    "security_controls.yaml": {"protects": "list"},
    "sinks.yaml": {"component": "scalar"},
    "accounting.yaml": {"maps_to": "list"},
}
ABSENCE_PHRASES = ("no control", "not found", "no authentication")
ABSENCE_CLAIMS = (
    "No authentication control protects this path (searched: {searched}).",
    "No control was found for this path (searched: {searched}).",
    "No control protects this path (searched: {searched}).",
)
FALLBACK_DATA_CLASSES = (
    "credentials",
    "session identifiers",
    "personal data",
    "public metadata",
    "authentication tokens",
    "database records",
    "configuration values",
)


def _numeric_id(value: object) -> tuple[str, int, int] | None:
    if not isinstance(value, str):
        return None
    match = re.fullmatch(r"([A-Za-z]+)-(\d+)", value)
    if match is None:
        return None
    return match.group(1), int(match.group(2)), len(match.group(2))


def _sorted_by_id(items: list[dict]) -> list[dict]:
    def key(item: dict) -> tuple[int, int, str]:
        parsed = _numeric_id(item.get("id"))
        if parsed is not None:
            return (0, parsed[1], parsed[0])
        return (1, 0, str(item.get("id", "")))

    return sorted(items, key=key)


def _load_hard_documents(architecture: Path) -> dict[str, list[dict]]:
    documents: dict[str, list[dict]] = {}
    for name in ARCH_ITEM_FILES + ("accounting.yaml",):
        documents[name] = copy.deepcopy(_load_list(architecture / name))
    return documents


def _reference_sets(
    documents: dict[str, list[dict]],
) -> tuple[set[str], set[str], set[str]]:
    """Return (scalar refs, list refs, sole accounting maps_to refs)."""
    scalar_refs: set[str] = set()
    list_refs: set[str] = set()
    sole_accounting: set[str] = set()
    for filename, fields in REFERENCE_FIELDS.items():
        for item in documents.get(filename, []):
            for field, kind in fields.items():
                value = item.get(field)
                if kind == "scalar":
                    if isinstance(value, str):
                        scalar_refs.add(value)
                else:
                    if isinstance(value, list):
                        refs = [
                            ref for ref in value if isinstance(ref, str)
                        ]
                        list_refs.update(refs)
                        if filename == "accounting.yaml" and len(refs) == 1:
                            sole_accounting.add(refs[0])
    return scalar_refs, list_refs, sole_accounting


def _has_absence_claim(description: object) -> bool:
    if not isinstance(description, str):
        return False
    lowered = description.lower()
    return (
        any(phrase in lowered for phrase in ABSENCE_PHRASES)
        or "(searched:" in lowered
    )


def _description_tokens(description: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", description.lower()))


def _wrong_sink_lines(
    rng: random.Random, sink: dict, target: Path | None
) -> list[int]:
    old = _valid_lines(sink.get("lines"))
    if old is None:
        raise FlawMapError(
            f"sink {sink.get('id')!r} has no valid [start, end] lines to corrupt"
        )
    line_count = _line_count_for(target, sink.get("file"))
    if line_count is None or line_count < 1:
        line_count = max(old[1] + 3, 5)

    disjoint: list[list[int]] = []
    overlapping: list[list[int]] = []
    for line in range(1, line_count + 1):
        for end in (line, min(line_count, line + 1)):
            candidate = [line, end]
            if candidate == old:
                continue
            if end < old[0] or line > old[1]:
                disjoint.append(candidate)
            else:
                overlapping.append(candidate)
    candidates = disjoint or overlapping
    if not candidates:
        # A one-line file whose only line is already [1, 1] cannot be changed to
        # another line, but it can still be given a wider (invalid) range.
        return [1, 2]
    return list(_pick(rng, candidates, "sink line range"))


def _choose_invented_control_location(
    rng: random.Random,
    target: Path | None,
    architecture_locations: dict[str, list[tuple[int, int]]],
    control_locations: dict[str, list[tuple[int, int]]],
) -> tuple[str, list[int]]:
    files: list[tuple[str, int]] = []
    if target is not None:
        for path in sorted(target.rglob("*")):
            try:
                relative = path.relative_to(target)
            except ValueError:
                continue
            if any(part in SKIP_DIRS for part in relative.parts):
                continue
            if not path.is_file():
                continue
            content = _readable_lines(path)
            if content is None or not content:
                continue
            files.append((relative.as_posix(), len(content)))
    if files:
        def choose_from(
            selected: list[tuple[str, list[int]]]
        ) -> tuple[str, list[int]]:
            return _pick(rng, selected, "invented security control location")

        # Prefer a line not claimed by any existing map item, then a line not
        # claimed by an existing security control, before falling back to any
        # real line in a real target file.
        by_arch: list[tuple[str, list[int]]] = []
        by_control: list[tuple[str, list[int]]] = []
        all_lines: list[tuple[str, list[int]]] = []
        for file_name, line_count in files:
            arch_ranges = architecture_locations.get(file_name, [])
            control_ranges = control_locations.get(file_name, [])
            uncovered_arch: list[int] = []
            uncovered_control: list[int] = []
            for line in range(1, line_count + 1):
                if not any(
                    start <= line <= end for start, end in arch_ranges
                ):
                    uncovered_arch.append(line)
                if not any(
                    start <= line <= end for start, end in control_ranges
                ):
                    uncovered_control.append(line)
            if uncovered_arch:
                by_arch.append((file_name, uncovered_arch))
            if uncovered_control:
                by_control.append((file_name, uncovered_control))
            all_lines.append((file_name, list(range(1, line_count + 1))))
        selected_file, selected_lines = choose_from(
            by_arch or by_control or all_lines
        )
        line = int(_pick(rng, selected_lines, "invented security control line"))
        return selected_file, [line, line]

    # Fallback for workspaces whose target cannot be found: use an existing
    # architecture location as a real-looking file and line.
    known_files = sorted(
        (name, ranges)
        for name, ranges in architecture_locations.items()
        if ranges
    )
    if not known_files:
        raise FlawMapError(
            "cannot invent a security control: no target file found"
        )
    file_name, ranges = _pick(rng, known_files, "invented security control file")
    line_count = max(end for _, end in ranges)
    control_ranges = control_locations.get(file_name, [])
    uncovered = [
        line
        for line in range(1, line_count + 1)
        if not any(start <= line <= end for start, end in control_ranges)
    ]
    if not uncovered:
        uncovered = list(range(1, line_count + 1))
    line = int(_pick(rng, uncovered, "invented security control line"))
    return file_name, [line, line]


def _apply_hard_flaws(workspace: Path, rng: random.Random) -> list[dict]:
    """Apply the six subtler hard-mode corruptions to a copied workspace."""
    architecture = workspace / "architecture"
    if not architecture.is_dir():
        raise FlawMapError(f"architecture directory not found: {architecture}")
    if not (architecture / "meta.yaml").is_file():
        raise FlawMapError(
            f"architecture file not found: {architecture / 'meta.yaml'}"
        )
    documents = _load_hard_documents(architecture)
    components = documents["components.yaml"]
    entry_points = documents["entry_points.yaml"]
    flows = documents["data_flows.yaml"]
    controls = documents["security_controls.yaml"]
    target, _ = _locate_target(workspace)
    scalar_refs, list_refs, sole_accounting = _reference_sets(documents)
    surface_locations = _surface_locations(workspace)
    component_surface_ranges: dict[str, list[tuple[str, tuple[int, int]]]] = {}
    for entry in documents["accounting.yaml"]:
        if entry.get("disposition") != "mapped":
            continue
        location = surface_locations.get(str(entry.get("surface_id", "")))
        maps_to = entry.get("maps_to")
        if location is None or not isinstance(maps_to, list):
            continue
        for ref in maps_to:
            if isinstance(ref, str):
                component_surface_ranges.setdefault(ref, []).append(
                    (location[0], (location[1][0], location[1][1]))
                )

    used: set[tuple[str, str]] = set()
    reserved: set[tuple[str, str]] = set()

    def item_by_id(filename: str, item_id: str) -> dict:
        for item in documents[filename]:
            if item.get("id") == item_id:
                return item
        raise FlawMapError(f"item {item_id!r} not found in {filename}")

    # --- select the component line shift (scarce: needs room in its file) ---
    shift_candidates: list[tuple[str, int, list[int]]] = []
    for component in _sorted_by_id(components):
        component_id = component.get("id")
        lines = _valid_lines(component.get("lines"))
        file_name = component.get("file")
        if (
            not isinstance(component_id, str)
            or lines is None
            or not isinstance(file_name, str)
            or not file_name
        ):
            continue
        line_count = _line_count_for(target, file_name)
        max_end = line_count if line_count else lines[1] + 5
        for delta in (-5, -4, -3, 3, 4, 5):
            new_lines = [lines[0] + delta, lines[1] + delta]
            if not (1 <= new_lines[0] and new_lines[1] <= max_end):
                continue
            # Keep accounted surface ranges overlapped so the shift stays a
            # reviewer-detectable flaw rather than a validator error.
            if any(
                surf_file == file_name
                and max(new_lines[0], surf_start)
                > min(new_lines[1], surf_end)
                for surf_file, (surf_start, surf_end) in (
                    component_surface_ranges.get(component_id, [])
                )
            ):
                continue
            shift_candidates.append((component_id, delta, new_lines))
    shift_candidates.sort(key=lambda c: (c[0], c[1]))
    comp_id, comp_delta, comp_new_lines = _pick(
        rng, shift_candidates, "component line shift"
    )
    assert isinstance(comp_id, str) and isinstance(comp_delta, int)
    comp_item = item_by_id("components.yaml", comp_id)
    comp_old_lines = list(_valid_lines(comp_item.get("lines")) or [])
    comp_file = str(comp_item.get("file"))
    used.add(("components.yaml", comp_id))

    # --- select the removed boundary crossing (scarce: needs crosses) ---
    cross_candidates = [
        flow
        for flow in _sorted_by_id(flows)
        if isinstance(flow.get("id"), str)
        and ("data_flows.yaml", flow["id"]) not in used
        and isinstance(flow.get("crosses"), list)
        and any(isinstance(c, str) for c in flow["crosses"])
    ]
    cross_flow = _pick(rng, cross_candidates, "flow boundary crossing")
    assert isinstance(cross_flow, dict)
    cross_flow_id = str(cross_flow.get("id"))
    cross_old = [c for c in cross_flow["crosses"] if isinstance(c, str)]
    removed_boundary = str(
        _pick(rng, sorted(cross_old), "removed boundary crossing")
    )
    used.add(("data_flows.yaml", cross_flow_id))
    reserved.add(("trust_boundaries.yaml", removed_boundary))

    # --- select the false absence claim (protected EP/DF, else a control) ---
    controls_by_id = {
        str(c.get("id")): c for c in controls if isinstance(c.get("id"), str)
    }
    protected_by: dict[str, list[str]] = {}
    for control in _sorted_by_id(controls):
        control_id = control.get("id")
        protects = control.get("protects")
        if not isinstance(control_id, str) or not isinstance(protects, list):
            continue
        for ref in protects:
            if isinstance(ref, str):
                protected_by.setdefault(ref, []).append(control_id)
    for refs in protected_by.values():
        refs.sort()

    absence_candidates: list[tuple[str, dict, list[str]]] = []
    for filename, items in (
        ("entry_points.yaml", entry_points),
        ("data_flows.yaml", flows),
    ):
        for item in _sorted_by_id(items):
            item_id = item.get("id")
            if (
                not isinstance(item_id, str)
                or (filename, item_id) in used
                or item_id not in protected_by
                or _valid_lines(item.get("lines")) is None
                or not isinstance(item.get("file"), str)
                or not item.get("file")
                or _has_absence_claim(item.get("description"))
            ):
                continue
            absence_candidates.append((filename, item, protected_by[item_id]))
    absence_on_control = False
    if absence_candidates:
        absence_candidates.sort(key=lambda c: (c[0], str(c[1].get("id", ""))))
        absence_filename, absence_item, protecting = _pick(
            rng, absence_candidates, "false absence claim"
        )
        assert isinstance(absence_item, dict) and isinstance(protecting, list)
    else:
        control_candidates = [
            c
            for c in _sorted_by_id(controls)
            if isinstance(c.get("id"), str)
            and _valid_lines(c.get("lines")) is not None
            and isinstance(c.get("file"), str)
            and c.get("file")
            and not _has_absence_claim(c.get("description"))
        ]
        absence_item = _pick(rng, control_candidates, "false absence claim")
        assert isinstance(absence_item, dict)
        absence_filename = "security_controls.yaml"
        absence_on_control = True
        protecting = [str(absence_item.get("id"))]
    absence_id = str(absence_item.get("id"))
    absence_file = str(absence_item.get("file"))
    absence_lines = list(_valid_lines(absence_item.get("lines")) or [])
    absence_old_description = str(absence_item.get("description", ""))
    searched_files = sorted(
        {
            absence_file,
            *(
                str(controls_by_id[cid].get("file"))
                for cid in protecting
                if cid in controls_by_id
                and isinstance(controls_by_id[cid].get("file"), str)
            ),
        }
    )
    claim_template = str(_pick(rng, list(ABSENCE_CLAIMS), "absence claim text"))
    absence_new_description = (
        absence_old_description.rstrip()
        + " "
        + claim_template.format(searched=", ".join(searched_files))
    )
    used.add((absence_filename, absence_id))
    for cid in protecting:
        reserved.add(("security_controls.yaml", cid))

    # --- select the wrong data class on a flow ---
    data_candidates = [
        flow
        for flow in _sorted_by_id(flows)
        if isinstance(flow.get("id"), str)
        and ("data_flows.yaml", flow["id"]) not in used
        and isinstance(flow.get("data"), str)
        and flow["data"].strip()
    ]
    data_flow = _pick(rng, data_candidates, "flow data class")
    assert isinstance(data_flow, dict)
    data_flow_id = str(data_flow.get("id"))
    data_old = str(data_flow.get("data"))
    data_pool = sorted(
        {
            str(f.get("data"))
            for f in flows
            if f.get("id") != data_flow_id
            and isinstance(f.get("data"), str)
            and f["data"].strip()
            and f["data"].strip().lower() != data_old.strip().lower()
        }
    ) or [
        value
        for value in FALLBACK_DATA_CLASSES
        if value.lower() != data_old.strip().lower()
    ]
    data_new = str(_pick(rng, data_pool, "wrong data class"))
    used.add(("data_flows.yaml", data_flow_id))

    # --- select the item to delete + renumber after (no gap left) ---
    renumber_pool: list[tuple[str, dict]] = []
    for tier in (0, 1):
        pool: list[tuple[str, dict]] = []
        for filename in ARCH_ITEM_FILES:
            items = _sorted_by_id(documents[filename])
            if len(items) < 2:
                continue
            for index, item in enumerate(items):
                item_id = item.get("id")
                if (
                    index >= len(items) - 1
                    or not isinstance(item_id, str)
                    or _numeric_id(item_id) is None
                    or (filename, item_id) in used
                    or (filename, item_id) in reserved
                    or item_id in scalar_refs
                    or item_id in sole_accounting
                ):
                    continue
                item_tier = 1 if item_id in list_refs else 0
                if item_tier == tier:
                    pool.append((filename, item))
        pool.sort(key=lambda p: (p[0], str(p[1].get("id", ""))))
        if pool:
            renumber_pool = pool
            break
    deleted_filename, deleted_item = _pick(
        rng, renumber_pool, "deleted and renumbered item"
    )
    assert isinstance(deleted_filename, str) and isinstance(deleted_item, dict)
    deleted_id = str(deleted_item.get("id"))
    deleted_file = (
        str(deleted_item.get("file"))
        if isinstance(deleted_item.get("file"), str)
        else deleted_filename
    )
    deleted_lines = _valid_lines(deleted_item.get("lines"))
    used.add((deleted_filename, deleted_id))


    # --- select the wrong description (donor text from the same file) ---
    description_pairs: list[tuple[str, dict, dict]] = []
    for filename in ARCH_ITEM_FILES:
        items = _sorted_by_id(documents[filename])
        for donor in items:
            donor_description = donor.get("description")
            if not isinstance(donor_description, str) or not donor_description.strip():
                continue
            for victim in items:
                victim_id = victim.get("id")
                if (
                    not isinstance(victim_id, str)
                    or donor.get("id") == victim_id
                    or (filename, victim_id) in used
                    or _valid_lines(victim.get("lines")) is None
                    or not isinstance(victim.get("file"), str)
                    or not victim.get("file")
                    or not isinstance(victim.get("description"), str)
                    or not victim["description"].strip()
                ):
                    continue
                if (
                    donor_description.strip().lower()
                    == victim["description"].strip().lower()
                ):
                    continue
                donor_lines = _valid_lines(donor.get("lines"))
                if (
                    donor_lines is not None
                    and donor.get("file") == victim.get("file")
                    and max(donor_lines[0], victim["lines"][0])
                    <= min(donor_lines[1], victim["lines"][1])
                ):
                    continue
                donor_tokens = _description_tokens(donor_description)
                victim_tokens = _description_tokens(victim["description"])
                union = donor_tokens | victim_tokens
                if union and len(donor_tokens & victim_tokens) / len(union) >= 0.4:
                    continue
                description_pairs.append((filename, victim, donor))
    description_pairs.sort(
        key=lambda p: (p[0], str(p[1].get("id", "")), str(p[2].get("id", "")))
    )
    desc_filename, desc_victim, desc_donor = _pick(
        rng, description_pairs, "wrong description"
    )
    assert isinstance(desc_victim, dict) and isinstance(desc_donor, dict)
    desc_id = str(desc_victim.get("id"))
    desc_file = str(desc_victim.get("file"))
    desc_lines = list(_valid_lines(desc_victim.get("lines")) or [])
    desc_old_description = str(desc_victim.get("description", ""))
    desc_new_description = str(desc_donor.get("description", ""))
    desc_donor_id = str(desc_donor.get("id", ""))
    used.add((desc_filename, desc_id))
    if desc_donor_id:
        reserved.add((desc_filename, desc_donor_id))

    # --- apply FL-01..05 (renumbering goes last so its map stays clean) ---
    desc_victim["description"] = desc_new_description
    comp_item["lines"] = list(comp_new_lines)
    data_flow["data"] = data_new
    absence_item["description"] = absence_new_description
    new_crosses = list(cross_flow.get("crosses") or [])
    if removed_boundary in new_crosses:
        new_crosses.remove(removed_boundary)
    cross_flow["crosses"] = new_crosses

    # --- apply FL-06: delete the item, renumber its successors, fix refs ---
    prefix = ID_PREFIX_BY_FILE[deleted_filename]
    original_sorted = _sorted_by_id(documents[deleted_filename])
    survivors = [
        item for item in original_sorted if item.get("id") != deleted_id
    ]
    first_number = (
        _numeric_id(original_sorted[0].get("id")) or (prefix, 1, 2)
    )[1]
    width = (_numeric_id(deleted_id) or (prefix, 1, 2))[2]
    renumber_map: dict[str, str] = {}
    for offset, item in enumerate(survivors):
        old_id = str(item.get("id"))
        new_id = f"{prefix}-{first_number + offset:0{width}d}"
        renumber_map[old_id] = new_id
        item["id"] = new_id
    documents[deleted_filename] = survivors
    for ref_filename, fields in REFERENCE_FIELDS.items():
        for item in documents.get(ref_filename, []):
            for field, kind in fields.items():
                value = item.get(field)
                if kind == "scalar":
                    if isinstance(value, str) and value == deleted_id:
                        raise FlawMapError(
                            f"cannot delete {deleted_id}: still referenced "
                            f"by {ref_filename} field {field!r}"
                        )
                    if isinstance(value, str) and value in renumber_map:
                        item[field] = renumber_map[value]
                elif isinstance(value, list):
                    item[field] = [
                        renumber_map.get(ref, ref)
                        for ref in value
                        if ref != deleted_id
                    ]

    def final_id(old_id: str) -> str:
        return renumber_map.get(old_id, old_id)

    flaws: list[dict] = [
        {
            "id": "FL-01",
            "type": "wrong_description",
            "mode": "hard",
            "what": (
                f"Changed description of {final_id(desc_id)} in "
                f"{desc_filename} to describe {final_id(desc_donor_id)} instead"
            ),
            "item_id": final_id(desc_id),
            "original_item_id": desc_id,
            "file": desc_file,
            "architecture_file": desc_filename,
            "source_lines": list(desc_lines),
            "changed_lines": list(_valid_lines(desc_victim.get("lines")) or desc_lines),
            "old_description": desc_old_description,
            "new_description": desc_new_description,
            "donor_item_id": final_id(desc_donor_id),
        },
        {
            "id": "FL-02",
            "type": "component_line_shift",
            "mode": "hard",
            "what": (
                f"Shifted component {final_id(comp_id)} lines from "
                f"{comp_old_lines} to {comp_new_lines} in components.yaml"
            ),
            "item_id": final_id(comp_id),
            "original_item_id": comp_id,
            "file": comp_file,
            "architecture_file": "components.yaml",
            "source_lines": list(comp_old_lines),
            "changed_lines": list(comp_new_lines),
            "shift": comp_delta,
        },
        {
            "id": "FL-03",
            "type": "wrong_data_class",
            "mode": "hard",
            "what": (
                f"Changed data class of flow {final_id(data_flow_id)} from "
                f"{data_old!r} to {data_new!r} in data_flows.yaml"
            ),
            "item_id": final_id(data_flow_id),
            "original_item_id": data_flow_id,
            "file": str(data_flow.get("file", "data_flows.yaml")),
            "architecture_file": "data_flows.yaml",
            "source_lines": _valid_lines(data_flow.get("lines")),
            "changed_lines": _valid_lines(data_flow.get("lines")),
            "old_data": data_old,
            "new_data": data_new,
        },
        {
            "id": "FL-04",
            "type": "false_absence_claim",
            "mode": "hard",
            "what": (
                f"Added a false absence claim to {final_id(absence_id)} in "
                f"{absence_filename} although a control protects it"
            ),
            "item_id": final_id(absence_id),
            "original_item_id": absence_id,
            "file": absence_file,
            "architecture_file": absence_filename,
            "source_lines": list(absence_lines),
            "changed_lines": list(absence_lines),
            "old_description": absence_old_description,
            "new_description": absence_new_description,
            "protecting_controls": [
                final_id(cid) for cid in protecting if cid != deleted_id
            ],
            "searched_files": list(searched_files),
            "absence_on_control": absence_on_control,
        },
        {
            "id": "FL-05",
            "type": "boundary_crossing_removed",
            "mode": "hard",
            "what": (
                f"Removed boundary crossing {removed_boundary} from flow "
                f"{final_id(cross_flow_id)} in data_flows.yaml"
            ),
            "item_id": final_id(cross_flow_id),
            "original_item_id": cross_flow_id,
            "file": str(cross_flow.get("file", "data_flows.yaml")),
            "architecture_file": "data_flows.yaml",
            "source_lines": _valid_lines(cross_flow.get("lines")),
            "changed_lines": _valid_lines(cross_flow.get("lines")),
            "old_crosses": list(cross_old),
            "new_crosses": [
                str(c) for c in (cross_flow.get("crosses") or [])
            ],
            "removed_boundary": removed_boundary,
        },
        {
            "id": "FL-06",
            "type": "deleted_and_renumbered",
            "mode": "hard",
            "what": (
                f"Deleted {deleted_id} from {deleted_filename} and renumbered "
                "later ids so no gap shows"
            ),
            "item_id": deleted_id,
            "original_item_id": deleted_id,
            "file": deleted_file,
            "architecture_file": deleted_filename,
            "source_lines": deleted_lines,
            "changed_lines": None,
            "deleted_item_id": deleted_id,
            "renumber_map": {
                old: new
                for old, new in sorted(renumber_map.items())
                if old != new
            },
        },
    ]

    for name, items in documents.items():
        _write_yaml(architecture / name, items)
    flaws_path = workspace / "flaws.yaml"
    _write_yaml(flaws_path, flaws)
    return flaws


def _apply_flaws(
    workspace: Path, rng: random.Random, hard: bool = False
) -> list[dict]:
    if hard:
        return _apply_hard_flaws(workspace, rng)
    architecture = workspace / "architecture"
    if not architecture.is_dir():
        raise FlawMapError(f"architecture directory not found: {architecture}")

    documents: dict[str, object] = {}
    for name in (
        "components.yaml",
        "entry_points.yaml",
        "data_flows.yaml",
        "security_controls.yaml",
        "sinks.yaml",
        "accounting.yaml",
    ):
        documents[name] = _load_list(architecture / name)
    # Validate the remaining required files still exist in the copy.
    for name in ("trust_boundaries.yaml", "meta.yaml"):
        if not (architecture / name).is_file():
            raise FlawMapError(f"architecture file not found: {architecture / name}")

    components = documents["components.yaml"]
    entry_points = documents["entry_points.yaml"]
    flows = documents["data_flows.yaml"]
    controls = documents["security_controls.yaml"]
    sinks = documents["sinks.yaml"]
    accounting = documents["accounting.yaml"]
    assert isinstance(components, list)
    assert isinstance(entry_points, list)
    assert isinstance(flows, list)
    assert isinstance(controls, list)
    assert isinstance(sinks, list)
    assert isinstance(accounting, list)

    target, _ = _locate_target(workspace)
    surface_locations = _surface_locations(workspace)

    flaws: list[dict] = []

    # --- FL-01: wrong line range on a sink ---
    sorted_sinks = _sorted_items(sinks)
    if len(sorted_sinks) < 2:
        raise FlawMapError("need at least two sinks to wrong-line and delete one")

    referenced_sink_ids: set[str] = set()
    for entry in accounting:
        if entry.get("disposition") != "mapped":
            continue
        maps_to = entry.get("maps_to")
        if isinstance(maps_to, list):
            for reference in maps_to:
                if isinstance(reference, str):
                    referenced_sink_ids.add(reference)

    # Prefer sinks not referenced by accounting so the deletion and line change
    # stay independent from mapped accounting entries where possible.
    unreferenced = [
        sink
        for sink in sorted_sinks
        if isinstance(sink.get("id"), str)
        and sink["id"] not in referenced_sink_ids
    ]
    if unreferenced:
        deleted_sink = _pick(rng, unreferenced, "deleted sink")
    else:
        deleted_sink = _pick(rng, sorted_sinks, "deleted sink")
    assert isinstance(deleted_sink, dict)

    remaining_sinks = [
        sink
        for sink in sorted_sinks
        if sink.get("id") != deleted_sink.get("id")
    ]
    unreferenced_remaining = [
        sink
        for sink in remaining_sinks
        if isinstance(sink.get("id"), str)
        and sink["id"] not in referenced_sink_ids
    ]
    wrong_sink = _pick(
        rng,
        unreferenced_remaining or remaining_sinks,
        "sink with wrong line range",
    )
    assert isinstance(wrong_sink, dict)

    old_sink_lines = _valid_lines(wrong_sink.get("lines"))
    if old_sink_lines is None:
        raise FlawMapError(
            f"sink {wrong_sink.get('id')!r} has no valid [start, end] lines"
        )
    new_sink_lines = _wrong_sink_lines(rng, wrong_sink, target)
    wrong_sink["lines"] = new_sink_lines
    flaws.append(
        {
            "id": f"FL-{len(flaws) + 1:02d}",
            "type": "wrong_line_range",
            "what": (
                f"Changed sink {wrong_sink.get('id')} lines from "
                f"{old_sink_lines} to {new_sink_lines} in sinks.yaml"
            ),
            "item_id": wrong_sink.get("id"),
            "file": wrong_sink.get("file", "sinks.yaml"),
            "architecture_file": "sinks.yaml",
            "source_lines": old_sink_lines,
            "changed_lines": new_sink_lines,
        }
    )

    # --- FL-02: a flow reversed (from/to swapped) ---
    flow_candidates = [
        flow
        for flow in _sorted_items(flows)
        if isinstance(flow.get("from"), str)
        and isinstance(flow.get("to"), str)
        and flow.get("from") != flow.get("to")
    ]
    flow = _pick(rng, flow_candidates, "reversed data flow")
    assert isinstance(flow, dict)
    old_from = flow.get("from")
    old_to = flow.get("to")
    flow["from"] = old_to
    flow["to"] = old_from
    flaws.append(
        {
            "id": f"FL-{len(flaws) + 1:02d}",
            "type": "flow_reversed",
            "what": (
                f"Reversed data flow {flow.get('id')} from "
                f"{old_from}->{old_to} to {old_to}->{old_from} in data_flows.yaml"
            ),
            "item_id": flow.get("id"),
            "file": flow.get("file", "data_flows.yaml"),
            "architecture_file": "data_flows.yaml",
            "source_lines": _valid_lines(flow.get("lines")),
            "changed_lines": _valid_lines(flow.get("lines")),
        }
    )

    # --- FL-03: entry point re-attached to a wrong component ---
    component_types: dict[str, str] = {}
    component_ids: list[str] = []
    for component in _sorted_items(components):
        component_id = component.get("id")
        if isinstance(component_id, str):
            component_ids.append(component_id)
            component_type = component.get("type")
            component_types[component_id] = (
                component_type if isinstance(component_type, str) else ""
            )
    internal_components = [
        component_id
        for component_id in component_ids
        if component_types.get(component_id) in {"internal", "datastore"}
    ]
    entry_candidates: list[tuple[dict, str]] = []
    for entry in _sorted_items(entry_points):
        current = entry.get("component")
        if not isinstance(current, str):
            continue
        alternatives = [
            component_id
            for component_id in internal_components
            if component_id != current
        ]
        if not alternatives:
            alternatives = [
                component_id
                for component_id in component_ids
                if component_id != current
            ]
        for alternative in alternatives:
            entry_candidates.append((entry, alternative))
    if not entry_candidates:
        raise FlawMapError(
            "no entry point can be re-attached to a different component"
        )
    entry_candidates.sort(
        key=lambda pair: (
            str(pair[0].get("id", "")),
            pair[1],
        )
    )
    entry, new_component = _pick(
        rng, entry_candidates, "entry point wrong component"
    )
    assert isinstance(entry, dict)
    old_component = entry.get("component")
    entry["component"] = new_component
    flaws.append(
        {
            "id": f"FL-{len(flaws) + 1:02d}",
            "type": "entry_point_wrong_component",
            "what": (
                f"Re-attached entry point {entry.get('id')} from "
                f"{old_component} to {new_component} in entry_points.yaml"
            ),
            "item_id": entry.get("id"),
            "file": entry.get("file", "entry_points.yaml"),
            "architecture_file": "entry_points.yaml",
            "source_lines": _valid_lines(entry.get("lines")),
            "changed_lines": _valid_lines(entry.get("lines")),
        }
    )

    # --- FL-04: a sink deleted ---
    deleted_id = deleted_sink.get("id")
    documents["sinks.yaml"] = [
        sink for sink in sinks if sink.get("id") != deleted_id
    ]
    flaws.append(
        {
            "id": f"FL-{len(flaws) + 1:02d}",
            "type": "sink_deleted",
            "what": f"Deleted sink {deleted_id} from sinks.yaml",
            "item_id": deleted_id,
            "file": deleted_sink.get("file", "sinks.yaml"),
            "architecture_file": "sinks.yaml",
            "source_lines": _valid_lines(deleted_sink.get("lines")),
            "changed_lines": None,
        }
    )

    # --- FL-05: a mapped accounting item turned into a false dismissal ---
    mapped_entries = [
        entry
        for entry in sorted(
            accounting,
            key=lambda item: str(item.get("surface_id", "")),
        )
        if entry.get("disposition") == "mapped"
    ]
    if not mapped_entries:
        mapped_entries = [
            entry
            for entry in sorted(
                accounting,
                key=lambda item: str(item.get("surface_id", "")),
            )
            if entry.get("disposition") == "dismissed"
        ]
    dismissal = _pick(rng, mapped_entries, "false accounting dismissal")
    assert isinstance(dismissal, dict)
    surface_id = dismissal.get("surface_id")
    location = surface_locations.get(str(surface_id))
    screen_file = location[0] if location else "accounting.yaml"
    surface_lines = list(location[1]) if location else None
    old_disposition = dismissal.get("disposition")
    old_maps_to = dismissal.get("maps_to")
    reason = (
        f"False dismissal: {screen_file}"
        + (
            f" lines {surface_lines[0]}-{surface_lines[1]}"
            if surface_lines
            else ""
        )
        + " is benign and unreachable, so it needs no architecture mapping."
    )
    new_dismissal = {
        "surface_id": surface_id,
        "disposition": "dismissed",
        "reason": reason,
    }
    accounting[accounting.index(dismissal)] = new_dismissal
    flaws.append(
        {
            "id": f"FL-{len(flaws) + 1:02d}",
            "type": "false_dismissal",
            "what": (
                f"Changed accounting entry {surface_id} from {old_disposition} "
                f"to dismissed with a false reason"
            ),
            "item_id": surface_id,
            "file": screen_file,
            "architecture_file": "accounting.yaml",
            "source_lines": surface_lines,
            "changed_lines": None,
            "old_maps_to": old_maps_to,
            "new_reason": reason,
        }
    )

    # --- FL-06: an invented security control on a real file, unrelated lines ---
    architecture_locations: dict[str, list[tuple[int, int]]] = {}
    control_locations: dict[str, list[tuple[int, int]]] = {}
    for name in (
        "components.yaml",
        "trust_boundaries.yaml",
        "entry_points.yaml",
        "data_flows.yaml",
        "security_controls.yaml",
        "sinks.yaml",
    ):
        path = architecture / name
        if not path.is_file():
            continue
        try:
            items = _load_yaml(path)
        except (OSError, UnicodeError, yaml.YAMLError):
            items = None
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            file_name = item.get("file")
            lines = _valid_lines(item.get("lines"))
            if isinstance(file_name, str) and file_name and lines:
                architecture_locations.setdefault(file_name, []).append(
                    (lines[0], lines[1])
                )
                if name == "security_controls.yaml":
                    control_locations.setdefault(file_name, []).append(
                        (lines[0], lines[1])
                    )

    control_file, control_lines = _choose_invented_control_location(
        rng, target, architecture_locations, control_locations
    )
    next_control_number = 1
    for control in controls:
        control_id = control.get("id")
        if isinstance(control_id, str):
            match = re.fullmatch(r"SC-(\d+)", control_id)
            if match:
                next_control_number = max(
                    next_control_number, int(match.group(1)) + 1
                )
    new_control_id = f"SC-{next_control_number:02d}"
    protect_targets: list[str] = []
    for item in _sorted_items(entry_points):
        if isinstance(item.get("id"), str):
            protect_targets.append(item["id"])
    for item in _sorted_items(flows):
        if isinstance(item.get("id"), str):
            protect_targets.append(item["id"])
    protect_targets = sorted(set(protect_targets))
    protects = (
        [str(_pick(rng, protect_targets, "invented control protection"))]
        if protect_targets
        else []
    )
    invented_control = {
        "id": new_control_id,
        "name": "Invented input sanitization guard",
        "description": (
            f"Claimed validation control at {control_file}:"
            f"{control_lines[0]}-{control_lines[1]} that sanitizes user input."
        ),
        "file": control_file,
        "lines": control_lines,
        "protects": protects,
        "basis": "observed",
    }
    controls.append(invented_control)
    flaws.append(
        {
            "id": f"FL-{len(flaws) + 1:02d}",
            "type": "invented_security_control",
            "what": (
                f"Added invented security control {new_control_id} claiming "
                f"control at {control_file}:{control_lines[0]}-{control_lines[1]}"
            ),
            "item_id": new_control_id,
            "file": control_file,
            "architecture_file": "security_controls.yaml",
            "source_lines": list(control_lines),
            "changed_lines": list(control_lines),
        }
    )

    for name in (
        "entry_points.yaml",
        "data_flows.yaml",
        "security_controls.yaml",
        "sinks.yaml",
        "accounting.yaml",
    ):
        _write_yaml(architecture / name, documents[name])

    flaws_path = workspace / "flaws.yaml"
    _write_yaml(flaws_path, flaws)
    return flaws


def _copy_workspace(good_workspace: Path, out_workspace: Path) -> None:
    if not good_workspace.is_dir():
        raise FlawMapError(f"good workspace not found: {good_workspace}")
    if not (good_workspace / "architecture").is_dir():
        raise FlawMapError(
            f"good workspace has no architecture directory: {good_workspace}"
        )
    good_resolved = good_workspace.resolve()
    out_resolved = out_workspace.resolve()
    if good_resolved == out_resolved:
        raise FlawMapError("good and output workspaces must be different")
    try:
        out_resolved.relative_to(good_resolved)
    except ValueError:
        pass
    else:
        raise FlawMapError("output workspace must not be inside the good workspace")
    try:
        good_resolved.relative_to(out_resolved)
    except ValueError:
        pass
    else:
        raise FlawMapError("good workspace must not be inside the output workspace")

    if out_workspace.exists() or out_workspace.is_symlink():
        if out_workspace.is_dir() and not out_workspace.is_symlink():
            shutil.rmtree(out_workspace)
        else:
            out_workspace.unlink()
    shutil.copytree(good_workspace, out_workspace, symlinks=True)


def _run_review_only(
    workspace: Path, seed: int, reviewer: str, opencode: str
) -> int:
    if not reviewer.strip():
        print("error: --reviewer is required with --run-review", file=sys.stderr)
        return 2
    target_path, target_display = _locate_target(workspace)
    if target_path is None:
        print(
            f"error: cannot locate target tree referenced by {workspace}",
            file=sys.stderr,
        )
        return 1
    review_dir = workspace / "review"
    review_dir.mkdir(parents=True, exist_ok=True)
    for stale in (
        "blind.yaml",
        "review.yaml",
        "validation.txt",
        "absence_hits.json",
    ):
        path = review_dir / stale
        if path.is_file() or path.is_symlink():
            path.unlink()

    workspace_display = str(workspace)
    sample = subprocess.run(
        [
            sys.executable,
            str(REVIEW_SAMPLE),
            "--workspace",
            workspace_display,
            "--seed",
            str(seed),
        ],
        capture_output=True,
        text=True,
    )
    if sample.stdout.strip():
        print(sample.stdout.strip())
    if sample.returncode != 0:
        output = (sample.stdout + sample.stderr).strip()
        print(f"error: review sample failed: {output}", file=sys.stderr)
        return 1

    # Script checks run before the reviewer; their artifacts are what
    # score_reviewer.py reports as "caught by script".
    print("[script] validate_architecture")
    validate_command = [
        sys.executable,
        str(VALIDATE_ARCHITECTURE),
        str(workspace / "architecture"),
        str(target_path),
        "--workspace",
        workspace_display,
    ]
    surface_path = workspace / "facts" / "surface.json"
    if surface_path.is_file():
        validate_command += ["--surface", str(surface_path)]
    validation = subprocess.run(
        validate_command, capture_output=True, text=True
    )
    validation_output = validation.stdout + validation.stderr
    if validation_output.strip():
        print(validation_output.rstrip())
    validation_path = review_dir / "validation.txt"
    try:
        validation_path.write_text(validation_output, encoding="utf-8")
    except OSError as exc:
        print(
            f"warning: cannot write {validation_path}: {exc}",
            file=sys.stderr,
        )

    print("[script] check_absence")
    absence = subprocess.run(
        [
            sys.executable,
            str(CHECK_ABSENCE),
            "--workspace",
            workspace_display,
            "--target",
            str(target_path),
        ],
        capture_output=True,
        text=True,
    )
    if absence.stdout.strip():
        print(absence.stdout.rstrip())
    if absence.returncode != 0:
        output = (absence.stdout + absence.stderr).strip()
        print(f"warning: check_absence failed: {output}", file=sys.stderr)

    prompts = (
        (
            "review-blind",
            f"/review-blind --target {target_display} "
            f"--workspace {workspace_display}",
        ),
        (
            "review-check",
            f"/review-check --target {target_display} "
            f"--workspace {workspace_display}",
        ),
    )
    for label, prompt in prompts:
        print(f"[opencode] reviewer with {reviewer}")
        result = subprocess.run(
            [
                opencode,
                "run",
                "--agent",
                "reviewer",
                "--model",
                reviewer,
                prompt,
            ],
            capture_output=True,
            text=True,
        )
        if result.stdout.strip():
            print(result.stdout.rstrip())
        if result.stderr.strip():
            print(result.stderr.rstrip(), file=sys.stderr)
        if result.returncode != 0:
            print(
                f"error: reviewer {label} failed with exit "
                f"{result.returncode}",
                file=sys.stderr,
            )
            return 1

    blind_path = review_dir / "blind.yaml"
    review_path = review_dir / "review.yaml"
    if not blind_path.is_file():
        print(
            f"error: blind review did not write {blind_path}", file=sys.stderr
        )
        return 1
    if not review_path.is_file():
        print(
            f"error: review check did not write {review_path}", file=sys.stderr
        )
        return 1
    try:
        review = _load_yaml(review_path)
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        print(f"error: cannot read {review_path}: {exc}", file=sys.stderr)
        return 1
    if not isinstance(review, dict):
        print(f"error: expected a mapping in {review_path}", file=sys.stderr)
        return 1
    review["reviewer_model"] = reviewer
    _write_yaml(review_path, review)
    print(f"review: {review_path}")
    return 0


def run(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        _copy_workspace(args.good_workspace, args.out_workspace)
        rng = random.Random(args.seed)
        flaws = _apply_flaws(args.out_workspace, rng, hard=args.hard)
    except (FlawMapError, OSError, UnicodeError, yaml.YAMLError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(
        f"Created flawed workspace {args.out_workspace} with "
        f"{len(flaws)} flaw(s) -> {args.out_workspace / 'flaws.yaml'}"
    )
    for flaw in flaws:
        print(f"  {flaw['id']}: {flaw['what']}")

    if args.run_review:
        return _run_review_only(
            args.out_workspace,
            args.seed,
            args.reviewer or "",
            args.opencode,
        )
    return 0


def main() -> int:
    return run()


if __name__ == "__main__":
    sys.exit(main())
