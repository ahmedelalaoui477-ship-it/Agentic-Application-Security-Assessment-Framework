#!/usr/bin/env python3
"""Validate an architecture description against a target source tree.

Usage:
    python scripts/validate_architecture.py [architecture_dir] [target_dir] \\
        [--workspace runs/<name>] [--target <target_dir>] \
        [--surface runs/<name>/facts/surface.json]

With --workspace (or when architecture_dir is omitted), the architecture is
read from <workspace>/architecture and the surface from
<workspace>/facts/surface.json when that file exists.

The architecture directory must contain components.yaml, trust_boundaries.yaml,
entry_points.yaml, data_flows.yaml, security_controls.yaml, sinks.yaml, and a
non-empty unknowns.md. accounting.yaml and meta.yaml are required when --surface
is provided. Only PyYAML is required in addition to the Python standard library.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

ARCH_FILES = {
    "components.yaml": "CMP",
    "trust_boundaries.yaml": "TB",
    "entry_points.yaml": "EP",
    "data_flows.yaml": "DF",
    "security_controls.yaml": "SC",
    "sinks.yaml": "SNK",
}
COMMON_FIELDS = ("id", "name", "description", "file", "lines", "basis")
BASIS_VALUES = {"observed", "inferred"}
COMPONENT_TYPES = {"internal", "external_actor", "external_service", "datastore"}
EXTERNAL_COMPONENT_TYPES = {"external_actor", "external_service"}
ENTRY_COMPONENT_TYPES = {"internal", "datastore"}
ABSENCE_PHRASES = ("no control", "not found", "no authentication")
DISPOSITIONS = {"mapped", "dismissed"}
META_FIELDS = ("target", "commit_or_hash", "mapped_at")


class Report:
    def __init__(self) -> None:
        self.errors = 0
        self.warnings = 0

    def error(self, filename: str, item_id: str, message: str) -> None:
        self.errors += 1
        print(f"{filename} {item_id}: {message}")

    def warning(self, filename: str, item_id: str, message: str) -> None:
        self.warnings += 1
        print(f"{filename} {item_id}: {message}")

    def summary(self) -> None:
        print(f"Summary: {self.errors} error(s), {self.warnings} warning(s)")


def _item_id(item: dict) -> str:
    value = item.get("id")
    return value if isinstance(value, str) and value else "-"


class Validator:
    def __init__(
        self,
        architecture_dir: Path,
        target_dir: Path,
        surface_path: Path | None = None,
    ) -> None:
        self.architecture_dir = architecture_dir
        self.target_dir = target_dir
        self.surface_path = surface_path
        self.report = Report()
        self.items: dict[str, list] = {filename: [] for filename in ARCH_FILES}
        self.items_by_id: dict[str, dict] = {}
        self.ids: dict[str, set[str]] = {prefix: set() for prefix in ARCH_FILES.values()}
        self.component_types: dict[str, str] = {}
        self.surface_items: dict[str, str] = {}
        self.surface_locations: dict[str, tuple[str, int, int]] = {}
        self.surface_loaded = False
        self.accounting: list | None = None
        self.accounting_by_surface: dict[str, dict] = {}
        self.meta: dict | None = None

    def run(self) -> int:
        self._load()
        self._load_unknowns()
        self._load_surface()
        self._load_accounting()
        self._load_meta()
        self._validate_items()
        self._validate_accounting()
        self._validate_component_anchors()
        self._validate_meta()
        self._warn()
        self._print_coverage()
        self.report.summary()
        return 1 if self.report.errors else 0

    def _load(self) -> None:
        for filename, prefix in ARCH_FILES.items():
            path = self.architecture_dir / filename
            if not path.is_file():
                self.report.error(filename, "-", "architecture file not found")
                continue
            try:
                with path.open("r", encoding="utf-8") as handle:
                    document = yaml.safe_load(handle)
            except (OSError, UnicodeError, yaml.YAMLError) as exc:
                self.report.error(filename, "-", f"cannot read YAML: {exc}")
                continue
            if document is None:
                document = []
            if not isinstance(document, list):
                self.report.error(filename, "-", "expected a list of items")
                continue
            self.items[filename] = document
            for item in document:
                if not isinstance(item, dict) or not isinstance(item.get("id"), str):
                    continue
                self.ids[prefix].add(item["id"])
                self.items_by_id.setdefault(item["id"], item)
                if filename == "components.yaml" and isinstance(item.get("type"), str):
                    self.component_types[item["id"]] = item["type"]

    def _load_unknowns(self) -> None:
        path = self.architecture_dir / "unknowns.md"
        if not path.is_file():
            self.report.error("unknowns.md", "-", "architecture file not found")
            return
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            self.report.error("unknowns.md", "-", f"cannot read file: {exc}")
            return
        if not content.strip():
            self.report.error(
                "unknowns.md",
                "-",
                "architecture file is empty "
                "(write 'none recorded' if there are no unknowns)",
            )

    def _load_surface(self) -> None:
        if self.surface_path is None:
            return
        if not self.surface_path.is_file():
            self.report.error("surface", "-", f"surface file not found: {self.surface_path}")
            return
        try:
            document = json.loads(self.surface_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            self.report.error("surface", "-", f"cannot read surface JSON: {exc}")
            return
        items = document.get("items") if isinstance(document, dict) else None
        if not isinstance(items, list):
            self.report.error("surface", "-", "expected an object with an 'items' list")
            return
        for item in items:
            if not isinstance(item, dict) or not isinstance(item.get("id"), str):
                self.report.error("surface", "-", "surface item must have a string id")
                continue
            surface_id = item["id"]
            if surface_id in self.surface_items:
                self.report.error("surface", surface_id, "duplicate surface id")
                continue
            category = item.get("category")
            self.surface_items[surface_id] = (
                category if isinstance(category, str) and category else "unknown"
            )
            file_name = item.get("file")
            lines = item.get("lines")
            if (
                isinstance(file_name, str)
                and file_name
                and isinstance(lines, list)
                and len(lines) == 2
                and all(
                    isinstance(value, int) and not isinstance(value, bool)
                    for value in lines
                )
            ):
                self.surface_locations[surface_id] = (
                    file_name,
                    lines[0],
                    lines[1],
                )
        self.surface_loaded = True

    def _load_accounting(self) -> None:
        path = self.architecture_dir / "accounting.yaml"
        if not path.is_file():
            if self.surface_path is not None:
                self.report.error("accounting.yaml", "-", "architecture file not found")
            return
        try:
            with path.open("r", encoding="utf-8") as handle:
                document = yaml.safe_load(handle)
        except (OSError, UnicodeError, yaml.YAMLError) as exc:
            self.report.error("accounting.yaml", "-", f"cannot read YAML: {exc}")
            return
        if document is None:
            document = []
        if not isinstance(document, list):
            self.report.error("accounting.yaml", "-", "expected a list of items")
            return
        self.accounting = document

    def _load_meta(self) -> None:
        path = self.architecture_dir / "meta.yaml"
        if not path.is_file():
            if self.surface_path is not None:
                self.report.error("meta.yaml", "-", "architecture file not found")
            return
        try:
            with path.open("r", encoding="utf-8") as handle:
                document = yaml.safe_load(handle)
        except (OSError, UnicodeError, yaml.YAMLError) as exc:
            self.report.error("meta.yaml", "-", f"cannot read YAML: {exc}")
            return
        if not isinstance(document, dict):
            self.report.error("meta.yaml", "-", "expected a mapping")
            return
        self.meta = document

    def _validate_items(self) -> None:
        for filename, prefix in ARCH_FILES.items():
            seen: set[str] = set()
            for item in self.items[filename]:
                if not isinstance(item, dict):
                    self.report.error(filename, "-", "item must be a mapping")
                    continue
                item_id = _item_id(item)
                self._validate_common(filename, prefix, item, item_id, seen)
                self._validate_specific(filename, item, item_id)

    def _validate_common(
        self,
        filename: str,
        prefix: str,
        item: dict,
        item_id: str,
        seen: set[str],
    ) -> None:
        allow_missing: set[str] = set()
        if (
            filename == "components.yaml"
            and item.get("type") in EXTERNAL_COMPONENT_TYPES
        ):
            allow_missing = {"file", "lines"}

        for field in COMMON_FIELDS:
            if field not in item and field not in allow_missing:
                self.report.error(filename, item_id, f"missing required field '{field}'")

        if allow_missing and (("file" in item) != ("lines" in item)):
            self.report.error(
                filename,
                item_id,
                "fields 'file' and 'lines' must be provided together",
            )

        if "basis" in item and item.get("basis") not in BASIS_VALUES:
            self.report.error(
                filename,
                item_id,
                "field 'basis' must be one of: observed, inferred",
            )

        description = item.get("description")
        if "description" in item and not isinstance(description, str):
            self.report.error(filename, item_id, "field 'description' must be a string")
        elif isinstance(description, str):
            self._validate_absence_claim(filename, item_id, description)

        identifier = item.get("id")
        if isinstance(identifier, str):
            if not re.fullmatch(rf"{prefix}-\d{{2,}}", identifier):
                self.report.error(
                    filename,
                    item_id,
                    f"invalid id {identifier!r} (expected {prefix}-NN with at least 2 digits)",
                )
            if identifier in seen:
                self.report.error(filename, item_id, f"duplicate id {identifier!r}")
            else:
                seen.add(identifier)
        elif "id" in item:
            self.report.error(filename, item_id, "field 'id' must be a string")

        valid_lines: tuple[int, int] | None = None
        lines = item.get("lines")
        if "lines" in item:
            valid_shape = (
                isinstance(lines, list)
                and len(lines) == 2
                and all(isinstance(value, int) and not isinstance(value, bool) for value in lines)
            )
            if not valid_shape:
                self.report.error(
                    filename,
                    item_id,
                    f"invalid lines value {lines!r} (expected [start, end])",
                )
            else:
                start, end = lines
                if start < 1:
                    self.report.error(
                        filename,
                        item_id,
                        f"invalid lines [{start}, {end}] (start must be at least 1)",
                    )
                elif start > end:
                    self.report.error(
                        filename,
                        item_id,
                        f"invalid lines [{start}, {end}] (start must be <= end)",
                    )
                else:
                    valid_lines = (start, end)

        if "file" in item:
            file_name = item.get("file")
            if not isinstance(file_name, str) or not file_name:
                self.report.error(filename, item_id, "field 'file' must be a non-empty string")
            else:
                resolved = self._resolve_file(file_name)
                if resolved is None or not resolved.is_file():
                    self.report.error(
                        filename,
                        item_id,
                        f"file not found under target directory: {file_name!r}",
                    )
                elif valid_lines is not None:
                    line_count = self._line_count(resolved)
                    if line_count is None:
                        self.report.error(filename, item_id, f"cannot read file: {file_name!r}")
                    elif valid_lines[1] > line_count:
                        self.report.error(
                            filename,
                            item_id,
                            "lines "
                            f"[{valid_lines[0]}, {valid_lines[1]}] outside file line count "
                            f"({line_count}): {file_name!r}",
                        )

    def _validate_absence_claim(self, filename: str, item_id: str, description: str) -> None:
        lowered = description.lower()
        if not any(phrase in lowered for phrase in ABSENCE_PHRASES):
            return
        match = re.search(r"\(searched:(.*?)\)", description, re.IGNORECASE | re.DOTALL)
        if match is None:
            self.report.error(
                filename,
                item_id,
                "description makes an absence claim but has no "
                "'(searched: <files or dirs>)' clause",
            )
            return
        entries = [
            entry.strip()
            for entry in re.split(r"[,;]", match.group(1))
            if entry.strip()
        ]
        if not entries:
            self.report.error(
                filename,
                item_id,
                "'(searched: ...)' must list at least one file or directory",
            )

    def _validate_specific(self, filename: str, item: dict, item_id: str) -> None:
        required_by_file = {
            "components.yaml": ("type",),
            "entry_points.yaml": ("component",),
            "data_flows.yaml": ("from", "to", "data"),
            "security_controls.yaml": ("protects",),
            "sinks.yaml": ("component",),
        }
        for field in required_by_file.get(filename, ()):
            if field not in item:
                self.report.error(filename, item_id, f"missing required field '{field}'")

        if filename == "components.yaml" and "type" in item:
            component_type = item.get("type")
            if component_type not in COMPONENT_TYPES:
                self.report.error(
                    filename,
                    item_id,
                    "field 'type' must be one of: "
                    + ", ".join(sorted(COMPONENT_TYPES)),
                )
        elif filename == "entry_points.yaml":
            if "component" in item:
                self._check_single_ref(filename, item_id, "component", item["component"], ("CMP",))
                component = item.get("component")
                if isinstance(component, str) and component in self.ids["CMP"]:
                    component_type = self.component_types.get(component)
                    if component_type in EXTERNAL_COMPONENT_TYPES:
                        self.report.error(
                            filename,
                            item_id,
                            f"entry point component {component!r} must be internal "
                            "or a datastore, not an external component",
                        )
        elif filename == "sinks.yaml":
            if "component" in item:
                self._check_single_ref(filename, item_id, "component", item["component"], ("CMP",))
        elif filename == "data_flows.yaml":
            for field in ("from", "to"):
                if field in item:
                    self._check_single_ref(filename, item_id, field, item[field], ("CMP",))
            if "data" in item and not isinstance(item["data"], str):
                self.report.error(filename, item_id, "field 'data' must be a string")
            if "crosses" in item:
                self._check_list_ref(filename, item_id, "crosses", item["crosses"], ("TB",))
        elif filename == "security_controls.yaml":
            if "protects" in item:
                self._check_list_ref(
                    filename, item_id, "protects", item["protects"], ("EP", "DF")
                )
        elif filename == "trust_boundaries.yaml":
            if "separates" in item:
                self._check_list_ref(
                    filename, item_id, "separates", item["separates"], ("CMP",)
                )

    def _check_single_ref(
        self,
        filename: str,
        item_id: str,
        field: str,
        value: object,
        prefixes: tuple[str, ...],
    ) -> None:
        expected = " or ".join(f"{prefix} id" for prefix in prefixes)
        if not isinstance(value, str):
            self.report.error(
                filename,
                item_id,
                f"field '{field}' must be an id string (expected {expected})",
            )
        elif not any(value in self.ids[prefix] for prefix in prefixes):
            self.report.error(
                filename,
                item_id,
                f"unresolved {field} reference {value!r} (expected {expected})",
            )

    def _check_list_ref(
        self,
        filename: str,
        item_id: str,
        field: str,
        value: object,
        prefixes: tuple[str, ...],
    ) -> None:
        expected = " or ".join(f"{prefix} id" for prefix in prefixes)
        if not isinstance(value, list):
            self.report.error(
                filename,
                item_id,
                f"field '{field}' must be a list of ids (expected {expected})",
            )
            return
        for reference in value:
            if not isinstance(reference, str):
                self.report.error(
                    filename,
                    item_id,
                    f"invalid {field} reference {reference!r} (expected {expected})",
                )
            elif not any(reference in self.ids[prefix] for prefix in prefixes):
                self.report.error(
                    filename,
                    item_id,
                    f"unresolved {field} reference {reference!r} (expected {expected})",
                )

    @staticmethod
    def _location(value: object) -> tuple[str, int, int] | None:
        if not isinstance(value, dict):
            return None
        file_name = value.get("file")
        lines = value.get("lines")
        if not isinstance(file_name, str) or not file_name:
            return None
        if (
            not isinstance(lines, list)
            or len(lines) != 2
            or not all(
                isinstance(number, int) and not isinstance(number, bool)
                for number in lines
            )
        ):
            return None
        return file_name, lines[0], lines[1]

    def _item_locations(self, item: dict) -> list[tuple[str, int, int]]:
        locations: list[tuple[str, int, int]] = []
        primary = self._location(item)
        if primary is not None:
            locations.append(primary)

        also = item.get("also")
        if isinstance(also, dict):
            candidates: list[object] = [also]
        elif isinstance(also, list):
            candidates = also
        else:
            candidates = []
        for candidate in candidates:
            location = self._location(candidate)
            if location is not None and location not in locations:
                locations.append(location)
        return locations

    def _check_accounting_location(self, surface_id: str, reference: str) -> None:
        surface = self.surface_locations.get(surface_id)
        if surface is None:
            return
        item = self.items_by_id.get(reference)
        if item is None:
            return
        if self.component_types.get(reference) in EXTERNAL_COMPONENT_TYPES:
            return

        surface_file, surface_start, surface_end = surface
        locations = self._item_locations(item)
        for file_name, start, end in locations:
            if (
                file_name == surface_file
                and max(surface_start, start) <= min(surface_end, end)
            ):
                return

        item_location = locations[0] if locations else None
        item_text = (
            f"{item_location[0]}:{item_location[1]}-{item_location[2]}"
            if item_location is not None
            else "-:-"
        )
        self.report.error(
            "accounting.yaml",
            surface_id,
            f"ACCOUNTING_MISMATCH {surface_id} -> {reference}: "
            f"surface at {surface_file}:{surface_start}-{surface_end}, "
            f"item at {item_text}",
        )

    def _validate_accounting(self) -> None:
        if self.accounting is None:
            return
        known_ids: set[str] = set()
        for ids in self.ids.values():
            known_ids.update(ids)

        seen: dict[str, dict] = {}
        for entry in self.accounting:
            if not isinstance(entry, dict):
                self.report.error("accounting.yaml", "-", "item must be a mapping")
                continue
            surface_id = entry.get("surface_id")
            item_id = surface_id if isinstance(surface_id, str) else "-"
            if not isinstance(surface_id, str) or not surface_id:
                self.report.error(
                    "accounting.yaml", item_id, "missing required field 'surface_id'"
                )
                continue
            if not re.fullmatch(r"SRF-\d{2,}", surface_id):
                self.report.error(
                    "accounting.yaml",
                    item_id,
                    f"invalid surface_id {surface_id!r} (expected SRF-NN)",
                )
            if surface_id in seen:
                self.report.error(
                    "accounting.yaml",
                    item_id,
                    f"duplicate accounting entry for {surface_id!r}",
                )
            else:
                seen[surface_id] = entry

            disposition = entry.get("disposition")
            if disposition not in DISPOSITIONS:
                self.report.error(
                    "accounting.yaml",
                    item_id,
                    "field 'disposition' must be one of: mapped, dismissed",
                )
                continue
            if disposition == "mapped":
                maps_to = entry.get("maps_to")
                if not isinstance(maps_to, list) or not maps_to:
                    self.report.error(
                        "accounting.yaml",
                        item_id,
                        "mapped entry requires a non-empty 'maps_to' list",
                    )
                    continue
                for reference in maps_to:
                    if not isinstance(reference, str):
                        self.report.error(
                            "accounting.yaml",
                            item_id,
                            f"invalid maps_to reference {reference!r}",
                        )
                    elif reference not in known_ids:
                        self.report.error(
                            "accounting.yaml",
                            item_id,
                            f"unresolved maps_to reference {reference!r}",
                        )
                    else:
                        self._check_accounting_location(surface_id, reference)
            else:
                reason = entry.get("reason")
                if not isinstance(reason, str) or not reason.strip():
                    self.report.error(
                        "accounting.yaml",
                        item_id,
                        "dismissed entry requires a non-empty 'reason'",
                    )

        self.accounting_by_surface = seen

        self._validate_sink_accounting(seen)

        if not self.surface_loaded:
            return
        for surface_id in sorted(self.surface_items):
            if surface_id not in seen:
                self.report.error(
                    "accounting.yaml",
                    surface_id,
                    "surface id is not accounted for",
                )
        for surface_id in sorted(seen):
            if surface_id not in self.surface_items:
                self.report.error(
                    "accounting.yaml",
                    surface_id,
                    "unknown surface id",
                )

    def _validate_sink_accounting(self, accounting_by_surface: dict) -> None:
        sink_ids = self.ids.get("SNK", set())
        if not sink_ids:
            return
        accounted: set[str] = set()
        sink_entries: dict[str, list[tuple[str, str]]] = {}
        for surface_id, entry in accounting_by_surface.items():
            if not isinstance(entry, dict) or entry.get("disposition") != "mapped":
                continue
            maps_to = entry.get("maps_to")
            if not isinstance(maps_to, list):
                continue
            for reference in maps_to:
                if not isinstance(reference, str) or reference not in sink_ids:
                    continue
                accounted.add(reference)
                if self.surface_loaded and surface_id in self.surface_items:
                    sink_entries.setdefault(reference, []).append(
                        (surface_id, self.surface_items[surface_id])
                    )

        for sink_id in sorted(sink_ids):
            if sink_id not in accounted:
                self.report.error(
                    "sinks.yaml",
                    sink_id,
                    f"sink {sink_id} has no accounting entry",
                )

        if not self.surface_loaded:
            return
        for sink_id in sorted(sink_entries):
            entries = sorted(sink_entries[sink_id])
            if len({category for _sid, category in entries}) > 1:
                listed = ", ".join(
                    f"{surface_id} ({category})" for surface_id, category in entries
                )
                self.report.error(
                    "accounting.yaml",
                    sink_id,
                    f"sink {sink_id} is referenced by accounting entries of "
                    f"different categories: {listed}",
                )

    def _validate_component_anchors(self) -> None:
        for item in self.items["components.yaml"]:
            if not isinstance(item, dict):
                continue
            item_id = _item_id(item)
            if item.get("type") in EXTERNAL_COMPONENT_TYPES:
                continue
            location = self._location(item)
            if location is None:
                continue
            file_name, start, end = location

            # Its own surface items: accounting-mapped surfaces for this
            # component, or any surface item located inside its range.
            surface_overlap = any(
                surf_file == file_name
                and max(surf_start, start) <= min(surf_end, end)
                for surf_file, surf_start, surf_end in (
                    self.surface_locations.values()
                )
            )
            if surface_overlap:
                continue

            resolved = self._resolve_file(file_name)
            if resolved is None or not resolved.is_file():
                continue
            try:
                all_lines = resolved.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeError):
                continue
            range_text = "\n".join(all_lines[start - 1 : end]).lower()
            if any(
                candidate in range_text
                for candidate in self._component_symbol_candidates(item)
            ):
                continue
            self.report.error(
                "components.yaml",
                item_id,
                f"component line anchor {file_name}:{start}-{end} contains "
                "none of its surface items' lines and no named symbol "
                f"({item.get('name')!r})",
            )

    @staticmethod
    def _component_symbol_candidates(item: dict) -> set[str]:
        candidates: set[str] = set()
        sources: list[str] = []
        for field in ("name", "description"):
            value = item.get(field)
            if isinstance(value, str) and value.strip():
                sources.append(value)
        for source in sources:
            stripped = source.strip()
            if len(stripped) >= 3:
                candidates.add(stripped.lower())
            for token in re.findall(r"[A-Za-z][A-Za-z0-9_]*", source):
                if len(token) >= 4:
                    candidates.add(token.lower())
            for span in re.findall(r"[`'\"]+([^`'\"]{3,})[`'\"]+", source):
                candidates.add(span.strip().lower())
        candidates.discard("")
        return candidates

    def _validate_meta(self) -> None:
        if self.meta is None:
            return
        for field in META_FIELDS:
            if field not in self.meta:
                self.report.error("meta.yaml", "-", f"missing required field '{field}'")
                continue
            value = self.meta.get(field)
            if not isinstance(value, str) or not value.strip():
                self.report.error(
                    "meta.yaml", "-", f"field '{field}' must be a non-empty string"
                )

    def _print_coverage(self) -> None:
        if not self.surface_loaded:
            return
        totals: dict[str, int] = {}
        mapped_by_category: dict[str, int] = {}
        mapped = 0
        dismissed = 0
        for surface_id, category in self.surface_items.items():
            totals[category] = totals.get(category, 0) + 1
            entry = self.accounting_by_surface.get(surface_id)
            disposition = entry.get("disposition") if isinstance(entry, dict) else None
            if disposition == "mapped":
                mapped += 1
                mapped_by_category[category] = mapped_by_category.get(category, 0) + 1
            elif disposition == "dismissed":
                dismissed += 1
        total = len(self.surface_items)
        unaccounted = total - mapped - dismissed
        print(
            f"Coverage: {total} surface item(s), {mapped} mapped, "
            f"{dismissed} dismissed, {unaccounted} unaccounted"
        )
        print("Mapped by category:")
        for category in sorted(totals):
            category_total = totals[category]
            category_mapped = mapped_by_category.get(category, 0)
            percent = 100.0 * category_mapped / category_total
            print(
                f"  {category}: {category_mapped}/{category_total} "
                f"({percent:.1f}% mapped)"
            )

    def _warn_surface_overlaps(self) -> None:
        groups: dict[tuple[str, int, int], list[str]] = {}
        for surface_id, (file_name, start, end) in self.surface_locations.items():
            groups.setdefault((file_name, start, end), []).append(surface_id)
        for (file_name, start, end), surface_ids in sorted(groups.items()):
            if len(surface_ids) < 2:
                continue
            listed = ", ".join(sorted(surface_ids))
            self.report.warning(
                "surface",
                "-",
                f"surface item(s) {listed} share file and lines "
                f"{file_name}:{start}-{end}",
            )

    def _warn_mapped_concentration(self) -> None:
        if not self.surface_loaded:
            return
        mapped_surfaces = [
            entry
            for surface_id, entry in self.accounting_by_surface.items()
            if surface_id in self.surface_items
            and isinstance(entry, dict)
            and entry.get("disposition") == "mapped"
        ]
        total = len(mapped_surfaces)
        if total == 0:
            return

        counts: dict[str, int] = {}
        for entry in mapped_surfaces:
            maps_to = entry.get("maps_to")
            if not isinstance(maps_to, list):
                continue
            references = {
                reference
                for reference in maps_to
                if isinstance(reference, str) and reference in self.items_by_id
            }
            for reference in references:
                counts[reference] = counts.get(reference, 0) + 1

        for item_id in sorted(counts):
            count = counts[item_id]
            if count * 5 <= total * 2:
                continue
            percent = 100.0 * count / total
            self.report.warning(
                "accounting.yaml",
                item_id,
                f"{count} of {total} mapped surface item(s) ({percent:.1f}%) "
                "point to this item (more than 40%)",
            )

    def _warn_duplicate_item_lines(self) -> None:
        groups: dict[tuple[str, int, int], list[str]] = {}
        for filename in ARCH_FILES:
            for item in self.items[filename]:
                if not isinstance(item, dict):
                    continue
                location = self._location(item)
                if location is None:
                    continue
                groups.setdefault(location, []).append(_item_id(item))
        for (file_name, start, end), item_ids in sorted(groups.items()):
            if len(item_ids) < 2:
                continue
            listed = ", ".join(sorted(item_ids))
            self.report.warning(
                "architecture",
                "-",
                f"item(s) {listed} share file and lines "
                f"{file_name}:{start}-{end}",
            )

    def _warn(self) -> None:
        self._warn_surface_overlaps()
        self._warn_mapped_concentration()
        self._warn_duplicate_item_lines()

        entry_components = {
            item["component"]
            for item in self.items["entry_points.yaml"]
            if isinstance(item, dict) and isinstance(item.get("component"), str)
        }
        flow_components: set[str] = set()
        for item in self.items["data_flows.yaml"]:
            if isinstance(item, dict):
                for field in ("from", "to"):
                    if isinstance(item.get(field), str):
                        flow_components.add(item[field])

        warned_components: set[str] = set()
        for item in self.items["components.yaml"]:
            if not isinstance(item, dict):
                continue
            component_id = item.get("id")
            if not isinstance(component_id, str) or not component_id:
                continue
            if component_id in warned_components:
                continue
            if component_id not in entry_components and component_id not in flow_components:
                self.report.warning(
                    "components.yaml",
                    component_id,
                    "component has no entry point and no data flow",
                )
                warned_components.add(component_id)

        protected_ids: set[str] = set()
        for item in self.items["security_controls.yaml"]:
            if isinstance(item, dict) and isinstance(item.get("protects"), list):
                protected_ids.update(
                    reference
                    for reference in item["protects"]
                    if isinstance(reference, str)
                )

        for item in self.items["data_flows.yaml"]:
            if not isinstance(item, dict):
                continue
            crosses = item.get("crosses")
            if not isinstance(crosses, list) or not crosses:
                continue
            flow_id = item.get("id")
            if isinstance(flow_id, str) and flow_id in protected_ids:
                continue
            boundaries = ", ".join(str(boundary) for boundary in crosses)
            self.report.warning(
                "data_flows.yaml",
                _item_id(item),
                "data flow crosses trust boundaries "
                f"[{boundaries}] but no security control protects it",
            )

    def _resolve_file(self, file_name: str) -> Path | None:
        candidate = Path(file_name)
        if candidate.is_absolute():
            return None
        try:
            resolved = (self.target_dir / candidate).resolve()
            resolved.relative_to(self.target_dir.resolve())
        except (OSError, ValueError):
            return None
        return resolved

    @staticmethod
    def _line_count(path: Path) -> int | None:
        try:
            return len(path.read_text(encoding="utf-8").splitlines())
        except (OSError, UnicodeError):
            return None


def _parse_args(
    args: list[str],
) -> tuple[Path, Path, Path | None] | None:
    usage = (
        "Usage: python scripts/validate_architecture.py "
        "[architecture_dir] [target_dir] [--workspace runs/<name>] "
        "[--target <target_dir>] [--surface <surface.json>]"
    )
    surface: str | None = None
    workspace: str | None = None
    target_option: str | None = None
    architecture_option: str | None = None
    positional: list[str] = []
    index = 0
    while index < len(args):
        argument = args[index]
        if argument == "--surface":
            if index + 1 >= len(args):
                print(usage, file=sys.stderr)
                print("error: --surface requires a path", file=sys.stderr)
                return None
            surface = args[index + 1]
            index += 2
        elif argument.startswith("--surface="):
            surface = argument.split("=", 1)[1]
            index += 1
        elif argument == "--workspace":
            if index + 1 >= len(args):
                print(usage, file=sys.stderr)
                print("error: --workspace requires a path", file=sys.stderr)
                return None
            workspace = args[index + 1]
            index += 2
        elif argument.startswith("--workspace="):
            workspace = argument.split("=", 1)[1]
            index += 1
        elif argument == "--target":
            if index + 1 >= len(args):
                print(usage, file=sys.stderr)
                print("error: --target requires a path", file=sys.stderr)
                return None
            target_option = args[index + 1]
            index += 2
        elif argument.startswith("--target="):
            target_option = argument.split("=", 1)[1]
            index += 1
        elif argument == "--architecture":
            if index + 1 >= len(args):
                print(usage, file=sys.stderr)
                print("error: --architecture requires a path", file=sys.stderr)
                return None
            architecture_option = args[index + 1]
            index += 2
        elif argument.startswith("--architecture="):
            architecture_option = argument.split("=", 1)[1]
            index += 1
        elif argument in {"-h", "--help"}:
            print(usage)
            return None
        elif argument.startswith("-"):
            print(usage, file=sys.stderr)
            print(f"error: unknown option {argument!r}", file=sys.stderr)
            return None
        else:
            positional.append(argument)
            index += 1

    if len(positional) > 2 or surface == "" or workspace == "":
        print(usage, file=sys.stderr)
        return None

    architecture: Path | None = None
    target: Path | None = None
    if len(positional) == 2:
        architecture = Path(positional[0])
        target = Path(positional[1])
    elif len(positional) == 1:
        if target_option is not None or architecture_option is not None:
            if target_option is not None:
                architecture = Path(positional[0])
                target = Path(target_option)
            else:
                target = Path(positional[0])
                architecture = Path(architecture_option)  # type: ignore[arg-type]
        else:
            target = Path(positional[0])
    elif target_option is not None:
        target = Path(target_option)
    elif architecture_option is not None:
        print(usage, file=sys.stderr)
        print("error: a target directory is required", file=sys.stderr)
        return None

    if target is None:
        print(usage, file=sys.stderr)
        return None
    if architecture_option is not None and len(positional) < 2:
        architecture = Path(architecture_option)

    workspace_path = (
        Path(workspace)
        if workspace is not None
        else Path("runs") / (target.name or target.resolve().name)
    )
    if architecture is None:
        architecture = workspace_path / "architecture"

    if surface is not None:
        surface_path: Path | None = Path(surface)
    else:
        candidate = workspace_path / "facts" / "surface.json"
        surface_path = candidate if candidate.is_file() else None
    return architecture, target, surface_path


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    parsed = _parse_args(args)
    if parsed is None:
        return 2

    architecture_dir, target_dir, surface_path = parsed
    if not architecture_dir.is_dir():
        print(f"architecture -: directory not found: {architecture_dir}")
        print("Summary: 1 error(s), 0 warning(s)")
        return 1
    if not target_dir.is_dir():
        print(f"target -: directory not found: {target_dir}")
        print("Summary: 1 error(s), 0 warning(s)")
        return 1

    return Validator(architecture_dir, target_dir, surface_path).run()


if __name__ == "__main__":
    sys.exit(main())
