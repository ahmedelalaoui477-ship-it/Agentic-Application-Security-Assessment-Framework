from __future__ import annotations

import copy
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "check_threats.py"
SCHEMAS = ROOT / "schemas"


def load_check_threats():
    spec = importlib.util.spec_from_file_location("check_threats", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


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


def load_yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def make_threat() -> dict:
    return {
        "id": "THR-01",
        "title": "Test threat",
        "attacker": "outsider",
        "asset": "app (CMP-01)",
        "map_path": ["EP-01", "CMP-01", "CMP-02", "SNK-01"],
        "code_evidence": [{"file": "app.py", "lines": [1, 2]}],
        "controls": [],
        "labels": {
            "stride": ["spoofing"],
            "cwe": ["CWE-79"],
            "owasp_llm": ["LLM01"],
            "owasp_agentic": ["ASI01"],
            "atlas": ["AML.T0000"],
        },
        "likelihood": {"level": "High", "reason": "Test likelihood."},
        "impact": {"level": "High", "reason": "Test impact."},
        "overall": "High",
        "confidence": {"level": "Low", "unknown": "Test unknown."},
        "status": "listed_only",
    }


def make_scenario() -> dict:
    return {
        "id": "SCN-01",
        "threat_ids": ["THR-01"],
        "preconditions": ["The test app is running."],
        "steps": ["Send the test request."],
        "success_proof": "The response contains the test marker.",
        "failure_signs": ["The request is rejected."],
        "tries": 0,
        "safety": {
            "possible_damage": "Read-only made-up test data only.",
            "reset": "No reset needed.",
        },
    }


@pytest.fixture
def valid_case(tmp_path: Path) -> dict:
    target = tmp_path / "target"
    target.mkdir()
    (target / "app.py").write_text("alpha\nbeta\ngamma\ndelta\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(target)], check=True)
    subprocess.run(["git", "-C", str(target), "add", "app.py"], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(target),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            "commit",
            "-q",
            "-m",
            "fixture",
        ],
        check=True,
    )
    commit = subprocess.check_output(
        ["git", "-C", str(target), "rev-parse", "HEAD"], text=True
    ).strip()

    architecture = tmp_path / "architecture"
    architecture.mkdir()
    write_yaml(
        architecture / "components.yaml",
        [
            {
                "id": "CMP-01",
                "name": "UI",
                "description": "Test UI.",
                "type": "internal",
                "file": "app.py",
                "lines": [1, 2],
                "basis": "observed",
            },
            {
                "id": "CMP-02",
                "name": "Service",
                "description": "Test service.",
                "type": "internal",
                "file": "app.py",
                "lines": [3, 4],
                "basis": "observed",
            },
        ],
    )
    write_yaml(
        architecture / "trust_boundaries.yaml",
        [
            {
                "id": "TB-01",
                "name": "Boundary",
                "description": "Test boundary.",
                "file": "app.py",
                "lines": [2, 2],
                "separates": ["CMP-01", "CMP-02"],
                "basis": "observed",
            }
        ],
    )
    write_yaml(
        architecture / "entry_points.yaml",
        [
            {
                "id": "EP-01",
                "name": "Input",
                "description": "Test entry point.",
                "file": "app.py",
                "lines": [1, 1],
                "component": "CMP-01",
                "basis": "observed",
            }
        ],
    )
    write_yaml(
        architecture / "sinks.yaml",
        [
            {
                "id": "SNK-01",
                "name": "Output",
                "description": "Test sink.",
                "file": "app.py",
                "lines": [4, 4],
                "component": "CMP-02",
                "basis": "observed",
            }
        ],
    )
    write_yaml(
        architecture / "data_flows.yaml",
        [
            {
                "id": "DF-01",
                "name": "Flow",
                "description": "Test flow.",
                "file": "app.py",
                "lines": [2, 3],
                "from": "CMP-01",
                "to": "CMP-02",
                "data": "test input",
                "crosses": ["TB-01"],
                "basis": "observed",
            }
        ],
    )
    write_yaml(
        architecture / "security_controls.yaml",
        [
            {
                "id": "SC-01",
                "name": "Control",
                "description": "Test control.",
                "file": "app.py",
                "lines": [2, 2],
                "protects": ["EP-01", "DF-01"],
                "basis": "observed",
            }
        ],
    )
    write_yaml(
        architecture / "meta.yaml",
        {
            "target": "targets/demo",
            "commit_or_hash": commit,
            "mapped_at": "2026-12-30",
        },
    )

    run = tmp_path / "run"
    run.mkdir()
    write_yaml(run / "threats.yaml", [make_threat()])
    write_yaml(run / "scenarios.yaml", [make_scenario()])
    write_yaml(
        run / "coverage.yaml",
        [
            {"map_id": "EP-01", "threat_ids": ["THR-01"]},
            {"map_id": "SNK-01", "threat_ids": ["THR-01"]},
        ],
    )
    write_yaml(
        run / "map_problems.yaml",
        [
            {
                "id": "MP-01",
                "problem": "The component description omits the input widget.",
                "map_ids": ["CMP-01"],
                "code_evidence": [{"file": "app.py", "lines": [1, 1]}],
                "suggested_fix": "Mention the widget in the component entry.",
            }
        ],
    )
    return {
        "architecture": architecture,
        "target": target,
        "run": run,
        "commit": commit,
    }


def run_check(case: dict, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(case["architecture"]),
            str(case["target"]),
            str(case["run"]),
            *extra,
        ],
        capture_output=True,
        text=True,
    )


