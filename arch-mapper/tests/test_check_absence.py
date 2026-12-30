import copy
import json
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "scripts" / "check_absence.py"
SAMPLE_SCRIPT = ROOT / "scripts" / "review_sample.py"
VALIDATE_REVIEW = ROOT / "scripts" / "validate_review.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
VALID = FIXTURES / "valid"
TARGET = FIXTURES / "target"


def load_yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def write_yaml(path: Path, document) -> None:
    path.write_text(
        yaml.safe_dump(document, sort_keys=False, default_flow_style=False, width=100),
        encoding="utf-8",
    )


def make_workspace(tmp_path: Path) -> Path:
    workspace = tmp_path / "runs" / "target"
    shutil.copytree(VALID, workspace / "architecture")
    flows = load_yaml(workspace / "architecture" / "data_flows.yaml")
    flows[0]["description"] = (
        "Credentials move with no authentication control "
        "(searched: app.py, auth.py)."
    )
    write_yaml(workspace / "architecture" / "data_flows.yaml", flows)
    return workspace


def run_check(workspace: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            sys.executable,
            str(CHECK),
            "--workspace",
            str(workspace),
            "--target",
            str(TARGET),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


def test_check_absence_records_hits_for_searched_files(tmp_path):
    workspace = make_workspace(tmp_path)

    result = run_check(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    hits_path = workspace / "review" / "absence_hits.json"
    assert hits_path.is_file()
    hits = json.loads(hits_path.read_text(encoding="utf-8"))
    assert hits
    for hit in hits:
        assert set(hit) == {"claim_id", "file", "line", "keyword"}
        assert hit["claim_id"] == "DF-01"
        assert hit["file"] in {"app.py", "auth.py"}
        assert isinstance(hit["line"], int) and hit["line"] >= 1
        assert hit["keyword"] in {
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
        }
    # auth.py line 1 mentions auth and line 4 defines login.
    assert any(
        hit["file"] == "auth.py" and hit["line"] == 1 and hit["keyword"] == "auth"
        for hit in hits
    )
    assert any(hit["keyword"] == "login" for hit in hits)


def test_check_absence_without_claims_writes_empty_hits(tmp_path):
    workspace = tmp_path / "runs" / "target"
    shutil.copytree(VALID, workspace / "architecture")

    result = run_check(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    hits = json.loads(
        (workspace / "review" / "absence_hits.json").read_text(encoding="utf-8")
    )
    assert hits == []


def test_check_absence_searches_directories(tmp_path):
    workspace = make_workspace(tmp_path)
    target = tmp_path / "target"
    shutil.copytree(TARGET, target)
    (target / "pkg").mkdir()
    (target / "pkg" / "guard.py").write_text(
        "def verify_token(value):\n    return bool(value)\n",
        encoding="utf-8",
    )
    flows = load_yaml(workspace / "architecture" / "data_flows.yaml")
    flows[0]["description"] = (
        "Credentials move with no control found (searched: pkg)."
    )
    write_yaml(workspace / "architecture" / "data_flows.yaml", flows)

    result = subprocess.run(
        [
            sys.executable,
            str(CHECK),
            "--workspace",
            str(workspace),
            "--target",
            str(target),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    hits = json.loads(
        (workspace / "review" / "absence_hits.json").read_text(encoding="utf-8")
    )
    assert hits
    assert all(hit["file"] == "pkg/guard.py" for hit in hits)
    assert any(hit["keyword"] == "verify" for hit in hits)
    assert any(hit["keyword"] == "token" for hit in hits)


def _build_sample(workspace: Path) -> dict:
    result = subprocess.run(
        [
            sys.executable,
            str(SAMPLE_SCRIPT),
            "--workspace",
            str(workspace),
            "--seed",
            "1",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return json.loads(
        (workspace / "review" / "sample.json").read_text(encoding="utf-8")
    )


def _validate_review(workspace: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            sys.executable,
            str(VALIDATE_REVIEW),
            "--target",
            str(TARGET),
            "--workspace",
            str(workspace),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


def test_absence_claim_with_hits_requires_a_verdict(tmp_path):
    workspace = make_workspace(tmp_path)
    checked = run_check(workspace)
    assert checked.returncode == 0, checked.stdout + checked.stderr
    sample = _build_sample(workspace)
    assert "DF-01" in sample["sampled_ids"]
    df_entry = next(
        item for item in sample["items"] if item["id"] == "DF-01"
    )
    assert "absence_claim" in df_entry["reasons"]

    verdicts = [
        {"id": item_id, "verdict": "true", "note": "checked"}
        for item_id in sample["sampled_ids"]
        if item_id != "DF-01"
    ]
    review = {
        "reviewer_model": "stub/reviewer",
        "blind_pass": ["stub"],
        "findings": [],
        "verdicts": verdicts,
    }
    write_yaml(workspace / "review" / "review.yaml", review)

    missing = _validate_review(workspace)
    assert missing.returncode == 1
    assert "missing verdict for absence claim with hits" in missing.stdout
    assert "DF-01" in missing.stdout

    review["verdicts"].append(
        {"id": "DF-01", "verdict": "false", "note": "control exists in searched files"}
    )
    review["findings"] = [
        {
            "id": "RV-01",
            "type": "wrong_claim",
            "target": "DF-01",
            "severity": "high",
            "evidence": {"file": "auth.py", "lines": [4, 5]},
            "explanation": "A login control exists in the searched files.",
        }
    ]
    write_yaml(workspace / "review" / "review.yaml", review)

    present = _validate_review(workspace)
    assert present.returncode == 0, present.stdout + present.stderr
    assert "Summary: 0 error(s)" in present.stdout
