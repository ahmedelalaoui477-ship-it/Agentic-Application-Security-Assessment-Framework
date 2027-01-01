from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import make_summary  # noqa: E402
import approve_phase2  # noqa: E402
import verify_phase2  # noqa: E402
import run_phase2  # noqa: E402


def write_yaml(path: Path, document) -> None:
    path.write_text(
        yaml.safe_dump(
            document,
            sort_keys=False,
            allow_unicode=True,
            default_flow_style=False,
            width=1000,
        ),
        encoding="utf-8",
    )


def load_yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def make_progress(run_dir: Path, status: str = "complete") -> dict:
    progress = {
        "version": 1,
        "status": status,
        "started_at": "2026-12-30T00:00:00+00:00",
        "updated_at": "2026-12-30T01:00:00+00:00",
        "adapter": "opencode",
        "model_families_file": "config/model_families.local.yaml",
        "chunks": {
            "CH-01": {"status": "done", "analyst_model": "fake/analyst-a",
                      "analyst_family": "fake-a",
                      "reviewer_model": "fake/reviewer-b",
                      "reviewer_family": "fake-b",
                      "fix_rounds": 0},
        },
        "steps": [
            {"id": "CH-01:analyst", "stage": "analyst", "role": "analyst",
             "model": "fake/analyst-a", "family": "fake-a", "status": "done"},
            {"id": "CH-01:check", "stage": "check", "role": "checker",
             "model": None, "family": None, "status": "done"},
            {"id": "CH-01:blind", "stage": "blind", "role": "reviewer",
             "model": "fake/reviewer-b", "family": "fake-b", "status": "done"},
            {"id": "CH-01:verify", "stage": "verify", "role": "reviewer",
             "model": "fake/reviewer-b", "family": "fake-b", "status": "done"},
            {"id": "merge", "stage": "merge", "role": "merge",
             "model": None, "family": None, "status": "done"},
            {"id": "chain", "stage": "chain", "role": "chain",
             "model": "fake/chain-c", "family": "fake-c", "status": "done"},
            {"id": "full_check", "stage": "full_check", "role": "checker",
             "model": None, "family": None, "status": "done"},
        ],
    }
    write_yaml(run_dir / "progress.yaml", progress)
    return progress