def mutate_run_yaml(case: dict, filename: str, mutator) -> None:
    path = case["run"] / filename
    document = load_yaml(path)
    mutator(document)
    write_yaml(path, document)


def set_coverage_no_threat(case: dict) -> None:
    def mutate(data):
        for row in data:
            row.pop("threat_ids", None)
            row["no_threat_reason"] = "No threat references this map ID."

    mutate_run_yaml(case, "coverage.yaml", mutate)


def test_new_schemas_are_valid() -> None:
    for filename in ("coverage.schema.yaml", "map_problems.schema.yaml"):
        schema = load_yaml(SCHEMAS / filename)
        Draft202012Validator.check_schema(schema)


def test_reviewer_schemas_are_valid() -> None:
    for filename in ("reviewer_findings.schema.yaml", "reviewer_responses.schema.yaml"):
        schema = load_yaml(SCHEMAS / filename)
        Draft202012Validator.check_schema(schema)


def _reviewer_finding() -> dict:
    return {
        "id": "RV-01",
        "type": "missed",
        "threat_id": "THR-01",
        "problem": "Fake missed threat in a path.",
        "searched": "searched the target for the missing path",
        "suggested_fix": "Add the missing threat.",
    }


def test_reviewer_finding_without_response_fails(valid_case: dict) -> None:
    write_yaml(valid_case["run"] / "reviewer_findings.yaml", [_reviewer_finding()])
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "finding 'RV-01' has no response" in result.stderr


def test_reviewer_finding_with_response_passes(valid_case: dict) -> None:
    write_yaml(valid_case["run"] / "reviewer_findings.yaml", [_reviewer_finding()])
    write_yaml(
        valid_case["run"] / "reviewer_responses.yaml",
        [
            {
                "finding_id": "RV-01",
                "status": "fixed",
                "reason": "Fixed the missing threat.",
                "evidence": {"file": "app.py", "lines": [1, 1]},
            }
        ],
    )
    result = run_check(valid_case)
    assert result.returncode == 0, result.stdout + result.stderr


def test_invalid_reviewer_finding_type_fails(valid_case: dict) -> None:
    finding = _reviewer_finding()
    finding["type"] = "not-a-type"
    write_yaml(valid_case["run"] / "reviewer_findings.yaml", [finding])
    write_yaml(
        valid_case["run"] / "reviewer_responses.yaml",
        [
            {
                "finding_id": "RV-01",
                "status": "fixed",
                "reason": "Fixed.",
                "evidence": {"file": "app.py", "lines": [1, 1]},
            }
        ],
    )
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "reviewer_findings.yaml" in result.stderr


def test_valid_case_passes(valid_case: dict) -> None:
    result = run_check(valid_case)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "OK: Phase 2 run is valid" in result.stdout


def test_chunk_mode_accepts_matching_chunk(valid_case: dict) -> None:
    chunk_path = valid_case["run"] / "chunk.yaml"
    write_yaml(
        chunk_path,
        {
            "id": "CH-01",
            "entry_points": ["EP-01"],
            "sink_ids": ["SNK-01"],
            "map_ids": ["EP-01", "CMP-01", "CMP-02", "SNK-01"],
        },
    )
    result = run_check(valid_case, "--chunk", str(chunk_path))
    assert result.returncode == 0, result.stdout + result.stderr


