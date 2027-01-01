#!/usr/bin/env python3
"""Validate a Phase 2 run against Phase 1, the target, and framework resources.

Usage:
    python scripts/check_threats.py ARCHITECTURE_DIR TARGET_REPO RUN_DIR \
        [--fill-overall]

The validator is read-only unless --fill-overall is supplied. With that
option it writes only the ``overall`` values in RUN_DIR/threats.yaml, and only
when the corrected run passes every other validation rule.
"""

from __future__ import annotations

import argparse
import copy
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import yaml
from jsonschema import Draft202012Validator

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from map_links import build_directed_links, load_architecture

ROOT = Path(__file__).resolve().parent.parent
RESOURCES = ROOT / "resources"
SCHEMAS = ROOT / "schemas"

MAP_ID_RE = r"^(CMP|TB|EP|DF|SC|SNK)-[0-9]{2}$"
LABEL_RESOURCES = {
    "stride": "stride",
    "cwe": "cwe",
    "owasp_llm": "owasp-llm",
    "owasp_agentic": "owasp-agentic",
    "atlas": "atlas",
}
CWE_LABEL_EXCEPTIONS = {"CWE-1426"}


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def local_name(element: ElementTree.Element) -> str:
    return element.tag.rsplit("}", 1)[-1]


def normalize_space(text: str) -> str:
    return " ".join(text.split())


def schema_path(path: Any) -> str:
    parts = [str(part) for part in path]
    return ".".join(parts) if parts else "<root>"


def expected_overall(threat: dict[str, Any]) -> str | None:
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


