import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_architecture.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
TARGET = FIXTURES / "target"
VALID = FIXTURES / "valid"
BROKEN = FIXTURES / "broken"
SURFACE = FIXTURES / "surface" / "surface.json"


def run_validator(
    architecture_dir: Path, surface: Path | None = None
) -> subprocess.CompletedProcess:
    command = [sys.executable, str(SCRIPT), str(architecture_dir), str(TARGET)]
    if surface is not None:
        command.extend(["--surface", str(surface)])
    return subprocess.run(command, capture_output=True, text=True)


def load_yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def write_yaml(path: Path, document) -> None:
    path.write_text(
        yaml.safe_dump(document, sort_keys=False, default_flow_style=False, width=100),
        encoding="utf-8",
    )


def write_surface(path: Path, items: list[dict]) -> None:
    path.write_text(json.dumps({"items": items}), encoding="utf-8")


def copy_valid(tmp_path: Path) -> Path:
    architecture_dir = tmp_path / "architecture"
    shutil.copytree(VALID, architecture_dir)
    return architecture_dir


def test_requires_two_arguments():
    result = subprocess.run(
        [sys.executable, str(SCRIPT)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "Usage:" in result.stderr
    assert "--surface" in result.stderr


def test_rejects_unknown_option():
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(VALID), str(TARGET), "--bogus"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "unknown option" in result.stderr


def test_valid_architecture_passes():
    result = run_validator(VALID)
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == "Summary: 0 error(s), 0 warning(s)"


def test_missing_architecture_file_is_an_error(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    (architecture_dir / "components.yaml").unlink()

    result = run_validator(architecture_dir)

    assert result.returncode == 1
    assert "components.yaml -: architecture file not found" in result.stdout


def test_missing_unknowns_file_is_an_error(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    (architecture_dir / "unknowns.md").unlink()

    result = run_validator(architecture_dir)

    assert result.returncode == 1
    assert "unknowns.md -: architecture file not found" in result.stdout


@pytest.mark.parametrize("content", ["", " \n\t\n"])
def test_empty_unknowns_file_is_an_error(tmp_path, content):
    architecture_dir = copy_valid(tmp_path)
    (architecture_dir / "unknowns.md").write_text(content, encoding="utf-8")

    result = run_validator(architecture_dir)

    assert result.returncode == 1
    assert "unknowns.md -: architecture file is empty" in result.stdout


def test_none_recorded_unknowns_file_passes(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    (architecture_dir / "unknowns.md").write_text("none recorded\n", encoding="utf-8")

    result = run_validator(architecture_dir)

    assert result.returncode == 0, result.stdout + result.stderr


def test_real_unknowns_file_passes_validation(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    (architecture_dir / "unknowns.md").write_text(
        "- Runtime .env values are unknown.\n", encoding="utf-8"
    )

    result = run_validator(architecture_dir)

    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize(
    "expected",
    [
        "components.yaml CMP-3: invalid id 'CMP-3'",
        "components.yaml CMP-02: duplicate id 'CMP-02'",
        "trust_boundaries.yaml TB-02: unresolved separates reference 'CMP-77'",
        "trust_boundaries.yaml TB-03: file not found under target directory: 'missing.py'",
        "trust_boundaries.yaml TB-01: duplicate id 'TB-01'",
        "trust_boundaries.yaml TB-1: invalid id 'TB-1'",
        "entry_points.yaml EP-02: unresolved component reference 'CMP-99'",
        "entry_points.yaml EP-03: unresolved component reference 'TB-01'",
        "entry_points.yaml EP-1: invalid id 'EP-1'",
        "entry_points.yaml EP-01: duplicate id 'EP-01'",
        "entry_points.yaml EP-04: missing required field 'description'",
        "entry_points.yaml EP-04: missing required field 'component'",
        "entry_points.yaml EP-04: file not found under target directory: 'missing.py'",
        "entry_points.yaml EP-05: invalid lines [9, 2] (start must be <= end)",
        "entry_points.yaml EP-06: lines [1, 99] outside file line count (5): 'auth.py'",
        "data_flows.yaml DF-02: unresolved from reference 'CMP-42'",
        "data_flows.yaml DF-03: unresolved to reference 'TB-01'",
        "data_flows.yaml DF-04: missing required field 'data'",
        "data_flows.yaml DF-05: field 'data' must be a string",
        "data_flows.yaml DF-06: unresolved crosses reference 'TB-99'",
        "data_flows.yaml DF-1: invalid id 'DF-1'",
        "data_flows.yaml DF-01: duplicate id 'DF-01'",
        "security_controls.yaml SC-02: unresolved protects reference 'DF-99'",
        "security_controls.yaml SC-03: unresolved protects reference 'TB-01'",
        "security_controls.yaml SC-04: missing required field 'protects'",
        "security_controls.yaml SC-1: invalid id 'SC-1'",
        "security_controls.yaml SC-01: duplicate id 'SC-01'",
    ],
)
def test_broken_architecture_reports_expected_error(expected):
    result = run_validator(BROKEN)

    assert result.returncode == 1
    assert expected in result.stdout


def test_broken_architecture_reports_warnings():
    result = run_validator(BROKEN)

    assert (
        "components.yaml CMP-03: component has no entry point and no data flow"
        in result.stdout
    )
    assert (
        "data_flows.yaml DF-01: data flow crosses trust boundaries [TB-01] "
        "but no security control protects it" in result.stdout
    )
    assert result.stdout.strip().endswith("error(s), 9 warning(s)")


def test_warnings_alone_do_not_fail(tmp_path):
    architecture_dir = copy_valid(tmp_path)

    components = load_yaml(architecture_dir / "components.yaml")
    components.append(
        {
            "id": "CMP-04",
            "name": "Application metrics",
            "description": "Component with no entry point or data flow.",
            "type": "internal",
            "file": "app.py",
            "lines": [1, 2],
            "basis": "observed",
        }
    )
    write_yaml(architecture_dir / "components.yaml", components)

    flows = load_yaml(architecture_dir / "data_flows.yaml")
    flows.append(
        {
            "id": "DF-03",
            "name": "Audit flow",
            "description": "Flow crosses a boundary without a control.",
            "file": "app.py",
            "lines": [10, 11],
            "from": "CMP-01",
            "to": "CMP-02",
            "data": "audit",
            "crosses": ["TB-01"],
            "basis": "observed",
        }
    )
    write_yaml(architecture_dir / "data_flows.yaml", flows)

    result = run_validator(architecture_dir)

    assert result.returncode == 0
    assert "component has no entry point and no data flow" in result.stdout
    assert "but no security control protects it" in result.stdout
    assert result.stdout.strip().endswith("Summary: 0 error(s), 2 warning(s)")


def test_missing_basis_is_an_error(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    sinks = load_yaml(architecture_dir / "sinks.yaml")
    del sinks[0]["basis"]
    write_yaml(architecture_dir / "sinks.yaml", sinks)

    result = run_validator(architecture_dir)

    assert result.returncode == 1
    assert "sinks.yaml SNK-01: missing required field 'basis'" in result.stdout


def test_invalid_basis_is_an_error(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    sinks = load_yaml(architecture_dir / "sinks.yaml")
    sinks[0]["basis"] = "guessed"
    write_yaml(architecture_dir / "sinks.yaml", sinks)

    result = run_validator(architecture_dir)

    assert result.returncode == 1
    assert (
        "sinks.yaml SNK-01: field 'basis' must be one of: observed, inferred"
        in result.stdout
    )


def test_component_type_is_required(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    components = load_yaml(architecture_dir / "components.yaml")
    del components[0]["type"]
    write_yaml(architecture_dir / "components.yaml", components)

    result = run_validator(architecture_dir)

    assert result.returncode == 1
    assert "components.yaml CMP-01: missing required field 'type'" in result.stdout


def test_component_type_must_be_valid(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    components = load_yaml(architecture_dir / "components.yaml")
    components[0]["type"] = "gateway"
    write_yaml(architecture_dir / "components.yaml", components)

    result = run_validator(architecture_dir)

    assert result.returncode == 1
    assert "components.yaml CMP-01: field 'type' must be one of:" in result.stdout


def test_external_components_may_omit_file_and_lines():
    result = run_validator(VALID)

    assert result.returncode == 0, result.stdout + result.stderr


def test_internal_components_require_file_and_lines(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    components = load_yaml(architecture_dir / "components.yaml")
    del components[0]["file"]
    del components[0]["lines"]
    write_yaml(architecture_dir / "components.yaml", components)

    result = run_validator(architecture_dir)

    assert result.returncode == 1
    assert "components.yaml CMP-01: missing required field 'file'" in result.stdout
    assert "components.yaml CMP-01: missing required field 'lines'" in result.stdout


def test_flows_may_reference_external_component_types():
    result = run_validator(VALID)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "unresolved to reference 'CMP-03'" not in result.stdout


def test_entry_point_cannot_attach_to_external_component(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    entry_points = load_yaml(architecture_dir / "entry_points.yaml")
    entry_points[0]["component"] = "CMP-03"
    write_yaml(architecture_dir / "entry_points.yaml", entry_points)

    result = run_validator(architecture_dir)

    assert result.returncode == 1
    assert (
        "entry_points.yaml EP-01: entry point component 'CMP-03' must be internal "
        "or a datastore, not an external component" in result.stdout
    )


def test_absence_claim_requires_searched_clause(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    flows = load_yaml(architecture_dir / "data_flows.yaml")
    flows[0]["description"] = "Credentials move with no authentication."
    write_yaml(architecture_dir / "data_flows.yaml", flows)

    result = run_validator(architecture_dir)

    assert result.returncode == 1
    assert (
        "data_flows.yaml DF-01: description makes an absence claim but has no "
        "'(searched: <files or dirs>)' clause" in result.stdout
    )


def test_absence_claim_with_empty_searched_clause_fails(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    flows = load_yaml(architecture_dir / "data_flows.yaml")
    flows[0]["description"] = "Credentials move with no authentication (searched: )"
    write_yaml(architecture_dir / "data_flows.yaml", flows)

    result = run_validator(architecture_dir)

    assert result.returncode == 1
    assert (
        "data_flows.yaml DF-01: '(searched: ...)' must list at least one "
        "file or directory" in result.stdout
    )


def test_absence_claim_with_searched_clause_passes(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    flows = load_yaml(architecture_dir / "data_flows.yaml")
    flows[0]["description"] = (
        "Credentials move with no authentication (searched: app.py, auth.py)."
    )
    write_yaml(architecture_dir / "data_flows.yaml", flows)

    result = run_validator(architecture_dir)

    assert result.returncode == 0, result.stdout + result.stderr


def test_surface_coverage_passes_and_prints_percentages():
    result = run_validator(VALID, SURFACE)

    assert result.returncode == 0, result.stdout + result.stderr
    assert (
        "Coverage: 2 surface item(s), 1 mapped, 1 dismissed, 0 unaccounted"
        in result.stdout
    )
    assert "Mapped by category:" in result.stdout
    assert "  sql_query: 1/1 (100.0% mapped)" in result.stdout
    assert "  env_var_read: 0/1 (0.0% mapped)" in result.stdout
    assert "share file and lines" not in result.stdout


def test_surface_items_sharing_file_and_lines_warn(tmp_path):
    surface = tmp_path / "surface.json"
    surface.write_text(
        json.dumps(
            {
                "items": [
                    {
                        "id": "SRF-001",
                        "category": "sql_query",
                        "file": "auth.py",
                        "lines": [4, 5],
                    },
                    {
                        "id": "SRF-002",
                        "category": "env_var_read",
                        "file": "auth.py",
                        "lines": [4, 5],
                    },
                ]
            }
        ),
        encoding="utf-8",
    )

    result = run_validator(VALID, surface)

    assert result.returncode == 0, result.stdout + result.stderr
    assert (
        "surface -: surface item(s) SRF-001, SRF-002 share file and lines "
        "auth.py:4-5" in result.stdout
    )
    assert (
        "accounting.yaml SNK-01: 1 of 1 mapped surface item(s) (100.0%) "
        "point to this item (more than 40%)" in result.stdout
    )
    assert result.stdout.strip().endswith("Summary: 0 error(s), 2 warning(s)")


def test_surface_coverage_requires_every_surface_id(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    accounting = load_yaml(architecture_dir / "accounting.yaml")
    write_yaml(architecture_dir / "accounting.yaml", accounting[:1])

    result = run_validator(architecture_dir, SURFACE)

    assert result.returncode == 1
    assert "accounting.yaml SRF-002: surface id is not accounted for" in result.stdout


def test_surface_coverage_rejects_duplicate_accounting(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    accounting = load_yaml(architecture_dir / "accounting.yaml")
    accounting.append(dict(accounting[0]))
    write_yaml(architecture_dir / "accounting.yaml", accounting)

    result = run_validator(architecture_dir, SURFACE)

    assert result.returncode == 1
    assert (
        "accounting.yaml SRF-001: duplicate accounting entry for 'SRF-001'"
        in result.stdout
    )


def test_surface_coverage_rejects_unknown_surface_id(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    accounting = load_yaml(architecture_dir / "accounting.yaml")
    accounting.append(
        {"surface_id": "SRF-099", "disposition": "dismissed", "reason": "unknown"}
    )
    write_yaml(architecture_dir / "accounting.yaml", accounting)

    result = run_validator(architecture_dir, SURFACE)

    assert result.returncode == 1
    assert "accounting.yaml SRF-099: unknown surface id" in result.stdout


def test_mapped_entry_requires_maps_to(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    accounting = load_yaml(architecture_dir / "accounting.yaml")
    del accounting[0]["maps_to"]
    write_yaml(architecture_dir / "accounting.yaml", accounting)

    result = run_validator(architecture_dir, SURFACE)

    assert result.returncode == 1
    assert (
        "accounting.yaml SRF-001: mapped entry requires a non-empty 'maps_to' list"
        in result.stdout
    )


def test_mapped_entry_must_reference_existing_id(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    accounting = load_yaml(architecture_dir / "accounting.yaml")
    accounting[0]["maps_to"] = ["SNK-99"]
    write_yaml(architecture_dir / "accounting.yaml", accounting)

    result = run_validator(architecture_dir, SURFACE)

    assert result.returncode == 1
    assert (
        "accounting.yaml SRF-001: unresolved maps_to reference 'SNK-99'"
        in result.stdout
    )


def test_dismissed_entry_requires_reason(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    accounting = load_yaml(architecture_dir / "accounting.yaml")
    accounting[1]["reason"] = ""
    write_yaml(architecture_dir / "accounting.yaml", accounting)

    result = run_validator(architecture_dir, SURFACE)

    assert result.returncode == 1
    assert (
        "accounting.yaml SRF-002: dismissed entry requires a non-empty 'reason'"
        in result.stdout
    )


def test_meta_file_is_required_with_surface(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    (architecture_dir / "meta.yaml").unlink()

    result = run_validator(architecture_dir, SURFACE)

    assert result.returncode == 1
    assert "meta.yaml -: architecture file not found" in result.stdout


def test_meta_requires_all_fields(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    meta = load_yaml(architecture_dir / "meta.yaml")
    del meta["mapped_at"]
    write_yaml(architecture_dir / "meta.yaml", meta)

    result = run_validator(architecture_dir, SURFACE)

    assert result.returncode == 1
    assert "meta.yaml -: missing required field 'mapped_at'" in result.stdout


def test_accounting_mismatch_when_item_file_differs(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    sinks = load_yaml(architecture_dir / "sinks.yaml")
    sinks[0]["file"] = "app.py"
    sinks[0]["lines"] = [10, 11]
    write_yaml(architecture_dir / "sinks.yaml", sinks)

    result = run_validator(architecture_dir, SURFACE)

    assert result.returncode == 1
    assert (
        "accounting.yaml SRF-001: ACCOUNTING_MISMATCH SRF-001 -> SNK-01: "
        "surface at auth.py:4-5, item at app.py:10-11" in result.stdout
    )


def test_accounting_mismatch_when_lines_do_not_overlap(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    sinks = load_yaml(architecture_dir / "sinks.yaml")
    sinks[0]["lines"] = [1, 2]
    write_yaml(architecture_dir / "sinks.yaml", sinks)

    result = run_validator(architecture_dir, SURFACE)

    assert result.returncode == 1
    assert (
        "accounting.yaml SRF-001: ACCOUNTING_MISMATCH SRF-001 -> SNK-01: "
        "surface at auth.py:4-5, item at auth.py:1-2" in result.stdout
    )


def test_accounting_match_when_item_contains_surface_lines(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    sinks = load_yaml(architecture_dir / "sinks.yaml")
    sinks[0]["lines"] = [3, 5]
    write_yaml(architecture_dir / "sinks.yaml", sinks)

    result = run_validator(architecture_dir, SURFACE)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "ACCOUNTING_MISMATCH" not in result.stdout


def test_accounting_match_when_also_location_matches(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    sinks = load_yaml(architecture_dir / "sinks.yaml")
    sinks[0]["file"] = "app.py"
    sinks[0]["lines"] = [10, 11]
    sinks[0]["also"] = {"file": "auth.py", "lines": [4, 5]}
    write_yaml(architecture_dir / "sinks.yaml", sinks)

    result = run_validator(architecture_dir, SURFACE)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "ACCOUNTING_MISMATCH" not in result.stdout


def test_accounting_external_service_is_exempt_from_location_match(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    accounting = load_yaml(architecture_dir / "accounting.yaml")
    accounting[1] = {
        "surface_id": "SRF-002",
        "disposition": "mapped",
        "maps_to": ["CMP-03"],
    }
    write_yaml(architecture_dir / "accounting.yaml", accounting)

    result = run_validator(architecture_dir, SURFACE)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "ACCOUNTING_MISMATCH" not in result.stdout


def test_warns_when_most_mapped_surfaces_point_to_one_item(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    surface = tmp_path / "surface.json"
    items = [
        {
            "id": f"SRF-{number:03d}",
            "category": "sql_query",
            "file": "auth.py",
            "lines": [4, 5],
        }
        for number in range(1, 6)
    ]
    write_surface(surface, items)
    write_yaml(
        architecture_dir / "accounting.yaml",
        [
            {
                "surface_id": item["id"],
                "disposition": "mapped",
                "maps_to": ["SNK-01"],
            }
            for item in items
        ],
    )

    result = run_validator(architecture_dir, surface)

    assert result.returncode == 0, result.stdout + result.stderr
    assert (
        "accounting.yaml SNK-01: 5 of 5 mapped surface item(s) (100.0%) "
        "point to this item (more than 40%)" in result.stdout
    )


def test_no_concentration_warning_at_exactly_forty_percent(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    sinks = load_yaml(architecture_dir / "sinks.yaml")
    sinks[0]["also"] = {"file": "auth.py", "lines": [3, 3]}
    write_yaml(architecture_dir / "sinks.yaml", sinks)

    surface = tmp_path / "surface.json"
    items = [
        {"id": "SRF-001", "category": "a", "file": "auth.py", "lines": [4, 5]},
        {"id": "SRF-002", "category": "b", "file": "auth.py", "lines": [4, 4]},
        {"id": "SRF-003", "category": "c", "file": "auth.py", "lines": [5, 5]},
        {"id": "SRF-004", "category": "d", "file": "app.py", "lines": [1, 13]},
        {"id": "SRF-005", "category": "a", "file": "auth.py", "lines": [3, 3]},
    ]
    write_surface(surface, items)
    write_yaml(
        architecture_dir / "accounting.yaml",
        [
            {"surface_id": "SRF-001", "disposition": "mapped", "maps_to": ["SNK-01"]},
            {"surface_id": "SRF-002", "disposition": "mapped", "maps_to": ["EP-01"]},
            {"surface_id": "SRF-003", "disposition": "mapped", "maps_to": ["SC-01"]},
            {"surface_id": "SRF-004", "disposition": "mapped", "maps_to": ["CMP-01"]},
            {"surface_id": "SRF-005", "disposition": "mapped", "maps_to": ["SNK-01"]},
        ],
    )

    result = run_validator(architecture_dir, surface)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "point to this item (more than 40%)" not in result.stdout
    assert result.stdout.strip().endswith("Summary: 0 error(s), 0 warning(s)")


def test_warns_when_two_items_share_file_and_lines(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    boundaries = load_yaml(architecture_dir / "trust_boundaries.yaml")
    boundaries[0]["lines"] = [1, 13]
    write_yaml(architecture_dir / "trust_boundaries.yaml", boundaries)

    result = run_validator(architecture_dir)

    assert result.returncode == 0, result.stdout + result.stderr
    assert (
        "architecture -: item(s) CMP-01, TB-01 share file and lines app.py:1-13"
        in result.stdout
    )
    assert result.stdout.strip().endswith("Summary: 0 error(s), 1 warning(s)")


def test_no_duplicate_line_warning_for_valid_architecture():
    result = run_validator(VALID)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "share file and lines" not in result.stdout


def test_workspace_mode_reads_workspace_paths(tmp_path):
    workspace = tmp_path / "runs" / "target"
    shutil.copytree(VALID, workspace / "architecture")
    (workspace / "facts").mkdir()
    shutil.copy(SURFACE, workspace / "facts" / "surface.json")

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--target",
            str(TARGET),
            "--workspace",
            str(workspace),
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "Summary: 0 error(s)" in result.stdout


def test_sink_with_no_accounting_entry_is_an_error(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    accounting = load_yaml(architecture_dir / "accounting.yaml")
    accounting[0]["maps_to"] = ["CMP-01"]
    write_yaml(architecture_dir / "accounting.yaml", accounting)

    result = run_validator(architecture_dir)

    assert result.returncode == 1
    assert "sinks.yaml SNK-01: sink SNK-01 has no accounting entry" in result.stdout


def test_two_categories_pointing_to_same_sink_is_an_error(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    surface = tmp_path / "surface.json"
    write_surface(
        surface,
        [
            {"id": "SRF-001", "category": "sql_query", "file": "auth.py", "lines": [4, 5]},
            {"id": "SRF-002", "category": "env_var_read", "file": "auth.py", "lines": [4, 5]},
        ],
    )
    write_yaml(
        architecture_dir / "accounting.yaml",
        [
            {"surface_id": "SRF-001", "disposition": "mapped", "maps_to": ["SNK-01"]},
            {"surface_id": "SRF-002", "disposition": "mapped", "maps_to": ["SNK-01"]},
        ],
    )

    result = run_validator(architecture_dir, surface)

    assert result.returncode == 1
    assert "different categories" in result.stdout
    assert "SNK-01" in result.stdout
    assert "sql_query" in result.stdout
    assert "env_var_read" in result.stdout


def test_component_anchor_without_surface_or_symbol_is_an_error(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    components = load_yaml(architecture_dir / "components.yaml")
    components[1]["lines"] = [4, 5]
    write_yaml(architecture_dir / "components.yaml", components)

    result = run_validator(architecture_dir)

    assert result.returncode == 1
    assert "components.yaml CMP-02: component line anchor" in result.stdout
    assert "auth.py:4-5" in result.stdout


def test_component_anchor_passes_with_own_surface_lines(tmp_path):
    architecture_dir = copy_valid(tmp_path)
    components = load_yaml(architecture_dir / "components.yaml")
    components[0]["name"] = "Zebra widget"
    components[0]["description"] = "Unrelated zebra widget."
    write_yaml(architecture_dir / "components.yaml", components)

    result = run_validator(architecture_dir, SURFACE)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "line anchor" not in result.stdout