def test_chunk_mode_rejects_map_id_outside_chunk(valid_case: dict) -> None:
    chunk_path = valid_case["run"] / "chunk.yaml"
    write_yaml(
        chunk_path,
        {
            "id": "CH-01",
            "entry_points": ["EP-01"],
            "sink_ids": ["SNK-01"],
            "map_ids": ["EP-01", "CMP-01", "CMP-02"],
        },
    )
    result = run_check(valid_case, "--chunk", str(chunk_path))
    assert result.returncode == 1
    assert "map ID 'SNK-01' is outside this chunk" in result.stderr


def test_chunk_mode_rejects_coverage_row_outside_chunk(valid_case: dict) -> None:
    chunk_path = valid_case["run"] / "chunk.yaml"
    write_yaml(
        chunk_path,
        {
            "id": "CH-01",
            "entry_points": ["EP-01"],
            "sink_ids": [],
            "map_ids": ["EP-01", "CMP-01", "CMP-02", "SNK-01"],
        },
    )
    result = run_check(valid_case, "--chunk", str(chunk_path))
    assert result.returncode == 1
    assert "coverage.yaml: map ID 'SNK-01' is not an EP or SNK in this chunk" in result.stderr


def test_cwe_1426_is_listed_exception(valid_case: dict) -> None:
    mutate_run_yaml(
        valid_case,
        "threats.yaml",
        lambda data: data[0]["labels"].update({"cwe": ["CWE-1426"]}),
    )
    result = run_check(valid_case)
    assert result.returncode == 0, result.stdout + result.stderr


def test_threat_schema_mismatch_fails(valid_case: dict) -> None:
    mutate_run_yaml(valid_case, "threats.yaml", lambda data: data[0].pop("title"))
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "threats.yaml[0] (THR-01): schema violation" in result.stderr


def test_scenario_schema_mismatch_fails(valid_case: dict) -> None:
    mutate_run_yaml(valid_case, "scenarios.yaml", lambda data: data[0].pop("success_proof"))
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "scenarios.yaml[0] (SCN-01): schema violation" in result.stderr


def test_coverage_schema_mismatch_fails(valid_case: dict) -> None:
    def mutate(data):
        data[0].pop("threat_ids")

    mutate_run_yaml(valid_case, "coverage.yaml", mutate)
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "coverage.yaml: schema violation" in result.stderr


def test_map_problems_schema_mismatch_fails(valid_case: dict) -> None:
    mutate_run_yaml(
        valid_case,
        "map_problems.yaml",
        lambda data: data[0].pop("suggested_fix"),
    )
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "map_problems.yaml: schema violation" in result.stderr


@pytest.mark.parametrize(
    "filename,mutator",
    [
        (
            "threats.yaml",
            lambda data: data.append(copy.deepcopy(data[0])),
        ),
        (
            "scenarios.yaml",
            lambda data: data.append(copy.deepcopy(data[0])),
        ),
        (
            "coverage.yaml",
            lambda data: data.append(copy.deepcopy(data[0])),
        ),
        (
            "map_problems.yaml",
            lambda data: data.append(copy.deepcopy(data[0])),
        ),
    ],
)
def test_duplicate_id_fails(valid_case: dict, filename: str, mutator) -> None:
    mutate_run_yaml(valid_case, filename, mutator)
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "duplicate ID" in result.stderr


def test_missing_map_id_in_threat_fails(valid_case: dict) -> None:
    mutate_run_yaml(
        valid_case,
        "threats.yaml",
        lambda data: data[0]["map_path"].append("CMP-99"),
    )
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "map ID 'CMP-99' does not exist in Phase 1 architecture" in result.stderr


def test_missing_map_id_in_map_problem_fails(valid_case: dict) -> None:
    mutate_run_yaml(
        valid_case,
        "map_problems.yaml",
        lambda data: data[0].update(map_ids=["CMP-99"]),
    )
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "map_problems.yaml (MP-01): map ID 'CMP-99' does not exist" in result.stderr


def test_unlinked_map_path_neighbours_fail(valid_case: dict) -> None:
    mutate_run_yaml(
        valid_case,
        "threats.yaml",
        lambda data: data[0].update(map_path=["EP-01", "CMP-02", "SNK-01"]),
    )
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "map_path neighbours 'EP-01' and 'CMP-02' are not linked" in result.stderr


