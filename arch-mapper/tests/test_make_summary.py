import copy
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "make_summary.py"
CONFIG = ROOT / "config" / "gates.yaml"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
VALID = FIXTURES / "valid"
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


def resolved_finding(finding_id: str = "RV-01") -> dict:
    return {
        "id": finding_id,
        "type": "wrong_claim",
        "target": "CMP-01",
        "severity": "high",
        "evidence": {"file": "app.py", "lines": [1, 2]},
        "explanation": "The anchor was wrong and has been fixed.",
        "status": "resolved",
    }


def make_workspace(
    tmp_path: Path,
    findings: list[dict] | None = None,
    *,
    unknowns: str = "none recorded\n",
    mapper_model: str = "deepseek/deepseek-chat",
    reviewer_model: str = "qwen/qwen3-max",
    blind_pass: list | None = None,
    verdicts: list[dict] | None = None,
) -> Path:
    workspace = tmp_path / "work"
    shutil.copytree(VALID, workspace / "architecture")
    shutil.copytree(TARGET, workspace / "target")
    (workspace / "review").mkdir()
    (workspace / "facts").mkdir()
    shutil.copy(SAMPLE, workspace / "review" / "sample.json")
    shutil.copy(SURFACE, workspace / "facts" / "surface.json")

    review = copy.deepcopy(load_yaml(REVIEW))
    review["reviewer_model"] = reviewer_model
    if blind_pass is not None:
        review["blind_pass"] = blind_pass
    if verdicts is not None:
        review["verdicts"] = verdicts
    else:
        for verdict in review["verdicts"]:
            verdict["verdict"] = "true"
    if findings is not None:
        review["findings"] = findings
    write_yaml(workspace / "review" / "review.yaml", review)

    meta = load_yaml(workspace / "architecture" / "meta.yaml")
    meta["mapper_model"] = mapper_model
    write_yaml(workspace / "architecture" / "meta.yaml", meta)
    (workspace / "architecture" / "unknowns.md").write_text(
        unknowns, encoding="utf-8"
    )
    return workspace


def run_summary(
    workspace: Path,
    *,
    target: Path | None = None,
    config: Path = CONFIG,
) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--workspace",
            str(workspace),
            "--target",
            str(target or (workspace / "target")),
            "--config",
            str(config),
        ],
        capture_output=True,
        text=True,
    )


def summary_of(workspace: Path) -> str:
    return (workspace / "summary.md").read_text(encoding="utf-8")


def numbered_manual_lines(summary: str) -> list[str]:
    section = summary.split("## Read these by hand", 1)[1].split("## Numbers", 1)[0]
    return [
        line
        for line in section.splitlines()
        if line.split(".", 1)[0].strip().isdigit()
    ]


