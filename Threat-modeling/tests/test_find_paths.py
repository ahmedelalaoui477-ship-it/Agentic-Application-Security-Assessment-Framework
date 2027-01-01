from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "find_paths.py"
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import find_paths  # noqa: E402


def write_yaml(path: Path, document) -> None:
    path.write_text(
        yaml.safe_dump(
            document,
            sort_keys=False,
            allow_unicode=True,
            default_flow_style=False,
            width=200,
        ),
        encoding="utf-8",
    )


def load_check_threats():
    spec = importlib.util.spec_from_file_location(
        "check_threats_for_paths", SCRIPTS / "check_threats.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def small_architecture(tmp_path: Path) -> Path:
    architecture = tmp_path / "architecture"
    architecture.mkdir()
    write_yaml(
        architecture / "components.yaml",
        [
            {"id": "CMP-01", "name": "UI", "type": "internal"},
            {"id": "CMP-02", "name": "Service", "type": "internal"},
            {"id": "CMP-03", "name": "Store", "type": "datastore"},
            {"id": "CMP-04", "name": "Alternate", "type": "internal"},
            {
                "id": "CMP-05",
                "name": "Sensitive Vault",
                "type": "internal",
            },
        ],
    )
    write_yaml(
        architecture / "entry_points.yaml",
        [{"id": "EP-01", "component": "CMP-01"}],
    )
    write_yaml(
        architecture / "sinks.yaml",
        [{"id": "SNK-01", "component": "CMP-02"}],
    )
    write_yaml(
        architecture / "data_flows.yaml",
        [
            {"id": "DF-01", "from": "CMP-01", "to": "CMP-02"},
            {"id": "DF-02", "from": "CMP-02", "to": "CMP-03"},
            {"id": "DF-03", "from": "CMP-03", "to": "CMP-02"},
            {"id": "DF-04", "from": "CMP-01", "to": "CMP-04"},
            {"id": "DF-05", "from": "CMP-04", "to": "CMP-02"},
            {"id": "DF-06", "from": "CMP-01", "to": "CMP-05"},
        ],
    )
    write_yaml(architecture / "trust_boundaries.yaml", [])
    write_yaml(architecture / "security_controls.yaml", [])
    return architecture


def test_find_paths_groups_and_counts(small_architecture: Path) -> None:
    result = find_paths.find_paths(small_architecture, 20, 1000, 10000)
    assert result["total_paths"] == 5
    groups = {
        (group["start"], group["end"]): group
        for group in result["groups"]
    }
    assert groups[("EP-01", "SNK-01")]["count"] == 2
    assert groups[("EP-01", "SNK-01")]["shortest"] == [
        "EP-01",
        "CMP-01",
        "CMP-02",
        "SNK-01",
    ]
    assert groups[("EP-01", "CMP-03")]["count"] == 2
    assert groups[("CMP-03", "SNK-01")]["count"] == 1
    assert all(
        len(group["shortest"]) == len(set(group["shortest"]))
        for group in result["groups"]
    )


def test_find_paths_reports_missing_sensitive_marker_and_does_not_guess(
    small_architecture: Path,
) -> None:
    result = find_paths.find_paths(small_architecture, 20, 1000, 10000)
    assert any("sensitive data" in item for item in result["missing_fields"])
    assert result["ends"]["sensitive"] == []
    assert "CMP-05" not in result["ends"]["sensitive"]


def test_find_paths_uses_explicit_sensitive_marker(
    small_architecture: Path,
) -> None:
    components_path = small_architecture / "components.yaml"
    components = yaml.safe_load(components_path.read_text(encoding="utf-8"))
    components[4]["sensitive"] = True
    write_yaml(components_path, components)

    result = find_paths.find_paths(small_architecture, 20, 1000, 10000)
    assert "CMP-05" in result["ends"]["sensitive"]
    assert any(
        group["end"] == "CMP-05" and group["shortest"] == ["EP-01", "CMP-01", "CMP-05"]
        for group in result["groups"]
    )
    assert not any("sensitive data" in item for item in result["missing_fields"])


def test_find_paths_reports_limit_cut(small_architecture: Path) -> None:
    result = find_paths.find_paths(small_architecture, 20, 1, 10000)
    group = next(
        group
        for group in result["groups"]
        if group["start"] == "EP-01" and group["end"] == "SNK-01"
    )
    assert group["count"] == 1
    assert group["truncated"] is True
    assert "max_paths_per_pair" in group["cut_reasons"]
    assert any(
        item["start"] == "EP-01"
        and item["end"] == "SNK-01"
        and item["reason"] == "max_paths_per_pair"
        for item in result["cut"]
    )


def test_find_paths_cli_writes_candidate_paths(
    small_architecture: Path, tmp_path: Path
) -> None:
    run = tmp_path / "run"
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(small_architecture), str(run)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert (run / "candidate_paths.yaml").is_file()
    data = yaml.safe_load((run / "candidate_paths.yaml").read_text(encoding="utf-8"))
    assert data["total_paths"] == 5
    assert data["groups"]


def test_find_paths_and_check_threats_share_link_code() -> None:
    check_threats = load_check_threats()
    assert (
        find_paths.build_directed_links
        is check_threats.build_directed_links
    )