def test_reverse_data_flow_is_not_linked(valid_case: dict) -> None:
    mutate_run_yaml(
        valid_case,
        "threats.yaml",
        lambda data: data[0].update(map_path=["CMP-02", "CMP-01"]),
    )
    set_coverage_no_threat(valid_case)
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "map_path neighbours 'CMP-02' and 'CMP-01' are not linked" in result.stderr


def test_reverse_entry_point_link_is_not_linked(valid_case: dict) -> None:
    mutate_run_yaml(
        valid_case,
        "threats.yaml",
        lambda data: data[0].update(map_path=["CMP-01", "EP-01"]),
    )
    mutate_run_yaml(
        valid_case,
        "coverage.yaml",
        lambda data: (
            data[0].update(threat_ids=["THR-01"]),
            data[1].pop("threat_ids"),
            data[1].update(no_threat_reason="No threat references this map ID."),
        ),
    )
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "map_path neighbours 'CMP-01' and 'EP-01' are not linked" in result.stderr


def test_reverse_sink_link_is_not_linked(valid_case: dict) -> None:
    mutate_run_yaml(
        valid_case,
        "threats.yaml",
        lambda data: data[0].update(map_path=["SNK-01", "CMP-02"]),
    )
    mutate_run_yaml(
        valid_case,
        "coverage.yaml",
        lambda data: (
            data[0].pop("threat_ids"),
            data[0].update(no_threat_reason="No threat references this map ID."),
            data[1].update(threat_ids=["THR-01"]),
        ),
    )
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "map_path neighbours 'SNK-01' and 'CMP-02' are not linked" in result.stderr


def test_security_control_link_is_removed(valid_case: dict) -> None:
    mutate_run_yaml(
        valid_case,
        "threats.yaml",
        lambda data: data[0].update(map_path=["CMP-01", "SC-01"]),
    )
    set_coverage_no_threat(valid_case)
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "map_path neighbours 'CMP-01' and 'SC-01' are not linked" in result.stderr


def make_unconfirmed_link_case(valid_case: dict) -> None:
    mutate_run_yaml(
        valid_case,
        "threats.yaml",
        lambda data: data[0].update(
            map_path=["EP-01", "CMP-01", "SNK-01"],
            confidence={"level": "Low", "unknown": "Link is not in the Phase 1 map."},
            unconfirmed_links=[
                {
                    "from": "CMP-01",
                    "to": "SNK-01",
                    "reason": "The UI can reach the sink through a path not mapped as a flow.",
                    "code_evidence": [{"file": "app.py", "lines": [1, 1]}],
                }
            ],
        ),
    )
    mutate_run_yaml(
        valid_case,
        "map_problems.yaml",
        lambda data: data[0].update(map_ids=["CMP-01", "SNK-01"]),
    )


def test_unconfirmed_link_accepted(valid_case: dict) -> None:
    make_unconfirmed_link_case(valid_case)
    result = run_check(valid_case)
    assert result.returncode == 0, result.stdout + result.stderr


def test_unconfirmed_link_requires_low_confidence(valid_case: dict) -> None:
    make_unconfirmed_link_case(valid_case)
    mutate_run_yaml(
        valid_case,
        "threats.yaml",
        lambda data: data[0].update(
            confidence={"level": "High", "unknown": "Link is not in the Phase 1 map."}
        ),
    )
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "unconfirmed link 'CMP-01' -> 'SNK-01' requires confidence.level 'Low'" in result.stderr


def test_unconfirmed_link_requires_map_problem_naming_both(valid_case: dict) -> None:
    make_unconfirmed_link_case(valid_case)
    mutate_run_yaml(
        valid_case,
        "map_problems.yaml",
        lambda data: data[0].update(map_ids=["CMP-01"]),
    )
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "unconfirmed link 'CMP-01' -> 'SNK-01' has no map_problems entry naming both IDs" in result.stderr


def test_unconfirmed_link_code_evidence_is_checked(valid_case: dict) -> None:
    make_unconfirmed_link_case(valid_case)
    mutate_run_yaml(
        valid_case,
        "threats.yaml",
        lambda data: data[0]["unconfirmed_links"][0].update(
            code_evidence=[{"file": "missing.py", "lines": [1, 1]}]
        ),
    )
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "code evidence file 'missing.py' is missing at commit" in result.stderr