def test_summary_pass_has_one_page_structure_and_numbers(tmp_path):
    workspace = make_workspace(tmp_path, [resolved_finding()])

    result = run_summary(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    first = summary.splitlines()[0]
    assert first.startswith("DECISION: PASS — ")
    assert first.count(".") == 1
    assert "## Next step" in summary
    assert "Next step: Read items 1-" in summary
    assert "then proceed to phase 2" in summary
    assert "## Read these by hand" in summary
    assert "RV-01 -> CMP-01" in summary
    assert "app.py:1-2" in summary
    assert "fixed finding" in summary
    assert "## Numbers" in summary
    assert "- Coverage: 1 mapped / 1 dismissed / 0 unaccounted (2 surface items)" in summary
    assert "- Verdicts: 3 true / 0 false / 0 unverifiable" in summary
    assert "- Findings: 1 fixed / 0 rebutted / 0 open" in summary
    for expected in (
        "components.yaml: 3",
        "trust_boundaries.yaml: 1",
        "entry_points.yaml: 1",
        "data_flows.yaml: 2",
        "security_controls.yaml: 1",
        "sinks.yaml: 1",
        "accounting.yaml: 2",
    ):
        assert expected in summary
    assert "- Mapper: deepseek/deepseek-chat" in summary
    assert "- Reviewer: qwen/qwen3-max" in summary
    assert "- Run date: 2026-12-11" in summary
    assert "## Trust" in summary
    assert "absence claims" in summary
    assert "scanner cannot see" in summary
    assert len(numbered_manual_lines(summary)) <= 8


def test_summary_retest_when_any_gate_criterion_fails(tmp_path):
    finding = resolved_finding()
    finding["status"] = "still_open"
    finding["severity"] = "high"
    workspace = make_workspace(tmp_path, [finding])

    result = run_summary(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    assert summary.splitlines()[0].startswith("DECISION: RETEST — ")
    assert "open_high_findings" in summary.splitlines()[0]
    assert "Next step: Fix the failed gate criteria, then re-run phase 1" in summary


def test_summary_needs_human_when_models_share_family(tmp_path):
    workspace = make_workspace(
        tmp_path,
        [resolved_finding()],
        mapper_model="deepseek/deepseek-chat",
        reviewer_model="openrouter/deepseek-r1",
    )

    result = run_summary(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    first = summary.splitlines()[0]
    assert first.startswith("DECISION: NEEDS HUMAN — ")
    assert "share model family 'deepseek'" in first
    assert "Next step: Re-run with a different reviewer" in summary


def test_summary_does_not_warn_when_only_provider_is_shared(tmp_path):
    workspace = make_workspace(
        tmp_path,
        [resolved_finding()],
        mapper_model="openai/gpt-oss-120b",
        reviewer_model="openai/qwen3-max",
    )

    result = run_summary(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    assert summary.splitlines()[0].startswith("DECISION: PASS — ")
    assert "model family" not in summary.splitlines()[0]


def test_summary_needs_human_when_model_family_is_unknown(tmp_path):
    workspace = make_workspace(
        tmp_path,
        [resolved_finding()],
        mapper_model="openai/mapper-test",
        reviewer_model="qwen/qwen3-max",
    )

    result = run_summary(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    first = summary.splitlines()[0]
    assert first.startswith("DECISION: NEEDS HUMAN — ")
    assert "unknown" in first


def test_summary_needs_human_for_false_verdict(tmp_path):
    review = copy.deepcopy(load_yaml(REVIEW))
    verdicts = [
        {"id": "CMP-01", "verdict": "false", "note": "Wrong claim."},
        {"id": "SRF-002", "verdict": "true", "note": "fine"},
        {"id": "SNK-01", "verdict": "true", "note": "fine"},
    ]
    workspace = make_workspace(tmp_path, [resolved_finding()], verdicts=verdicts)
    config = tmp_path / "loose_gates.yaml"
    write_yaml(
        config,
        {
            "max_validator_errors": 0,
            "max_unaccounted": 0,
            "max_reviewer_error_rate": 1.0,
            "max_open_high_findings": 0,
            "max_open_findings_total": 0,
        },
    )

    result = run_summary(workspace, config=config)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    assert summary.splitlines()[0].startswith("DECISION: NEEDS HUMAN — ")
    assert "1 false verdict(s)" in summary.splitlines()[0]
    assert "false verdict" in summary
    assert "CMP-01 — app.py:1-13" in summary
    assert review["findings"] == []


def test_summary_needs_human_for_unverifiable_verdict(tmp_path):
    verdicts = [
        {"id": "CMP-01", "verdict": "true", "note": "fine"},
        {"id": "SRF-002", "verdict": "unverifiable", "note": "Cannot tell."},
        {"id": "SNK-01", "verdict": "true", "note": "fine"},
    ]
    workspace = make_workspace(tmp_path, [resolved_finding()], verdicts=verdicts)

    result = run_summary(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    assert summary.splitlines()[0].startswith("DECISION: NEEDS HUMAN — ")
    assert "1 unverifiable verdict(s)" in summary.splitlines()[0]
    assert "SRF-002 — app.py:1-1 — unverifiable verdict" in summary


def test_summary_needs_human_for_open_finding(tmp_path):
    finding = resolved_finding()
    finding["status"] = "still_open"
    finding["severity"] = "medium"
    workspace = make_workspace(tmp_path, [finding])

    result = run_summary(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    assert summary.splitlines()[0].startswith("DECISION: NEEDS HUMAN — ")
    assert "1 open finding(s)" in summary.splitlines()[0]
    assert "open finding (medium, wrong_claim)" in summary


def test_summary_needs_human_for_rejected_rebuttal(tmp_path):
    finding = resolved_finding()
    finding["status"] = "rebuttal_rejected"
    finding["severity"] = "medium"
    finding["note"] = "The rebuttal is wrong."
    workspace = make_workspace(tmp_path, [finding])

    result = run_summary(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    assert summary.splitlines()[0].startswith("DECISION: NEEDS HUMAN — ")
    assert "rejected rebuttal(s)" in summary.splitlines()[0]
    assert "rejected rebuttal (open finding): The rebuttal is wrong." in summary


def test_summary_does_not_flag_none_recorded_unknowns(tmp_path):
    workspace = make_workspace(
        tmp_path,
        [resolved_finding()],
        unknowns="none recorded\n",
    )

    result = run_summary(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    assert summary.splitlines()[0].startswith("DECISION: PASS — ")
    assert "unknowns.md" not in summary.splitlines()[0]


def test_summary_needs_human_when_unknowns_is_non_empty(tmp_path):
    workspace = make_workspace(
        tmp_path,
        [resolved_finding()],
        unknowns="- Runtime .env values are unknown.\n",
    )

    result = run_summary(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    assert summary.splitlines()[0].startswith("DECISION: NEEDS HUMAN — ")
    assert "unknowns.md is non-empty" in summary.splitlines()[0]


def test_summary_needs_human_for_zero_findings_and_zero_blind_differences(
    tmp_path,
):
    workspace = make_workspace(
        tmp_path,
        [],
        blind_pass=[],
    )

    result = run_summary(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    assert summary.splitlines()[0].startswith("DECISION: NEEDS HUMAN — ")
    assert (
        "reviewer produced zero findings and zero blind-pass differences"
        in summary.splitlines()[0]
    )


def test_summary_needs_human_when_scanner_has_weak_language_support(
    tmp_path,
):
    workspace = make_workspace(tmp_path, [resolved_finding()])
    (workspace / "target" / "job.js").write_text(
        "fetch('https://example.test')\n", encoding="utf-8"
    )

    result = run_summary(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    assert summary.splitlines()[0].startswith("DECISION: NEEDS HUMAN — ")
    assert "scanner covered non-Python input (js)" in summary.splitlines()[0]


def test_summary_does_not_flag_non_python_at_twenty_percent(tmp_path):
    workspace = make_workspace(tmp_path, [resolved_finding()])
    target = workspace / "target"
    for name in ("one.py", "two.py"):
        (target / name).write_text("value = 1\n", encoding="utf-8")
    (target / "job.js").write_text(
        "fetch('https://example.test')\n", encoding="utf-8"
    )

    result = run_summary(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    assert summary.splitlines()[0].startswith("DECISION: PASS — ")
    assert "scanner covered non-Python input" not in summary


def test_summary_ignores_non_source_files_for_weak_language_rule(tmp_path):
    workspace = make_workspace(tmp_path, [resolved_finding()])
    target = workspace / "target"
    (target / "Dockerfile").write_text("FROM python:3.13\n", encoding="utf-8")
    (target / "install.sh").write_text("echo hi\n", encoding="utf-8")
    (target / "config.yaml").write_text("mode: test\n", encoding="utf-8")
    (target / ".env").write_text("MODE=test\n", encoding="utf-8")
    (target / "settings.toml").write_text("mode = 'test'\n", encoding="utf-8")

    result = run_summary(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    assert summary.splitlines()[0].startswith("DECISION: PASS — ")
    assert "scanner covered non-Python input" not in summary


def test_summary_uses_scan_meta_language_counts(tmp_path):
    workspace = make_workspace(tmp_path, [resolved_finding()])
    (workspace / "target" / "job.js").write_text(
        "fetch('https://example.test')\n", encoding="utf-8"
    )
    surface_path = workspace / "facts" / "surface.json"
    surface = json.loads(surface_path.read_text(encoding="utf-8"))
    surface["meta"]["source_files_by_language"] = {"python": 4, "js": 1}
    surface_path.write_text(json.dumps(surface), encoding="utf-8")

    result = run_summary(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    assert summary.splitlines()[0].startswith("DECISION: PASS — ")
    assert "scanner covered non-Python input" not in summary


def test_summary_shows_blind_pass_gap_counts(tmp_path):
    findings = []
    for number, status in enumerate(
        ("resolved", "rebuttal_accepted", "still_open", "rebuttal_rejected"),
        start=1,
    ):
        finding = resolved_finding(f"RV-{number:02d}")
        finding.update(
            {
                "type": "gap",
                "target": "none",
                "severity": "low",
                "status": status,
            }
        )
        if status in {"rebuttal_accepted", "rebuttal_rejected"}:
            finding["note"] = "Stub rebuttal."
        findings.append(finding)
    workspace = make_workspace(tmp_path, findings)

    result = run_summary(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    assert "## Blind-pass gaps" in summary
    assert "- Found: 4" in summary
    assert "- Fixed: 1" in summary
    assert "- Rebutted: 1" in summary
    assert "- Open: 2" in summary


def test_summary_limits_manual_list_to_eight_items(tmp_path):
    findings = []
    for number in range(1, 13):
        finding = resolved_finding(f"RV-{number:02d}")
        findings.append(finding)
    workspace = make_workspace(tmp_path, findings)

    result = run_summary(workspace)

    assert result.returncode == 0, result.stdout + result.stderr
    summary = summary_of(workspace)
    assert len(numbered_manual_lines(summary)) == 8
    assert "more item(s) not listed" in summary


def test_summary_requires_a_review_file(tmp_path):
    workspace = make_workspace(tmp_path)
    (workspace / "review" / "review.yaml").unlink()

    result = run_summary(workspace)

    assert result.returncode == 1
    assert "review file not found" in result.stderr
