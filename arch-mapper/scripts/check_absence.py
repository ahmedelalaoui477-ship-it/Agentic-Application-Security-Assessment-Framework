#!/usr/bin/env python3
"""Grep the files cited by absence claims for control keywords.

Usage:
    python scripts/check_absence.py [--workspace runs/<name>] \
        [--architecture <dir>] [--target <dir>] \
        [--out <workspace>/review/absence_hits.json]

For every architecture item whose description contains "no control",
"not found", or "no authentication", the files (or directories) named in its
"(searched: ...)" clause are searched under the target tree for control
keywords (auth, login, token, permission, validate, sanitize, escape, check,
verify, csrf, cors, limit). Hits are written as a JSON list of
{"claim_id", "file", "line", "keyword"} objects to
<workspace>/review/absence_hits.json by default.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
ARCH_FILES = (
    "components.yaml",
    "trust_boundaries.yaml",
    "entry_points.yaml",
    "data_flows.yaml",
    "security_controls.yaml",
    "sinks.yaml",
)
ABSENCE_PHRASES = ("no control", "not found", "no authentication")
CONTROL_KEYWORDS = (
    "auth",
    "login",
    "token",
    "permission",
    "validate",
    "sanitize",
    "escape",
    "check",
    "verify",
    "csrf",
    "cors",
    "limit",
)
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
SEARCHED_RE = re.compile(r"\(searched:(.*?)\)", re.IGNORECASE | re.DOTALL)


class CheckAbsenceError(RuntimeError):
    pass


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Grep '(searched: ...)' files of absence claims for control keywords."
    )
    parser.add_argument(
        "workspace_or_architecture",
        nargs="?",
        type=Path,
        help="workspace directory or architecture directory",
    )
    parser.add_argument(
        "--workspace",
        type=Path,
        default=None,
        help="workspace directory (default: derived from the positional path)",
    )
    parser.add_argument(
        "--architecture",
        type=Path,
        default=None,
        help="architecture directory (default: <workspace>/architecture)",
    )
    parser.add_argument(
        "--target",
        type=Path,
        default=None,
        help="target directory (default: meta.yaml/surface target, else targets/<name>)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="output JSON path (default: <workspace>/review/absence_hits.json)",
    )
    return parser.parse_args(argv)


def _resolve_paths(args: argparse.Namespace) -> tuple[Path, Path, Path, Path]:
    workspace: Path | None = args.workspace
    architecture: Path | None = args.architecture
    positional = args.workspace_or_architecture
    if positional is not None:
        if (positional / "architecture").is_dir():
            if workspace is None:
                workspace = positional
        elif (positional / "components.yaml").is_file() or positional.name == "architecture":
            if architecture is None:
                architecture = positional
            if workspace is None and positional.name == "architecture":
                workspace = positional.parent
        else:
            if workspace is None:
                workspace = positional
    if architecture is None:
        if workspace is None:
            workspace = Path("runs") / "default"
        architecture = workspace / "architecture"
    if workspace is None:
        workspace = (
            architecture.parent
            if architecture.name == "architecture"
            else Path("runs") / "default"
        )
    target = args.target or _locate_target(workspace, architecture)
    out = args.out or (workspace / "review" / "absence_hits.json")
    return workspace, architecture, target, out


def _meta_target_candidates(workspace: Path, architecture: Path) -> list[str]:
    candidates: list[str] = []
    meta_path = architecture / "meta.yaml"
    if meta_path.is_file():
        try:
            meta = yaml.safe_load(meta_path.read_text(encoding="utf-8"))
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
    return candidates


def _locate_target(workspace: Path, architecture: Path) -> Path:
    for raw in _meta_target_candidates(workspace, architecture):
        candidate = Path(raw)
        options = (
            [candidate]
            if candidate.is_absolute()
            else [
                Path.cwd() / candidate,
                ROOT / candidate,
                workspace / candidate,
                workspace.parent / candidate,
            ]
        )
        for option in options:
            try:
                if option.is_dir():
                    return option.resolve()
            except OSError:
                continue
    return Path("targets") / (workspace.name or "default")


def _load_items(architecture: Path) -> list[tuple[str, dict]]:
    items: list[tuple[str, dict]] = []
    for filename in ARCH_FILES:
        path = architecture / filename
        if not path.is_file():
            continue
        try:
            document = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, yaml.YAMLError) as exc:
            raise CheckAbsenceError(f"cannot read {path}: {exc}") from exc
        if not isinstance(document, list):
            continue
        for item in document:
            if isinstance(item, dict):
                items.append((filename, item))
    return items


def _searched_entries(description: str) -> list[str]:
    match = SEARCHED_RE.search(description)
    if match is None:
        return []
    return [
        entry.strip()
        for entry in re.split(r"[,;]", match.group(1))
        if entry.strip()
    ]


def _resolve_under(target: Path, entry: str) -> Path | None:
    candidate = Path(entry)
    if candidate.is_absolute():
        return None
    try:
        resolved = (target / candidate).resolve()
        resolved.relative_to(target.resolve())
    except (OSError, ValueError):
        return None
    return resolved


def _readable_lines(path: Path) -> list[str] | None:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    if "\x00" in text:
        return None
    return text.splitlines()


def _files_for_entry(target: Path, entry: str) -> list[tuple[str, Path]]:
    resolved = _resolve_under(target, entry)
    if resolved is None:
        return []
    try:
        relative_entry = resolved.relative_to(target.resolve())
    except ValueError:
        return []
    if resolved.is_file():
        return [(relative_entry.as_posix(), resolved)]
    if not resolved.is_dir():
        return []
    files: list[tuple[str, Path]] = []
    for path in sorted(resolved.rglob("*")):
        try:
            relative = path.relative_to(target.resolve())
        except ValueError:
            continue
        if any(part in SKIP_DIRS for part in relative.parts):
            continue
        if path.is_file():
            files.append((relative.as_posix(), path))
    return files


def collect_hits(
    architecture: Path, target: Path
) -> tuple[list[dict], int]:
    """Return (hits, absence_claim_count) for an architecture directory."""
    hits: list[dict] = []
    seen: set[tuple[str, str, int, str]] = set()
    claim_count = 0
    for _filename, item in _load_items(architecture):
        item_id = item.get("id")
        description = item.get("description")
        if not isinstance(item_id, str) or not item_id:
            continue
        if not isinstance(description, str):
            continue
        lowered = description.lower()
        if not any(phrase in lowered for phrase in ABSENCE_PHRASES):
            continue
        claim_count += 1
        for entry in _searched_entries(description):
            for file_name, path in _files_for_entry(target, entry):
                lines = _readable_lines(path)
                if lines is None:
                    continue
                for line_number, line in enumerate(lines, start=1):
                    lowered_line = line.lower()
                    for keyword in CONTROL_KEYWORDS:
                        if keyword not in lowered_line:
                            continue
                        key = (item_id, file_name, line_number, keyword)
                        if key in seen:
                            continue
                        seen.add(key)
                        hits.append(
                            {
                                "claim_id": item_id,
                                "file": file_name,
                                "line": line_number,
                                "keyword": keyword,
                            }
                        )
    hits.sort(
        key=lambda hit: (
            hit["claim_id"],
            hit["file"],
            hit["line"],
            hit["keyword"],
        )
    )
    return hits, claim_count


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    _workspace, architecture, target, out = _resolve_paths(args)
    if not architecture.is_dir():
        print(
            f"error: architecture directory not found: {architecture}",
            file=sys.stderr,
        )
        return 1
    try:
        hits, claim_count = collect_hits(architecture, target)
    except CheckAbsenceError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(hits, indent=2) + "\n", encoding="utf-8"
        )
    except OSError as exc:
        print(f"error: cannot write {out}: {exc}", file=sys.stderr)
        return 1
    print(
        f"Absence claims: {claim_count}, hits: {len(hits)} -> {out}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