def test_code_evidence_missing_at_commit_fails(valid_case: dict) -> None:
    mutate_run_yaml(
        valid_case,
        "threats.yaml",
        lambda data: data[0].update(
            code_evidence=[{"file": "missing.py", "lines": [1, 1]}]
        ),
    )
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "code evidence file 'missing.py' is missing at commit" in result.stderr


def test_code_evidence_line_outside_commit_fails(valid_case: dict) -> None:
    mutate_run_yaml(
        valid_case,
        "threats.yaml",
        lambda data: data[0].update(
            code_evidence=[{"file": "app.py", "lines": [1, 99]}]
        ),
    )
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "code evidence app.py:[1, 99] is outside commit" in result.stderr


@pytest.mark.parametrize(
    "label,value,expected",
    [
        ("cwe", "CWE-330", "mapping usage Discouraged in CWE XML"),
        ("cwe", "CWE-1041", "mapping usage Prohibited in CWE XML"),
        ("cwe", "CWE-216", "deprecated in CWE XML"),
        ("owasp_llm", "LLM99", "not in resources/owasp-llm/ids.yaml"),
        ("atlas", "AML.TA0000", "tactic ID; labels.atlas accepts technique IDs only"),
    ],
)
def test_framework_label_not_in_resources_fails(
    valid_case: dict, label: str, value: str, expected: str
) -> None:
    mutate_run_yaml(
        valid_case,
        "threats.yaml",
        lambda data: data[0]["labels"].update({label: [value]}),
    )
    result = run_check(valid_case)
    assert result.returncode == 1
    assert expected in result.stderr


def test_missing_ep_or_snk_coverage_fails(valid_case: dict) -> None:
    mutate_run_yaml(
        valid_case,
        "coverage.yaml",
        lambda data: data.pop(1),
    )
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "coverage.yaml: missing coverage row for SNK-01" in result.stderr


def test_coverage_and_threat_disagree_fails(valid_case: dict) -> None:
    mutate_run_yaml(
        valid_case,
        "threats.yaml",
        lambda data: data[0].update(map_path=["CMP-01", "CMP-02", "SNK-01"]),
    )
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "coverage.yaml: EP-01 lists THR-01" in result.stderr


def test_coverage_no_threat_while_threat_references_map_fails(valid_case: dict) -> None:
    def mutate(data):
        data[0].pop("threat_ids")
        data[0]["no_threat_reason"] = "No threat was recorded."

    mutate_run_yaml(valid_case, "coverage.yaml", mutate)
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "coverage.yaml: EP-01 says no threat, but THR-01 references it" in result.stderr


def test_scenario_missing_threat_fails(valid_case: dict) -> None:
    mutate_run_yaml(
        valid_case,
        "scenarios.yaml",
        lambda data: data[0].update(threat_ids=["THR-99"]),
    )
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "scenarios.yaml (SCN-01): threat 'THR-99' does not exist" in result.stderr


def test_overall_mismatch_fails(valid_case: dict) -> None:
    mutate_run_yaml(
        valid_case,
        "threats.yaml",
        lambda data: data[0].update(overall="Low"),
    )
    result = run_check(valid_case)
    assert result.returncode == 1
    assert "overall is 'Low', expected 'High'" in result.stderr


def test_fill_overall_writes_only_overall(valid_case: dict) -> None:
    threats_path = valid_case["run"] / "threats.yaml"
    before = load_yaml(threats_path)
    after = copy.deepcopy(before)
    after[0]["overall"] = "High"
    before[0]["overall"] = "Low"
    write_yaml(threats_path, before)
    original_other_files = {
        name: (valid_case["run"] / name).read_bytes()
        for name in ("scenarios.yaml", "coverage.yaml", "map_problems.yaml")
    }

    result = run_check(valid_case, "--fill-overall")

    assert result.returncode == 0, result.stdout + result.stderr
    assert load_yaml(threats_path) == after
    for name, content in original_other_files.items():
        assert (valid_case["run"] / name).read_bytes() == content