class Checker:
    def __init__(
        self,
        architecture_dir: Path,
        target_repo: Path,
        run_dir: Path,
        chunk: dict[str, Any] | None = None,
    ) -> None:
        self.architecture_dir = architecture_dir
        self.target_repo = target_repo
        self.run_dir = run_dir
        self.chunk = chunk
        self.load_errors: list[str] = []
        self.arch: dict[str, list[dict[str, Any]]] = {}
        self.arch_ids: set[str] = set()
        self.ep_snk_ids: set[str] = set()
        self.adjacency: dict[str, set[str]] = {}
        self.commit: str | None = None
        self.resolved_commit: str | None = None
        self.allowed: dict[str, set[str]] = {}
        self.label_reasons: dict[str, dict[str, str]] = {}
        self.schemas: dict[str, dict[str, Any]] = {}
        self.documents: dict[str, Any] = {}
        self._evidence_cache: dict[str, list[str] | None] = {}
        self._load_schemas()
        self._load_architecture()
        self._load_commit()
        self._load_resources()
        self._load_run_documents()

    def error(self, message: str) -> None:
        self.load_errors.append(message)

    def _load_schemas(self) -> None:
        for name, filename in {
            "threat": "threat.schema.yaml",
            "scenario": "scenario.schema.yaml",
            "coverage": "coverage.schema.yaml",
            "map_problems": "map_problems.schema.yaml",
            "reviewer_findings": "reviewer_findings.schema.yaml",
            "reviewer_responses": "reviewer_responses.schema.yaml",
        }.items():
            path = SCHEMAS / filename
            try:
                schema = load_yaml(path)
                Draft202012Validator.check_schema(schema)
            except Exception as exc:
                self.error(f"{filename}: cannot load schema: {exc}")
                schema = {}
            self.schemas[name] = schema

    def _load_architecture(self) -> None:
        self.arch = load_architecture(self.architecture_dir, self.error)
        for filename, items in self.arch.items():
            for item in items:
                item_id = item.get("id")
                if isinstance(item_id, str):
                    self.arch_ids.add(item_id)
                    if filename in {"entry_points.yaml", "sinks.yaml"}:
                        self.ep_snk_ids.add(item_id)
        self.adjacency = build_directed_links(self.arch)

    def _load_commit(self) -> None:
        meta_path = self.architecture_dir / "meta.yaml"
        if not meta_path.is_file():
            self.error("meta.yaml: file not found in architecture folder")
            return
        try:
            meta = load_yaml(meta_path)
        except Exception as exc:
            self.error(f"meta.yaml: cannot read YAML: {exc}")
            return
        if not isinstance(meta, dict):
            self.error("meta.yaml: expected a mapping")
            return
        commit = meta.get("commit_or_hash")
        if not isinstance(commit, str) or not commit.strip():
            self.error("meta.yaml: missing non-empty commit_or_hash")
            return
        self.commit = commit.strip()
        if not self.target_repo.is_dir():
            self.error(f"target repo: directory not found: {self.target_repo}")
            return
        try:
            result = subprocess.run(
                [
                    "git",
                    "-C",
                    str(self.target_repo),
                    "rev-parse",
                    "--verify",
                    f"{self.commit}^{{commit}}",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
        except OSError as exc:
            self.error(f"target repo: cannot run git: {exc}")
            return
        if result.returncode != 0:
            self.error(
                f"target repo: commit_or_hash {self.commit!r} not found in "
                f"{self.target_repo}"
            )
            return
        self.resolved_commit = result.stdout.strip()

    def _load_cwe_resources(self) -> tuple[set[str], dict[str, str]]:
        ids_path = RESOURCES / "cwe" / "ids.yaml"
        try:
            document = load_yaml(ids_path)
            entries = document["ids"]
            ids = {entry["id"] for entry in entries if isinstance(entry, dict) and isinstance(entry.get("id"), str)}
        except Exception as exc:
            self.error(f"resources/cwe/ids.yaml: cannot read: {exc}")
            return set(), {}

        archive = RESOURCES / "cwe" / "original" / "cwec_latest.xml.zip"
        try:
            with zipfile.ZipFile(archive) as zipped:
                xml_name = next(
                    name for name in zipped.namelist() if name.lower().endswith(".xml")
                )
                root = ElementTree.fromstring(zipped.read(xml_name))
        except Exception as exc:
            self.error(f"resources/cwe/original/cwec_latest.xml.zip: cannot read XML: {exc}")
            return set(), {}

        nodes = {
            f"CWE-{node.get('ID')}": node
            for node in root.iter()
            if local_name(node) == "Weakness"
        }
        allowed: set[str] = set()
        reasons: dict[str, str] = {}
        for cwe_id in ids:
            node = nodes.get(cwe_id)
            if node is None:
                reasons[cwe_id] = "not in CWE XML"
                continue
            if node.get("Status") == "Deprecated":
                reasons[cwe_id] = "deprecated in CWE XML"
                continue
            notes = [item for item in node.iter() if local_name(item) == "Mapping_Notes"]
            usages = [
                item
                for note in notes
                for item in note.iter()
                if local_name(item) == "Usage"
            ]
            usage = normalize_space(usages[0].text or "") if len(usages) == 1 else ""
            if usage in {"Discouraged", "Prohibited"} and cwe_id not in CWE_LABEL_EXCEPTIONS:
                reasons[cwe_id] = f"mapping usage {usage} in CWE XML"
                continue
            allowed.add(cwe_id)
        return allowed, reasons

    def _load_resources(self) -> None:
        for label, directory in LABEL_RESOURCES.items():
            if label == "cwe":
                allowed, reasons = self._load_cwe_resources()
                self.allowed[label] = allowed
                self.label_reasons[label] = reasons
                continue
            path = RESOURCES / directory / "ids.yaml"
            try:
                document = load_yaml(path)
                entries = document["ids"]
            except Exception as exc:
                self.error(f"resources/{directory}/ids.yaml: cannot read: {exc}")
                self.allowed[label] = set()
                self.label_reasons[label] = {}
                continue
            entries = [entry for entry in entries if isinstance(entry, dict)]
            if label == "atlas":
                allowed = {
                    entry["id"]
                    for entry in entries
                    if entry.get("kind") == "technique" and isinstance(entry.get("id"), str)
                }
                reasons = {
                    entry["id"]: "tactic ID; labels.atlas accepts technique IDs only"
                    for entry in entries
                    if entry.get("kind") == "tactic" and isinstance(entry.get("id"), str)
                }
            else:
                allowed = {
                    entry["id"]
                    for entry in entries
                    if isinstance(entry.get("id"), str)
                }
                reasons = {}
            self.allowed[label] = allowed
            self.label_reasons[label] = reasons

    def _load_run_documents(self) -> None:
        for filename in (
            "threats.yaml",
            "scenarios.yaml",
            "coverage.yaml",
            "map_problems.yaml",
        ):
            path = self.run_dir / filename
            if not path.is_file():
                self.error(f"{filename}: file not found in run folder")
                self.documents[filename] = []
                continue
            try:
                self.documents[filename] = load_yaml(path)
            except Exception as exc:
                self.error(f"{filename}: cannot read YAML: {exc}")
                self.documents[filename] = []

        # Reviewer findings and responses are optional, but when findings are
        # present every finding must have a response.
        for filename in ("reviewer_findings.yaml", "reviewer_responses.yaml"):
            path = self.run_dir / filename
            if not path.is_file():
                self.documents[filename] = []
                continue
            try:
                self.documents[filename] = load_yaml(path)
            except Exception as exc:
                self.error(f"{filename}: cannot read YAML: {exc}")
                self.documents[filename] = []

    def _validate_record_list(
        self,
        document: Any,
        schema_name: str,
        filename: str,
        errors: list[str],
    ) -> list[dict[str, Any]]:
        if not isinstance(document, list):
            errors.append(f"{filename}: schema violation at <root>: expected a list")
            return []
        validator = Draft202012Validator(self.schemas[schema_name])
        items: list[dict[str, Any]] = []
        for index, item in enumerate(document):
            if not isinstance(item, dict):
                errors.append(
                    f"{filename}[{index}]: schema violation at <root>: "
                    "expected an object"
                )
                continue
            items.append(item)
            item_id = item.get("id")
            prefix = f"{filename}[{index}]"
            if isinstance(item_id, str):
                prefix += f" ({item_id})"
            for problem in sorted(
                validator.iter_errors(item),
                key=lambda error: list(error.absolute_path),
            ):
                errors.append(
                    f"{prefix}: schema violation at "
                    f"{schema_path(problem.absolute_path)}: {problem.message}"
                )
        return items

    def _validate_array(
        self,
        document: Any,
        schema_name: str,
        filename: str,
        errors: list[str],
    ) -> list[dict[str, Any]]:
        if not isinstance(document, list):
            errors.append(f"{filename}: schema violation at <root>: expected a list")
            return []
        validator = Draft202012Validator(self.schemas[schema_name])
        for problem in sorted(
            validator.iter_errors(document),
            key=lambda error: list(error.absolute_path),
        ):
            errors.append(
                f"{filename}: schema violation at "
                f"{schema_path(problem.absolute_path)}: {problem.message}"
            )
        return [item for item in document if isinstance(item, dict)]

    @staticmethod
    def _duplicate_ids(
        items: list[dict[str, Any]],
        filename: str,
        field: str,
        errors: list[str],
    ) -> None:
        seen: dict[str, int] = {}
        for index, item in enumerate(items):
            value = item.get(field)
            if not isinstance(value, str):
                continue
            if value in seen:
                errors.append(
                    f"{filename}[{index}]: duplicate ID {value!r} "
                    f"(first at index {seen[value]})"
                )
            else:
                seen[value] = index

    def _check_evidence(
        self,
        evidence: Any,
        owner: str,
        errors: list[str],
    ) -> None:
        if not isinstance(evidence, list) or self.resolved_commit is None:
            return
        for item in evidence:
            if not isinstance(item, dict):
                continue
            file_name = item.get("file")
            lines = item.get("lines")
            if not isinstance(file_name, str) or not file_name:
                continue
            if not isinstance(lines, list) or not lines:
                continue
            if not all(isinstance(line, int) and not isinstance(line, bool) for line in lines):
                continue
            if file_name not in self._evidence_cache:
                result = subprocess.run(
                    [
                        "git",
                        "-C",
                        str(self.target_repo),
                        "show",
                        f"{self.resolved_commit}:{file_name}",
                    ],
                    capture_output=True,
                    check=False,
                )
                if result.returncode != 0:
                    self._evidence_cache[file_name] = None
                else:
                    try:
                        self._evidence_cache[file_name] = result.stdout.decode(
                            "utf-8"
                        ).splitlines()
                    except UnicodeDecodeError:
                        self._evidence_cache[file_name] = None
            source_lines = self._evidence_cache[file_name]
            if source_lines is None:
                errors.append(
                    f"{owner}: code evidence file {file_name!r} is missing at "
                    f"commit {self.resolved_commit}"
                )
                continue
            start = lines[0]
            end = lines[-1] if len(lines) > 1 else start
            if start < 1 or end < start or end > len(source_lines):
                errors.append(
                    f"{owner}: code evidence {file_name}:{lines} is outside "
                    f"commit {self.resolved_commit} ({len(source_lines)} lines)"
                )

    def _valid_unconfirmed_links(
        self,
        threat: dict[str, Any],
        problems: list[dict[str, Any]],
        errors: list[str],
    ) -> set[tuple[str, str]]:
        threat_id = threat.get("id")
        links = threat.get("unconfirmed_links")
        if not isinstance(links, list):
            return set()
        confidence = threat.get("confidence")
        low_confidence = (
            isinstance(confidence, dict) and confidence.get("level") == "Low"
        )
        valid: set[tuple[str, str]] = set()
        for link in links:
            if not isinstance(link, dict):
                continue
            left = link.get("from")
            right = link.get("to")
            if not isinstance(left, str) or not isinstance(right, str):
                continue
            for map_id in (left, right):
                if map_id not in self.arch_ids:
                    errors.append(
                        f"threats.yaml ({threat_id}): unconfirmed link map ID "
                        f"{map_id!r} does not exist in Phase 1 architecture"
                    )
            named_together = any(
                isinstance(problem.get("map_ids"), list)
                and left in problem["map_ids"]
                and right in problem["map_ids"]
                for problem in problems
            )
            if not low_confidence:
                errors.append(
                    f"threats.yaml ({threat_id}): unconfirmed link "
                    f"{left!r} -> {right!r} requires confidence.level 'Low'"
                )
            if not named_together:
                errors.append(
                    f"threats.yaml ({threat_id}): unconfirmed link "
                    f"{left!r} -> {right!r} has no map_problems entry naming both IDs"
                )
            self._check_evidence(
                link.get("code_evidence"),
                f"threats.yaml ({threat_id}) unconfirmed link {left} -> {right}",
                errors,
            )
            if (
                low_confidence
                and named_together
                and left in self.arch_ids
                and right in self.arch_ids
            ):
                valid.add((left, right))
        return valid

    def validate(self, documents: dict[str, Any] | None = None) -> list[str]:
        docs = self.documents if documents is None else documents
        errors = list(self.load_errors)
        expected_ep_snk = set(self.ep_snk_ids)
        chunk_map_ids: set[str] | None = None
        if self.chunk is not None:
            entry_points = self.chunk.get("entry_points", [])
            sink_ids = self.chunk.get("sink_ids", [])
            map_ids = self.chunk.get("map_ids", [])
            if not isinstance(entry_points, list):
                errors.append("chunk: entry_points must be a list")
                entry_points = []
            if not isinstance(sink_ids, list):
                errors.append("chunk: sink_ids must be a list")
                sink_ids = []
            if not isinstance(map_ids, list):
                errors.append("chunk: map_ids must be a list")
                map_ids = []
            expected_ep_snk = {
                value
                for value in entry_points + sink_ids
                if isinstance(value, str)
            }
            chunk_map_ids = {
                value for value in map_ids if isinstance(value, str)
            }

        threats = self._validate_record_list(
            docs.get("threats.yaml"), "threat", "threats.yaml", errors
        )
        scenarios = self._validate_record_list(
            docs.get("scenarios.yaml"), "scenario", "scenarios.yaml", errors
        )
        coverage = self._validate_array(
            docs.get("coverage.yaml"), "coverage", "coverage.yaml", errors
        )
        problems = self._validate_array(
            docs.get("map_problems.yaml"),
            "map_problems",
            "map_problems.yaml",
            errors,
        )
        findings = self._validate_array(
            docs.get("reviewer_findings.yaml") or [],
            "reviewer_findings",
            "reviewer_findings.yaml",
            errors,
        )
        responses = self._validate_array(
            docs.get("reviewer_responses.yaml") or [],
            "reviewer_responses",
            "reviewer_responses.yaml",
            errors,
        )

        self._duplicate_ids(threats, "threats.yaml", "id", errors)
        self._duplicate_ids(scenarios, "scenarios.yaml", "id", errors)
        self._duplicate_ids(coverage, "coverage.yaml", "map_id", errors)
        self._duplicate_ids(problems, "map_problems.yaml", "id", errors)
        self._duplicate_ids(findings, "reviewer_findings.yaml", "id", errors)

        responded = {
            response.get("finding_id")
            for response in responses
            if isinstance(response, dict)
        }
        for finding in findings:
            finding_id = finding.get("id")
            if isinstance(finding_id, str) and finding_id not in responded:
                errors.append(
                    f"reviewer_responses.yaml: finding {finding_id!r} has no "
                    "response"
                )
        self._duplicate_ids(scenarios, "scenarios.yaml", "id", errors)
        self._duplicate_ids(coverage, "coverage.yaml", "map_id", errors)
        self._duplicate_ids(problems, "map_problems.yaml", "id", errors)

        threats_by_id: dict[str, dict[str, Any]] = {}
        for threat in threats:
            threat_id = threat.get("id")
            if isinstance(threat_id, str) and threat_id not in threats_by_id:
                threats_by_id[threat_id] = threat

        coverage_by_map: dict[str, dict[str, Any]] = {}
        for row in coverage:
            map_id = row.get("map_id")
            if isinstance(map_id, str) and map_id not in coverage_by_map:
                coverage_by_map[map_id] = row

        for threat in threats:
            threat_id = threat.get("id")
            valid_unconfirmed = self._valid_unconfirmed_links(threat, problems, errors)
            map_path = threat.get("map_path")
            if not isinstance(map_path, list):
                continue
            for map_id in map_path:
                if isinstance(map_id, str) and map_id not in self.arch_ids:
                    errors.append(
                        f"threats.yaml ({threat_id}): map ID {map_id!r} does not "
                        "exist in Phase 1 architecture"
                    )
                elif (
                    isinstance(map_id, str)
                    and chunk_map_ids is not None
                    and map_id not in chunk_map_ids
                ):
                    errors.append(
                        f"threats.yaml ({threat_id}): map ID {map_id!r} is "
                        "outside this chunk"
                    )
            for left, right in zip(map_path, map_path[1:]):
                if (
                    isinstance(left, str)
                    and isinstance(right, str)
                    and left in self.arch_ids
                    and right in self.arch_ids
                    and right not in self.adjacency.get(left, set())
                    and (left, right) not in valid_unconfirmed
                ):
                    errors.append(
                        f"threats.yaml ({threat_id}): map_path neighbours "
                        f"{left!r} and {right!r} are not linked by Phase 1 "
                        "relationships or an accepted unconfirmed link"
                    )

            labels = threat.get("labels")
            if isinstance(labels, dict):
                for label_key, values in labels.items():
                    if label_key not in self.allowed or not isinstance(values, list):
                        continue
                    for value in values:
                        if not isinstance(value, str):
                            continue
                        if value not in self.allowed[label_key]:
                            reason = self.label_reasons.get(label_key, {}).get(
                                value,
                                f"not in resources/{LABEL_RESOURCES[label_key]}/ids.yaml",
                            )
                            errors.append(
                                f"threats.yaml ({threat_id}): framework label "
                                f"{value!r} for labels.{label_key} is not allowed "
                                f"in resources ({reason})"
                            )

            expected = expected_overall(threat)
            if expected is not None and threat.get("overall") != expected:
                likelihood = threat.get("likelihood", {}).get("level")
                impact = threat.get("impact", {}).get("level")
                errors.append(
                    f"threats.yaml ({threat_id}): overall is "
                    f"{threat.get('overall')!r}, expected {expected!r} from "
                    f"likelihood={likelihood!r} and impact={impact!r}"
                )

            self._check_evidence(
                threat.get("code_evidence"),
                f"threats.yaml ({threat_id})",
                errors,
            )

            also_involves = threat.get("also_involves")
            if isinstance(also_involves, list):
                for index, item in enumerate(also_involves):
                    involved_id = item.get("id")
                    if not isinstance(involved_id, str):
                        continue
                    if involved_id not in self.ep_snk_ids:
                        errors.append(
                            f"threats.yaml ({threat_id}) also_involves[{index}]: "
                            f"{involved_id!r} is not an entry point or sink"
                        )
                    elif involved_id not in self.arch_ids:
                         errors.append(
                            f"threats.yaml ({threat_id}) also_involves[{index}]: "
                            f"{involved_id!r} does not exist in Phase 1"
                        )
                    else:
                        # Verify component is in map_path
                        involved_entry = next((e for entries in self.arch.values() for e in entries if e.get("id") == involved_id), None)
                        component_id = involved_entry.get("component") if involved_entry else None
                        if component_id and component_id not in map_path:
                            errors.append(
                                f"threats.yaml ({threat_id}) also_involves[{index}]: "
                                f"{involved_id!r} component {component_id!r} is not in map_path"
                            )

                    self._check_evidence(
                        item.get("code_evidence"),
                        f"threats.yaml ({threat_id}) also_involves[{index}] ({involved_id})",
                        errors,
                    )

        for problem in problems:
            problem_id = problem.get("id")
            map_ids = problem.get("map_ids")
            if isinstance(map_ids, list):
                for map_id in map_ids:
                    if isinstance(map_id, str) and map_id not in self.arch_ids:
                        errors.append(
                            f"map_problems.yaml ({problem_id}): map ID "
                            f"{map_id!r} does not exist in Phase 1 architecture"
                        )
            self._check_evidence(
                problem.get("code_evidence"),
                f"map_problems.yaml ({problem_id})",
                errors,
            )

        for row in coverage:
            map_id = row.get("map_id")
            if not isinstance(map_id, str):
                continue
            if map_id not in self.arch_ids:
                errors.append(
                    f"coverage.yaml: map ID {map_id!r} does not exist in "
                    "Phase 1 architecture"
                )
            elif map_id not in expected_ep_snk:
                if self.chunk is not None:
                    errors.append(
                        f"coverage.yaml: map ID {map_id!r} is not an EP or SNK "
                        "in this chunk"
                    )
                else:
                    errors.append(
                        f"coverage.yaml: map ID {map_id!r} is not an EP or SNK"
                    )

        for map_id in sorted(expected_ep_snk - set(coverage_by_map)):
            errors.append(f"coverage.yaml: missing coverage row for {map_id}")

        for threat in threats:
            threat_id = threat.get("id")
            map_path = threat.get("map_path")
            if not isinstance(threat_id, str) or not isinstance(map_path, list):
                continue

            involved_ids = [item.get("id") for item in threat.get("also_involves", []) if isinstance(item.get("id"), str)]
            for map_id in set(map_path) | set(involved_ids):
                if map_id not in expected_ep_snk:
                    continue
                row = coverage_by_map.get(map_id)
                if row is None:
                    continue
                if "no_threat_reason" in row:
                    errors.append(
                        f"coverage.yaml: {map_id} says no threat, but "
                        f"{threat_id} references it in map_path or also_involves"
                    )
                elif isinstance(row.get("threat_ids"), list) and threat_id not in row["threat_ids"]:
                    errors.append(
                        f"coverage.yaml: {map_id} does not list {threat_id}, "
                        "but the threat references it in map_path or also_involves"
                    )

        for map_id, row in coverage_by_map.items():
            threat_ids = row.get("threat_ids")
            if not isinstance(threat_ids, list):
                continue
            for threat_id in threat_ids:
                if not isinstance(threat_id, str):
                    continue
                threat = threats_by_id.get(threat_id)
                if threat is None:
                    errors.append(
                        f"coverage.yaml: {map_id} references missing threat "
                        f"{threat_id!r}"
                    )
                    continue
                map_path = threat.get("map_path", [])
                involved_ids = [item.get("id") for item in threat.get("also_involves", []) if isinstance(item, dict)]
                if map_id not in map_path and map_id not in involved_ids:
                    errors.append(
                        f"coverage.yaml: {map_id} lists {threat_id}, but it "
                        f"is not in map_path or also_involves"
                    )

        for scenario in scenarios:
            scenario_id = scenario.get("id")
            threat_ids = scenario.get("threat_ids")
            if not isinstance(threat_ids, list):
                continue
            for threat_id in threat_ids:
                if isinstance(threat_id, str) and threat_id not in threats_by_id:
                    errors.append(
                        f"scenarios.yaml ({scenario_id}): threat {threat_id!r} "
                        "does not exist"
                    )

        return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Validate Phase 2 threats, scenarios, coverage, and map problems "
            "against Phase 1, the target repository, and framework resources."
        )
    )
    parser.add_argument("architecture_dir", type=Path)
    parser.add_argument("target_repo", type=Path)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument(
        "--fill-overall",
        action="store_true",
        help="Write only corrected overall values in threats.yaml when all other rules pass.",
    )
    parser.add_argument(
        "--chunk",
        type=Path,
        default=None,
        help="Validate one chunk run directory against this chunk descriptor YAML.",
    )
    args = parser.parse_args(argv)

    chunk = None
    if args.chunk is not None:
        if not args.chunk.is_file():
            print(f"ERROR: chunk descriptor not found: {args.chunk}", file=sys.stderr)
            return 1
        try:
            chunk = yaml.safe_load(args.chunk.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"ERROR: cannot read chunk descriptor {args.chunk}: {exc}", file=sys.stderr)
            return 1
        if not isinstance(chunk, dict):
            print(f"ERROR: chunk descriptor is not a mapping: {args.chunk}", file=sys.stderr)
            return 1

    checker = Checker(
        args.architecture_dir, args.target_repo, args.run_dir, chunk=chunk
    )

    if args.fill_overall:
        threats = checker.documents.get("threats.yaml")
        if isinstance(threats, list):
            corrected = copy.deepcopy(threats)
            changed = 0
            for threat in corrected:
                if not isinstance(threat, dict):
                    continue
                expected = expected_overall(threat)
                if expected is not None and threat.get("overall") != expected:
                    threat["overall"] = expected
                    changed += 1
            trial_documents = dict(checker.documents)
            trial_documents["threats.yaml"] = corrected
            trial_errors = checker.validate(trial_documents)
            if not trial_errors:
                if changed:
                    path = args.run_dir / "threats.yaml"
                    path.write_text(
                        yaml.safe_dump(
                            corrected,
                            sort_keys=False,
                            allow_unicode=True,
                            default_flow_style=False,
                            width=1000,
                        ),
                        encoding="utf-8",
                    )
                    print(f"Filled overall for {changed} threat(s) in {path}")
                else:
                    print("All threats already have the expected overall value.")
                return 0

    errors = checker.validate()
    if errors:
        for message in errors:
            print(f"ERROR: {message}", file=sys.stderr)
        print(f"FAILED: {len(errors)} error(s)", file=sys.stderr)
        return 1
    print("OK: Phase 2 run is valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