def test_make_summary_pass(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    make_progress(run_dir, "complete")
    # full_check pass
    write_yaml(run_dir / "full_check.yaml", {"pass": True})
    (run_dir / "chunks" / "CH-01").mkdir(parents=True)
    write_yaml(run_dir / "chunks" / "CH-01" / "check.yaml", {"pass": True})
    # threats
    write_yaml(run_dir / "threats.yaml", [
        {"id": "THR-01", "title": "High threat", "attacker": "outsider",
         "overall": "High", "confidence": {"level": "High", "unknown": "none"},
         "likelihood": {"level": "High"}, "impact": {"level": "High"}},
        {"id": "THR-02", "title": "Medium threat", "attacker": "logged_in_user",
         "overall": "Medium", "confidence": {"level": "Medium", "unknown": "none"},
         "likelihood": {"level": "Medium"}, "impact": {"level": "Medium"}},
        {"id": "THR-03", "title": "Low threat", "attacker": "planted_text",
         "overall": "Low", "confidence": {"level": "Low", "unknown": "something"},
         "likelihood": {"level": "Low"}, "impact": {"level": "Low"}},
    ])
    # map problems
    write_yaml(run_dir / "map_problems.yaml", [
        {"id": "MP-01", "problem": "Missing flow DF-01",
         "map_ids": ["DF-01"], "suggested_fix": "Add DF-01",
         "code_evidence": [{"file": "app.py", "lines": [1, 1]}]},
    ])
    # no reviewer findings
    decision = make_summary.write_summary(run_dir)
    assert decision == "PASS"
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    assert "DECISION: PASS" in summary
    assert "THR-01" in summary
    assert "THR-02" in summary
    assert "THR-03" in summary
    assert "MP-01" in summary
    assert "fake/analyst-a" in summary
    assert "fake-a" in summary
    assert "Low-confidence" in summary or "low-confidence" in summary.lower()


def test_make_summary_needs_human(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    make_progress(run_dir, "needs_human")
    write_yaml(run_dir / "full_check.yaml", {"pass": True})
    decision = make_summary.write_summary(run_dir)
    assert decision == "NEEDS HUMAN"
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    assert "DECISION: NEEDS HUMAN" in summary


def test_make_summary_retest_incomplete(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    make_progress(run_dir, "running")
    decision = make_summary.write_summary(run_dir)
    assert decision == "RETEST"


def test_make_summary_retest_check_failed(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    make_progress(run_dir, "complete")
    write_yaml(run_dir / "full_check.yaml", {"pass": False})
    decision = make_summary.write_summary(run_dir)
    assert decision == "RETEST"


def test_make_summary_unresolved_findings(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    make_progress(run_dir, "complete")
    write_yaml(run_dir / "full_check.yaml", {"pass": True})
    # unresolved reviewer finding
    write_yaml(run_dir / "reviewer_findings.yaml", [
        {"id": "RV-01", "type": "missed", "threat_id": "THR-01",
         "problem": "Missing threat", "suggested_fix": "Add threat",
         "evidence": {"file": "app.py", "lines": [1, 1]}}
    ])
    decision = make_summary.write_summary(run_dir)
    assert decision == "NEEDS HUMAN"


def test_make_summary_resolved_findings(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    make_progress(run_dir, "complete")
    write_yaml(run_dir / "full_check.yaml", {"pass": True})
    write_yaml(run_dir / "reviewer_findings.yaml", [
        {"id": "RV-01", "type": "missed", "threat_id": "THR-01",
         "problem": "Missing threat", "suggested_fix": "Add threat",
         "evidence": {"file": "app.py", "lines": [1, 1]}}
    ])
    write_yaml(run_dir / "reviewer_responses.yaml", [
        {"finding_id": "RV-01", "status": "fixed", "reason": "Added threat",
         "evidence": {"file": "app.py", "lines": [1, 1]}}
    ])
    decision = make_summary.write_summary(run_dir)
    assert decision == "PASS"


def test_make_summary_top_threats_ordering(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    make_progress(run_dir, "complete")
    write_yaml(run_dir / "full_check.yaml", {"pass": True})
    # 12 threats, check only top 10 appear and ordering by overall then confidence
    threats = []
    for i in range(1, 13):
        overall = "High" if i <= 3 else ("Medium" if i <= 7 else "Low")
        conf = "High" if i % 3 == 1 else ("Medium" if i % 3 == 2 else "Low")
        threats.append({
            "id": f"THR-{i:02d}",
            "title": f"Threat {i}",
            "attacker": "outsider",
            "overall": overall,
            "confidence": {"level": conf, "unknown": "x"},
            "likelihood": {"level": overall},
            "impact": {"level": overall},
        })
    write_yaml(run_dir / "threats.yaml", threats)
    decision = make_summary.write_summary(run_dir)
    assert decision == "PASS"
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    # THR-12 (Low/Low) should not appear in top 10 threats section
    top_section = summary.split("## Map problems")[0]
    assert "THR-12" not in top_section
    # THR-01 (High/High) should be first in top threats
    assert summary.index("THR-01") < summary.index("THR-02")


def test_make_summary_no_progress(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    with pytest.raises(FileNotFoundError):
        make_summary.write_summary(run_dir)


def test_approve_phase2_pass(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    make_progress(run_dir, "complete")
    write_yaml(run_dir / "full_check.yaml", {"pass": True})
    (run_dir / "summary.md").write_text("DECISION: PASS\n", encoding="utf-8")
    code = approve_phase2.main([str(run_dir)])
    assert code == 0
    approvals = load_yaml(run_dir / "approvals.yaml")
    assert approvals["decision"] == "PASS"
    assert "file_hashes" in approvals


def test_approve_phase2_needs_human_with_note(tmp_path: Path, monkeypatch) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    make_progress(run_dir, "needs_human")
    (run_dir / "summary.md").write_text("DECISION: NEEDS HUMAN\n", encoding="utf-8")
    monkeypatch.setenv("NOTE", "reviewer disagreed on impact")
    code = approve_phase2.main([str(run_dir)])
    assert code == 0
    approvals = load_yaml(run_dir / "approvals.yaml")
    assert approvals["decision"] == "NEEDS HUMAN"
    assert approvals["note"] == "reviewer disagreed on impact"


def test_approve_phase2_needs_human_without_note_fails(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "summary.md").write_text("DECISION: NEEDS HUMAN\n", encoding="utf-8")
    code = approve_phase2.main([str(run_dir)])
    assert code != 0


def test_approve_phase2_retest_fails(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "summary.md").write_text("DECISION: RETEST\n", encoding="utf-8")
    code = approve_phase2.main([str(run_dir)])
    assert code != 0


def test_approve_phase2_no_summary_fails(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    code = approve_phase2.main([str(run_dir)])
    assert code != 0


def test_approve_phase2_already_approved_fails(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "summary.md").write_text("DECISION: PASS\n", encoding="utf-8")
    write_yaml(run_dir / "approvals.yaml", {"name": "test"})
    code = approve_phase2.main([str(run_dir)])
    assert code != 0


def test_family_override_only_for_unrecognised() -> None:
    """Family override is ignored when the model id is recognised."""
    families = run_phase2.load_family_map(
        ROOT / "config" / "model_families.local.yaml"
    )
    # "fake/analyst-a" matches alias "analyst-a" → family "fake-a"
    # Even with an override, the detected family wins.
    result = run_phase2.resolve_model_family(
        "fake/analyst-a", "some-override", families,
        ROOT / "config" / "model_families.local.yaml",
    )
    assert result == "fake-a"

    # Unrecognised model id with override → override is used.
    result = run_phase2.resolve_model_family(
        "unknown/model-x", "explicit-family", families,
        ROOT / "config" / "model_families.local.yaml",
    )
    assert result == "explicit-family"

    # Unrecognised model id without override → raises.
    with pytest.raises(run_phase2.Phase2Error):
        run_phase2.resolve_model_family(
            "unknown/model-x", None, families,
            ROOT / "config" / "model_families.local.yaml",
        )


def test_make_summary_low_confidence_items(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    make_progress(run_dir, "complete")
    write_yaml(run_dir / "full_check.yaml", {"pass": True})
    write_yaml(run_dir / "threats.yaml", [
        {"id": "THR-01", "title": "High conf threat", "attacker": "outsider",
         "overall": "High", "confidence": {"level": "High", "unknown": "none"}},
        {"id": "THR-02", "title": "Low conf threat", "attacker": "planted_text",
         "overall": "High", "confidence": {"level": "Low", "unknown": "unverified"}},
    ])
    decision = make_summary.write_summary(run_dir)
    assert decision == "PASS"
    summary = (run_dir / "summary.md").read_text(encoding="utf-8")
    assert "THR-02" in summary
    assert "unverified" in summary


def test_verify_phase2_valid_approval(tmp_path: Path) -> None:
    """A fresh approval reports valid when no files changed."""
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "summary.md").write_text("DECISION: PASS\n", encoding="utf-8")
    code = approve_phase2.main([str(run_dir)])
    assert code == 0

    code = verify_phase2.main([str(run_dir)])
    assert code == 0


def test_verify_phase2_invalid_after_file_change(tmp_path: Path) -> None:
    """Changing a file after approval makes the approval invalid."""
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "summary.md").write_text("DECISION: PASS\n", encoding="utf-8")
    (run_dir / "notes.txt").write_text("original\n", encoding="utf-8")
    code = approve_phase2.main([str(run_dir)])
    assert code == 0

    # Valid before any change
    code = verify_phase2.main([str(run_dir)])
    assert code == 0

    # Change a file
    (run_dir / "notes.txt").write_text("modified\n", encoding="utf-8")

    # Now invalid
    code = verify_phase2.main([str(run_dir)])
    assert code != 0


def test_verify_phase2_invalid_after_file_deletion(tmp_path: Path) -> None:
    """Deleting a file after approval makes the approval invalid."""
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "summary.md").write_text("DECISION: PASS\n", encoding="utf-8")
    (run_dir / "notes.txt").write_text("original\n", encoding="utf-8")
    code = approve_phase2.main([str(run_dir)])
    assert code == 0

    (run_dir / "notes.txt").unlink()

    code = verify_phase2.main([str(run_dir)])
    assert code != 0


def test_verify_phase2_invalid_after_new_file(tmp_path: Path) -> None:
    """Adding a new file after approval makes the approval invalid."""
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "summary.md").write_text("DECISION: PASS\n", encoding="utf-8")
    code = approve_phase2.main([str(run_dir)])
    assert code == 0

    (run_dir / "notes.txt").write_text("new file\n", encoding="utf-8")

    code = verify_phase2.main([str(run_dir)])
    assert code != 0


def test_verify_phase2_no_approval_fails(tmp_path: Path) -> None:
    """verify_phase2 fails when no approvals.yaml exists."""
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    code = verify_phase2.main([str(run_dir)])
    assert code != 0


def test_verify_phase2_no_run_dir_fails() -> None:
    """verify_phase2 fails when run directory does not exist."""
    code = verify_phase2.main(["/nonexistent/path"])
    assert code != 0