def test_fill_overall_does_not_write_when_other_errors_exist(valid_case: dict) -> None:
    threats_path = valid_case["run"] / "threats.yaml"
    before = load_yaml(threats_path)
    before[0]["overall"] = "Low"
    write_yaml(threats_path, before)
    mutate_run_yaml(
        valid_case,
        "scenarios.yaml",
        lambda data: data[0].update(threat_ids=["THR-99"]),
    )

    result = run_check(valid_case, "--fill-overall")

    assert result.returncode == 1
    assert load_yaml(threats_path) == before


def test_overall_scoring_matrix() -> None:
    check_threats = load_check_threats()
    cases = {
        ("High", "High"): "High",
        ("High", "Medium"): "High",
        ("Medium", "High"): "High",
        ("Medium", "Medium"): "Medium",
        ("High", "Low"): "Medium",
        ("Low", "High"): "Medium",
        ("Medium", "Low"): "Low",
        ("Low", "Medium"): "Low",
        ("Low", "Low"): "Low",
    }
    for (likelihood, impact), expected in cases.items():
        threat = {
            "likelihood": {"level": likelihood},
            "impact": {"level": impact},
        }
        assert check_threats.expected_overall(threat) == expected


def _also_involves_threat() -> dict:
    threat = make_threat()
    threat["also_involves"] = [
        {
            "id": "EP-01",
            "reason": "Entry point also reaches the asset.",
            "code_evidence": [{"file": "app.py", "lines": [1, 1]}],
        },
        {
            "id": "SNK-01",
            "reason": "Sink returns the asset.",
            "code_evidence": [{"file": "app.py", "lines": [4, 4]}],
        },
    ]
    return threat


def _also_involves_coverage() -> list:
    return [
        {"map_id": "EP-01", "threat_ids": ["THR-01"]},
        {"map_id": "SNK-01", "threat_ids": ["THR-01"]},
    ]


def test_also_involves_accepted_when_component_in_map_path(valid_case: dict) -> None:
    write_yaml(valid_case["run"] / "threats.yaml", [_also_involves_threat()])
    write_yaml(
        valid_case["run"] / "coverage.yaml", _also_involves_coverage()
    )
    result = run_check(valid_case)
    assert result.returncode == 0, result.stderr


def test_also_involves_rejected_when_component_not_in_map_path(valid_case: dict) -> None:
    threat = make_threat()
    # EP-01's component CMP-01 IS in map_path; SNK-01's component CMP-02 IS in map_path.
    # Use a threat whose map_path excludes CMP-02 so SNK-01's component is not in map_path.
    threat["map_path"] = ["EP-01", "CMP-01"]
    threat["also_involves"] = [
        {
            "id": "SNK-01",
            "reason": "Sink returns the asset.",
            "code_evidence": [{"file": "app.py", "lines": [4, 4]}],
        }
    ]
    write_yaml(valid_case["run"] / "threats.yaml", [threat])
    write_yaml(
        valid_case["run"] / "coverage.yaml",
        [{"map_id": "EP-01", "threat_ids": ["THR-01"]}],
    )
    result = run_check(valid_case)
    assert result.returncode == 1, result.stdout
    assert "component 'CMP-02'" in result.stderr


def test_also_involves_counts_for_coverage(valid_case: dict) -> None:
    write_yaml(valid_case["run"] / "threats.yaml", [_also_involves_threat()])
    write_yaml(
        valid_case["run"] / "coverage.yaml", _also_involves_coverage()
    )
    result = run_check(valid_case)
    assert result.returncode == 0, result.stderr
    # Both EP-01 and SNK-1 are covered via also_involves too.
    coverage = yaml.safe_load(
        (valid_case["run"] / "coverage.yaml").read_text(encoding="utf-8")
    )
    rows = {row["map_id"]: row for row in coverage}
    assert "EP-01" in rows and "SNK-01" in rows
    assert rows["EP-01"]["threat_ids"] == ["THR-01"]
    assert rows["SNK-01"]["threat_ids"] == ["THR-01"]


def test_coverage_threat_id_must_appear_in_map_path_or_also_involves(
    valid_case: dict,
) -> None:
    write_yaml(valid_case["run"] / "threats.yaml", [_also_involves_threat()])
    write_yaml(
        valid_case["run"] / "coverage.yaml",
        [
            {"map_id": "EP-01", "threat_ids": ["THR-01"]},
            {"map_id": "SNK-01", "threat_ids": ["THR-99"]},
        ],
    )
    result = run_check(valid_case)
    assert result.returncode == 1, result.stdout
    assert "references missing threat" in result.stderr


