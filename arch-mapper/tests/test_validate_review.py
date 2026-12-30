import copy
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_review.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
VALID = FIXTURES / "valid"
TARGET = FIXTURES / "target"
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


def run_validator(review: Path, sample: Path = SAMPLE) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(review),
            "--architecture",
            str(VALID),
            "--target",
            str(TARGET),
            "--sample",
            str(sample),
        ],
        capture_output=True,
        text=True,
    )


def valid_review() -> dict:
    return copy.deepcopy(load_yaml(REVIEW))


def test_valid_review_passes():
    result = run_validator(REVIEW)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "Summary: 0 error(s)" in result.stdout


def test_every_sampled_id_requires_a_verdict(tmp_path):
    review = valid_review()
    review["verdicts"] = review["verdicts"][:2]
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_validator(path)

    assert result.returncode == 1
    assert "review.yaml SNK-01: missing verdict for sampled id" in result.stdout


def test_duplicate_verdict_is_an_error(tmp_path):
    review = valid_review()
    review["verdicts"].append(copy.deepcopy(review["verdicts"][0]))
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_validator(path)

    assert result.returncode == 1
    assert "review.yaml CMP-01: duplicate verdict" in result.stdout


def test_verdict_for_unsampled_id_is_an_error(tmp_path):
    review = valid_review()
    review["verdicts"].append({"id": "CMP-99", "verdict": True, "note": "extra"})
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_validator(path)

    assert result.returncode == 1
    assert (
        "review.yaml CMP-99: verdict for an id that is not in the sample"
        in result.stdout
    )


def test_false_verdict_requires_matching_finding(tmp_path):
    review = valid_review()
    review["verdicts"][0]["verdict"] = False
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_validator(path)

    assert result.returncode == 1
    assert (
        "review.yaml CMP-01: false verdict has no matching finding "
        "(finding target must match)" in result.stdout
    )


def test_false_verdict_with_matching_finding_passes(tmp_path):
    review = valid_review()
    review["verdicts"][0]["verdict"] = False
    review["findings"] = [
        {
            "id": "RV-01",
            "type": "wrong_claim",
            "target": "CMP-01",
            "severity": "high",
            "evidence": {"file": "app.py", "lines": [1, 2]},
            "explanation": "The component range includes the whole module.",
        }
    ]
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_validator(path)

    assert result.returncode == 0, result.stdout + result.stderr


def test_finding_evidence_file_must_exist(tmp_path):
    review = valid_review()
    review["findings"] = [
        {
            "id": "RV-01",
            "type": "wrong_claim",
            "target": "CMP-01",
            "severity": "medium",
            "evidence": {"file": "missing.py", "lines": [1, 1]},
            "explanation": "Evidence points at a file that does not exist.",
        }
    ]
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_validator(path)

    assert result.returncode == 1
    assert (
        "review.yaml RV-01: evidence file not found under target directory: "
        "'missing.py'" in result.stdout
    )


def test_finding_evidence_lines_must_be_within_file(tmp_path):
    review = valid_review()
    review["findings"] = [
        {
            "id": "RV-01",
            "type": "wrong_claim",
            "target": "CMP-01",
            "severity": "low",
            "evidence": {"file": "auth.py", "lines": [1, 99]},
            "explanation": "Evidence line range extends beyond the file.",
        }
    ]
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_validator(path)

    assert result.returncode == 1
    assert (
        "review.yaml RV-01: evidence lines [1, 99] outside file line count (5): "
        "'auth.py'" in result.stdout
    )


def test_explanation_is_limited_to_300_characters(tmp_path):
    review = valid_review()
    review["findings"] = [
        {
            "id": "RV-01",
            "type": "vague",
            "target": "CMP-01",
            "severity": "low",
            "evidence": {"file": "app.py", "lines": [1, 2]},
            "explanation": "x" * 301,
        }
    ]
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_validator(path)

    assert result.returncode == 1
    assert (
        "review.yaml RV-01: field 'explanation' exceeds 300 characters"
        in result.stdout
    )


def test_gap_finding_requires_none_target(tmp_path):
    review = valid_review()
    review["findings"] = [
        {
            "id": "RV-01",
            "type": "gap",
            "target": "CMP-01",
            "severity": "high",
            "evidence": {"file": "app.py", "lines": [1, 2]},
            "explanation": "Gap findings target no specific item.",
        }
    ]
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_validator(path)

    assert result.returncode == 1
    assert "review.yaml RV-01: gap findings must use target 'none'" in result.stdout


def test_schema_rejects_bad_enums_and_missing_fields(tmp_path):
    review = valid_review()
    review["reviewer_model"] = ""
    review["findings"] = [
        {
            "id": "RV-1",
            "type": "guess",
            "target": "",
            "severity": "critical",
            "evidence": {"file": "app.py", "lines": [2, 1]},
            "explanation": 7,
        }
    ]
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_validator(path)

    assert result.returncode == 1
    assert "review.yaml -: field 'reviewer_model' must be a non-empty string" in (
        result.stdout
    )
    assert "review.yaml -: finding 1 has invalid id 'RV-1' (expected RV-NN)" in (
        result.stdout
    )


def finding(**overrides) -> dict:
    entry = {
        "id": "RV-01",
        "type": "wrong_claim",
        "target": "CMP-01",
        "severity": "medium",
        "evidence": {"file": "app.py", "lines": [1, 2]},
        "explanation": "Fixture finding.",
    }
    entry.update(overrides)
    return entry


def test_reviewer_finding_statuses_are_accepted(tmp_path):
    review = valid_review()
    review["findings"] = [
        finding(id="RV-01", status="resolved"),
        finding(id="RV-02", status="still_open"),
        finding(
            id="RV-03",
            status="rebuttal_accepted",
            note="The current anchor is correct.",
        ),
        finding(
            id="RV-04",
            status="rebuttal_rejected",
            note="The rebuttal ignores the actual call site.",
        ),
    ]
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_validator(path)

    assert result.returncode == 0, result.stdout + result.stderr


def test_invalid_finding_status_is_an_error(tmp_path):
    review = valid_review()
    review["findings"] = [finding(status="fixed")]
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_validator(path)

    assert result.returncode == 1
    assert (
        "review.yaml RV-01: field 'status' must be one of: "
        "rebuttal_accepted, rebuttal_rejected, resolved, still_open"
        in result.stdout
    )


def test_rebuttal_status_requires_a_note(tmp_path):
    review = valid_review()
    review["findings"] = [finding(status="rebuttal_accepted")]
    path = tmp_path / "review.yaml"
    write_yaml(path, review)

    result = run_validator(path)

    assert result.returncode == 1
    assert (
        "review.yaml RV-01: status 'rebuttal_accepted' requires a "
        "non-empty 'note' rebuttal" in result.stdout
    )


def test_workspace_mode_reads_workspace_files(tmp_path):
    workspace = tmp_path / "runs" / "target"
    shutil.copytree(VALID, workspace / "architecture")
    (workspace / "review").mkdir()
    shutil.copy(SAMPLE, workspace / "review" / "sample.json")
    shutil.copy(REVIEW, workspace / "review" / "review.yaml")

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--workspace",
            str(workspace),
            "--target",
            str(TARGET),
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "Summary: 0 error(s)" in result.stdout
