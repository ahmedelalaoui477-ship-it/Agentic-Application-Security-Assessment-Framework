import copy
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "gate_phase1.py"
CONFIG = ROOT / "config" / "gates.yaml"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
VALID = FIXTURES / "valid"
BROKEN = FIXTURES / "broken"
TARGET = FIXTURES / "target"
SURFACE = FIXTURES / "surface" / "surface.json"
REVIEW_FIXTURES = FIXTURES / "review"
SAMPLE = REVIEW_FIXTURES / "sample.json"
REVIEW = REVIEW_FIXTURES / "review_valid.yaml"


def load_yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def write_yaml(path: Path, document) -> None:
    path.write_text(
        yaml.safe_dump(document, sort_keys=False, default_flow_style=False, width=100),
        encoding="utf-8",
    )


def run_gate(
    *,
    architecture: Path = VALID,
    review: Path = REVIEW,
    sample: Path = SAMPLE,
    config: Path = CONFIG,
    surface: Path | None = SURFACE,
) -> subprocess.CompletedProcess:
    command = [
        sys.executable,
        str(SCRIPT),
        "--config",
        str(config),
        "--architecture",
        str(architecture),
        "--target",
        str(TARGET),
        "--review",
        str(review),
        "--sample",
        str(sample),
    ]
    if surface is not None:
        command.extend(["--surface", str(surface)])
    return subprocess.run(command, capture_output=True, text=True)


def review_with_finding(severity: str, resolved: bool | None = None) -> dict:
    review = copy.deepcopy(load_yaml(REVIEW))
    finding = {
        "id": "RV-01",
        "type": "wrong_claim",
        "target": "CMP-01",
        "severity": severity,
        "evidence": {"file": "app.py", "lines": [1, 2]},
        "explanation": "Gate fixture finding.",
    }
    if resolved is not None:
        finding["resolved"] = resolved
    review["findings"] = [finding]
    return review


def test_gate_passes_for_clean_inputs():
    result = run_gate()

    assert result.returncode == 0, result.stdout + result.stderr
    assert "validator_errors: 0 (max 0): PASS" in result.stdout
    assert "unaccounted: 0 (max 0): PASS" in result.stdout
    assert "reviewer_error_rate: 0.0000 (max 0.1000): PASS" in result.stdout
    assert "open_high_findings: 0 (max 0): PASS" in result.stdout
    assert "OVERALL: PASS" in result.stdout


def test_gate_fails_on_open_high_finding(tmp_path):
    review = review_with_finding("high")
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_gate(review=path)

    assert result.returncode == 1
    assert "open_high_findings: 1 (max 0): FAIL" in result.stdout
    assert "OVERALL: FAIL" in result.stdout


def test_gate_ignores_resolved_high_finding(tmp_path):
    review = review_with_finding("high", resolved=True)
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_gate(review=path)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "open_high_findings: 0 (max 0): PASS" in result.stdout
    assert "OVERALL: PASS" in result.stdout


def test_gate_fails_when_reviewer_error_rate_is_too_high(tmp_path):
    review = copy.deepcopy(load_yaml(REVIEW))
    review["verdicts"][0]["verdict"] = False
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_gate(review=path)

    assert result.returncode == 1
    assert "reviewer_error_rate: 0.3333 (max 0.1000): FAIL" in result.stdout
    assert "OVERALL: FAIL" in result.stdout


def test_gate_fails_on_validator_errors():
    result = run_gate(architecture=BROKEN, surface=None)

    assert result.returncode == 1
    assert "validator_errors: 30 (max 0): FAIL" in result.stdout
    assert "OVERALL: FAIL" in result.stdout


def test_gate_fails_on_unaccounted_surface_items(tmp_path):
    architecture = tmp_path / "architecture"
    shutil.copytree(VALID, architecture)
    accounting = load_yaml(architecture / "accounting.yaml")
    write_yaml(architecture / "accounting.yaml", accounting[:1])

    config = tmp_path / "gates.yaml"
    write_yaml(
        config,
        {
            "max_validator_errors": 100,
            "max_unaccounted": 0,
            "max_reviewer_error_rate": 0.10,
            "max_open_high_findings": 0,
        },
    )

    result = run_gate(architecture=architecture, config=config)

    assert result.returncode == 1
    assert "validator_errors: 1 (max 100): PASS" in result.stdout
    assert "unaccounted: 1 (max 0): FAIL" in result.stdout
    assert "OVERALL: FAIL" in result.stdout


def finding(
    finding_id: str,
    severity: str,
    status: str | None = None,
    note: str | None = None,
) -> dict:
    entry = {
        "id": finding_id,
        "type": "wrong_claim",
        "target": "CMP-01",
        "severity": severity,
        "evidence": {"file": "app.py", "lines": [1, 2]},
        "explanation": "Gate fixture finding.",
    }
    if status is not None:
        entry["status"] = status
    if note is not None:
        entry["note"] = note
    return entry


def review_with_findings(findings: list[dict]) -> dict:
    review = copy.deepcopy(load_yaml(REVIEW))
    review["findings"] = findings
    return review


def test_gate_reports_medium_and_low_open_findings_without_failing(tmp_path):
    review = review_with_findings(
        [
            finding("RV-01", "medium", "still_open"),
            finding("RV-02", "low", "still_open"),
        ]
    )
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_gate(review=path)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "open_high_findings: 0 (max 0): PASS" in result.stdout
    assert (
        "open_findings_total: 2 (high 0, medium 1, low 1) (max 0): PASS "
        "[medium/low report-only]" in result.stdout
    )
    assert "OVERALL: PASS" in result.stdout


def test_gate_fails_open_findings_total_when_high_finding_is_open(tmp_path):
    review = review_with_findings(
        [
            finding("RV-01", "high", "still_open"),
            finding("RV-02", "medium", "still_open"),
        ]
    )
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_gate(review=path)

    assert result.returncode == 1
    assert "open_high_findings: 1 (max 0): FAIL" in result.stdout
    assert (
        "open_findings_total: 2 (high 1, medium 1, low 0) (max 0): FAIL"
        in result.stdout
    )
    assert "OVERALL: FAIL" in result.stdout


def test_gate_accepts_rebuttal_accepted_finding(tmp_path):
    review = review_with_findings(
        [
            finding(
                "RV-01",
                "high",
                "rebuttal_accepted",
                "The map anchor is correct: app.py:1-2.",
            )
        ]
    )
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_gate(review=path)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "open_high_findings: 0 (max 0): PASS" in result.stdout
    assert (
        "open_findings_total: 0 (high 0, medium 0, low 0) (max 0): PASS"
        in result.stdout
    )
    assert "OVERALL: PASS" in result.stdout


def test_workspace_mode_reads_workspace_paths(tmp_path):
    workspace = tmp_path / "runs" / "target"
    shutil.copytree(VALID, workspace / "architecture")
    (workspace / "review").mkdir()
    (workspace / "facts").mkdir()
    shutil.copy(SAMPLE, workspace / "review" / "sample.json")
    shutil.copy(REVIEW, workspace / "review" / "review.yaml")
    shutil.copy(SURFACE, workspace / "facts" / "surface.json")

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--workspace",
            str(workspace),
            "--target",
            str(TARGET),
            "--config",
            str(CONFIG),
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "OVERALL: PASS" in result.stdout