def test_analyst_example_passes_checker(tmp_path: Path) -> None:
    """The valid output example in agents/analyst.md must pass check_threats."""
    analyst_md = (ROOT / "agents" / "analyst.md").read_text(encoding="utf-8")
    marker = "This example must pass the checker:"
    start = analyst_md.index(marker) + len(marker)
    block = analyst_md[start:]
    fence_start = block.index("```yaml") + len("```yaml")
    fence_end = block.index("```", fence_start)
    example_yaml = block[fence_start:fence_end].strip()
    import yaml as _yaml

    example = _yaml.safe_load(example_yaml)
    assert isinstance(example, dict)
    assert "threats" in example and "coverage" in example

    # Build an architecture matching the example's IDs.
    arch = tmp_path / "architecture"
    arch.mkdir()
    target = tmp_path / "target"
    target.mkdir()
    (target / "app.py").write_text(
        "alpha\nbeta\ngamma\ndelta\n", encoding="utf-8"
    )
    subprocess.run(["git", "init", "-q", str(target)], check=True)
    subprocess.run(["git", "-C", str(target), "add", "app.py"], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(target),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            "commit",
            "-q",
            "-m",
            "fixture",
        ],
        check=True,
    )
    commit = subprocess.check_output(
        ["git", "-C", str(target), "rev-parse", "HEAD"], text=True
    ).strip()

    write_yaml(
        arch / "components.yaml",
        [
            {
                "id": "CMP-01",
                "name": "UI",
                "description": "Test UI.",
                "type": "internal",
                "file": "app.py",
                "lines": [1, 2],
                "basis": "observed",
            },
            {
                "id": "CMP-02",
                "name": "Service",
                "description": "Test service.",
                "type": "internal",
                "file": "app.py",
                "lines": [3, 4],
                "basis": "observed",
            },
        ],
    )
    write_yaml(
        arch / "entry_points.yaml",
        [
            {
                "id": "EP-01",
                "name": "Input",
                "description": "Test entry point.",
                "file": "app.py",
                "lines": [1, 1],
                "component": "CMP-01",
                "basis": "observed",
            }
        ],
    )
    write_yaml(
        arch / "data_flows.yaml",
        [
            {
                "id": "DF-01",
                "name": "Flow",
                "description": "Test flow.",
                "file": "app.py",
                "lines": [2, 3],
                "from": "CMP-01",
                "to": "CMP-02",
                "data": "test input",
                "crosses": [],
                "basis": "observed",
            }
        ],
    )
    write_yaml(
        arch / "security_controls.yaml",
        [
            {
                "id": "SC-01",
                "name": "Control",
                "description": "Test control.",
                "file": "app.py",
                "lines": [2, 2],
                "protects": ["EP-01", "DF-01"],
                "basis": "observed",
            }
        ],
    )
    write_yaml(
        arch / "sinks.yaml",
        [
            {
                "id": "SNK-01",
                "name": "Output",
                "description": "Test sink.",
                "file": "app.py",
                "lines": [4, 4],
                "component": "CMP-02",
                "basis": "observed",
            }
        ],
    )
    write_yaml(arch / "trust_boundaries.yaml", [])
    write_yaml(
        arch / "meta.yaml",
        {
            "target": "targets/demo",
            "commit_or_hash": commit,
            "mapped_at": "2026-12-30",
        },
    )

    run = tmp_path / "run"
    run.mkdir()
    # The script fills "overall" before check; do the same here.
    threats = example["threats"]
    for threat in threats:
        likelihood = threat.get("likelihood", {}).get("level")
        impact = threat.get("impact", {}).get("level")
        levels = {likelihood, impact}
        if "High" in levels and "Low" not in levels:
            threat["overall"] = "High"
        elif levels == {"Medium"} or levels == {"High", "Low"}:
            threat["overall"] = "Medium"
        else:
            threat["overall"] = "Low"
    write_yaml(run / "threats.yaml", threats)
    write_yaml(run / "scenarios.yaml", example.get("scenarios", []))
    write_yaml(run / "coverage.yaml", example["coverage"])
    write_yaml(run / "map_problems.yaml", example.get("map_problems", []))

    result = run_check(dict(architecture=arch, target=target, run=run))
    assert result.returncode == 0, result.stdout + result.stderr


