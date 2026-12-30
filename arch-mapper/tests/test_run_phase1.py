import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_phase1.py"
GATE_CONFIG = ROOT / "config" / "gates.yaml"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
TARGET = FIXTURES / "target"
ARCH_SOURCE = FIXTURES / "phase1" / "architecture"
BROKEN_SOURCE = FIXTURES / "broken"
STUB = FIXTURES / "phase1" / "opencode_stub.py"

MAPPER_MODEL = "deepseek/deepseek-chat"
REVIEWER_MODEL = "qwen/qwen3-max"


def make_workspace(tmp_path: Path, extra_env: dict | None = None):
    workspace = tmp_path / "work"
    workspace.mkdir()
    (workspace / "config").mkdir()
    (workspace / "config" / "gates.yaml").write_text(
        GATE_CONFIG.read_text(encoding="utf-8"),
        encoding="utf-8",
    )

    environment = os.environ.copy()
    environment.update(
        {
            "STUB_ARCH_SOURCE": str(ARCH_SOURCE),
            "STUB_BROKEN_ARCH_SOURCE": str(BROKEN_SOURCE),
            "STUB_INVOCATIONS": str(workspace / "invocations.log"),
            "STUB_STATE_DIR": str(workspace / ".stub"),
        }
    )
    if extra_env:
        environment.update(extra_env)
    return workspace, environment


def run_phase1(
    workspace: Path,
    environment: dict,
    *,
    mapper_model: str | None = MAPPER_MODEL,
    reviewer_model: str | None = REVIEWER_MODEL,
    workspace_arg: Path | str | None = "auto",
    fresh: bool = False,
    gates_config: Path | None = None,
    target: Path | None = None,
) -> subprocess.CompletedProcess:
    command = [
        sys.executable,
        str(SCRIPT),
        "--target",
        str(target or TARGET),
        "--gates-config",
        str(gates_config or (workspace / "config" / "gates.yaml")),
        "--opencode",
        str(STUB),
    ]
    if workspace_arg == "auto":
        command += ["--workspace", str(workspace)]
    elif workspace_arg is not None:
        command += ["--workspace", str(workspace_arg)]
    if mapper_model is not None:
        command += ["--mapper-model", mapper_model]
    if reviewer_model is not None:
        command += ["--reviewer-model", reviewer_model]
    if fresh:
        command.append("--fresh")
    return subprocess.run(
        command,
        cwd=workspace,
        env=environment,
        capture_output=True,
        text=True,
    )


def invocations(workspace: Path) -> list[dict]:
    path = workspace / "invocations.log"
    if not path.is_file():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def read_yaml(path: Path) -> dict:
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(document, dict)
    return document


def make_gap_target(tmp_path: Path) -> Path:
    target = tmp_path / "gap_target"
    shutil.copytree(TARGET, target)
    (target / "extra.py").write_text(
        "def helper(value):\n    return value\n# note\n",
        encoding="utf-8",
    )
    return target


def test_phase1_runs_fix_loop_and_resumes(tmp_path):
    workspace, environment = make_workspace(
        tmp_path, {"STUB_OPEN_FINDING_ONCE": "1"}
    )

    result = run_phase1(workspace, environment)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "open_high_findings: 1 (max 0): FAIL" in result.stdout
    assert "OVERALL: PASS" in result.stdout
    assert "PHASE1: PASS" in result.stdout

    assert (workspace / "facts" / "surface.json").is_file()
    assert (workspace / "architecture" / "accounting.yaml").is_file()
    assert (workspace / "review" / "blind.yaml").is_file()
    assert (workspace / "review" / "sample.json").is_file()
    assert (workspace / "review" / "review.yaml").is_file()
    assert (workspace / ".state" / "phase1.json").is_file()

    calls = invocations(workspace)
    assert len(calls) == 5
    assert sum(call["agent"] == "mapper" for call in calls) == 2
    assert sum(call["agent"] == "reviewer" for call in calls) == 3
    assert calls[0]["agent"] == "mapper"
    assert "/map" in calls[0]["prompt"]
    assert f"--workspace {workspace}" in calls[0]["prompt"]
    assert any("/review-blind" in call["prompt"] for call in calls)
    assert all(
        f"--workspace {workspace}" in call["prompt"] for call in calls
    )
    review_checks = [
        call for call in calls if "/review-check" in call["prompt"]
    ]
    assert len(review_checks) == 2
    assert "Re-check only these finding targets:" in review_checks[1]["prompt"]

    mapper_calls = [call for call in calls if call["agent"] == "mapper"]
    reviewer_calls = [call for call in calls if call["agent"] == "reviewer"]
    assert {call["model"] for call in mapper_calls} == {MAPPER_MODEL}
    assert {call["model"] for call in reviewer_calls} == {REVIEWER_MODEL}

    meta = read_yaml(workspace / "architecture" / "meta.yaml")
    assert meta["mapper_model"] == MAPPER_MODEL
    review = read_yaml(workspace / "review" / "review.yaml")
    assert review["reviewer_model"] == REVIEWER_MODEL

    logs = sorted((workspace / "logs").glob("*.log"))
    assert len(logs) == 5
    assert all("timestamp:" in log.read_text(encoding="utf-8") for log in logs)

    state = json.loads(
        (workspace / ".state" / "phase1.json").read_text(encoding="utf-8")
    )
    for step in (
        "surface_scan",
        "mapper",
        "validate_architecture",
        "review_sample",
        "review_blind",
        "review_check",
        "validate_review",
        "gate",
    ):
        assert state["steps"][step]["status"] == "done"

    before = len(calls)
    refused = run_phase1(workspace, environment)

    assert refused.returncode == 2
    assert "complete phase1 checkpoint" in refused.stderr
    assert len(invocations(workspace)) == before


def test_phase1_default_workspace_is_derived_from_target_name(tmp_path):
    workspace, environment = make_workspace(tmp_path)

    result = run_phase1(workspace, environment, workspace_arg=None)

    assert result.returncode == 0, result.stdout + result.stderr
    derived = workspace / "runs" / TARGET.name
    assert (derived / "facts" / "surface.json").is_file()
    assert (derived / "architecture" / "meta.yaml").is_file()
    assert (derived / "review" / "review.yaml").is_file()
    assert (derived / ".state" / "phase1.json").is_file()
    assert (derived / "logs").is_dir()


def test_phase1_refuses_complete_workspace_unless_fresh(tmp_path):
    workspace, environment = make_workspace(tmp_path)

    first = run_phase1(workspace, environment)
    assert first.returncode == 0, first.stdout + first.stderr
    before = len(invocations(workspace))

    refused = run_phase1(workspace, environment)
    assert refused.returncode == 2
    assert "complete phase1 checkpoint" in refused.stderr
    assert "--fresh" in refused.stderr
    assert len(invocations(workspace)) == before

    fresh = run_phase1(
        workspace,
        environment,
        fresh=True,
        gates_config=ROOT / "config" / "gates.yaml",
    )
    assert fresh.returncode == 0, fresh.stdout + fresh.stderr
    assert "archived" in fresh.stdout

    archives = sorted(
        path for path in tmp_path.glob("work.*") if path.is_dir()
    )
    assert len(archives) == 1
    assert (archives[0] / ".state" / "phase1.json").is_file()
    assert (archives[0] / "invocations.log").is_file()
    assert len(invocations(workspace)) == before


def test_phase1_requires_both_model_arguments(tmp_path):
    workspace, environment = make_workspace(tmp_path)

    missing_mapper = run_phase1(
        workspace, environment, mapper_model=None
    )
    assert missing_mapper.returncode == 2
    assert "usage:" in missing_mapper.stderr.lower()
    assert "--mapper-model" in missing_mapper.stderr

    missing_reviewer = run_phase1(
        workspace, environment, reviewer_model=None
    )
    assert missing_reviewer.returncode == 2
    assert "usage:" in missing_reviewer.stderr.lower()
    assert "--reviewer-model" in missing_reviewer.stderr

    empty_model = run_phase1(workspace, environment, mapper_model="  ")
    assert empty_model.returncode == 2
    assert "MAPPER=" in empty_model.stderr
    assert not (workspace / ".state" / "phase1.json").exists()


def test_phase1_does_not_warn_when_only_provider_is_shared(tmp_path):
    workspace, environment = make_workspace(tmp_path)

    result = run_phase1(
        workspace,
        environment,
        mapper_model="openai/gpt-oss-120b",
        reviewer_model="openai/qwen3-max",
    )

    assert result.returncode == 0, result.stdout + result.stderr
    combined = result.stdout + result.stderr
    assert "WARNING" not in combined


def test_phase1_warns_when_models_share_family(tmp_path):
    workspace, environment = make_workspace(tmp_path)

    result = run_phase1(
        workspace,
        environment,
        mapper_model="deepseek/deepseek-chat",
        reviewer_model="openrouter/deepseek-r1",
    )

    assert result.returncode == 0, result.stdout + result.stderr
    combined = result.stdout + result.stderr
    assert "WARNING" in combined
    assert "share model family 'deepseek'" in combined
    assert "may not be independent" in combined


def test_phase1_warns_when_model_family_is_unknown(tmp_path):
    workspace, environment = make_workspace(tmp_path)

    result = run_phase1(
        workspace,
        environment,
        mapper_model="openai/mapper-test",
        reviewer_model="qwen/qwen3-max",
    )

    assert result.returncode == 0, result.stdout + result.stderr
    combined = result.stdout + result.stderr
    assert "WARNING" in combined
    assert "unknown" in combined
    assert "may not be independent" in combined


def test_phase1_rate_limit_saves_checkpoint_and_exits_3(tmp_path):
    workspace, environment = make_workspace(
        tmp_path, {"STUB_RATE_LIMIT_MAPPER": "1"}
    )

    result = run_phase1(workspace, environment)

    assert result.returncode == 3, result.stdout + result.stderr
    combined = result.stdout + result.stderr
    assert "rate limit in stage 'mapper-map'" in combined
    assert (
        "Re-run the same command with a different MAPPER= or REVIEWER= "
        "to resume" in combined
    )

    state = json.loads(
        (workspace / ".state" / "phase1.json").read_text(encoding="utf-8")
    )
    assert state["steps"]["surface_scan"]["status"] == "done"
    assert "mapper" not in state["steps"]
    assert not (workspace / "architecture" / "meta.yaml").exists()


def test_phase1_resumes_after_rate_limit_with_changed_models(tmp_path):
    workspace, environment = make_workspace(
        tmp_path, {"STUB_RATE_LIMIT_REVIEWER": "1"}
    )

    first = run_phase1(
        workspace,
        environment,
        mapper_model="deepseek/deepseek-first",
        reviewer_model="qwen/qwen-first",
    )

    assert first.returncode == 3, first.stdout + first.stderr
    combined = first.stdout + first.stderr
    assert "rate limit in stage 'reviewer-blind'" in combined
    assert (
        "Re-run the same command with a different MAPPER= or REVIEWER= "
        "to resume" in combined
    )
    state = json.loads(
        (workspace / ".state" / "phase1.json").read_text(encoding="utf-8")
    )
    assert state["steps"]["mapper"]["status"] == "done"
    assert state["steps"]["validate_architecture"]["status"] == "done"
    assert state["steps"]["review_sample"]["status"] == "done"
    assert "review_blind" not in state["steps"]

    resumed = run_phase1(
        workspace,
        environment,
        mapper_model="deepseek/deepseek-second",
        reviewer_model="qwen/qwen-second",
    )

    assert resumed.returncode == 0, resumed.stdout + resumed.stderr
    assert "map: already complete" in resumed.stdout
    assert "validate architecture: already complete" in resumed.stdout
    assert "review sample: already complete" in resumed.stdout
    assert "PHASE1: PASS" in resumed.stdout

    calls = invocations(workspace)
    mapper_calls = [call for call in calls if call["agent"] == "mapper"]
    reviewer_calls = [call for call in calls if call["agent"] == "reviewer"]
    assert len(mapper_calls) == 1
    assert mapper_calls[0]["model"] == "deepseek/deepseek-first"
    assert reviewer_calls[0]["model"] == "qwen/qwen-first"
    assert reviewer_calls[0]["prompt"].startswith("/review-blind")
    assert all(
        call["model"] == "qwen/qwen-second"
        for call in reviewer_calls[1:]
    )

    meta = read_yaml(workspace / "architecture" / "meta.yaml")
    assert meta["mapper_model"] == "deepseek/deepseek-first"
    review = read_yaml(workspace / "review" / "review.yaml")
    assert review["reviewer_model"] == "qwen/qwen-second"


def test_phase1_retries_mapper_with_validation_errors(tmp_path):
    workspace, environment = make_workspace(
        tmp_path, {"STUB_BROKEN_MAPPER_ONCE": "1"}
    )

    result = run_phase1(workspace, environment)

    assert result.returncode == 0, result.stdout + result.stderr
    mapper_calls = [
        call for call in invocations(workspace) if call["agent"] == "mapper"
    ]
    assert len(mapper_calls) == 2
    assert "Fix these validate_architecture.py errors:" in mapper_calls[1][
        "prompt"
    ]
    assert all(call["model"] == MAPPER_MODEL for call in mapper_calls)
    assert "PHASE1: PASS" in result.stdout


def test_phase1_fix_round_resolves_finding_and_writes_summary(tmp_path):
    workspace, environment = make_workspace(
        tmp_path, {"STUB_OPEN_FINDING_ONCE": "1"}
    )

    result = run_phase1(workspace, environment)

    assert result.returncode == 0, result.stdout + result.stderr
    review = read_yaml(workspace / "review" / "review.yaml")
    assert review["findings"][0]["status"] == "resolved"

    state = json.loads(
        (workspace / ".state" / "phase1.json").read_text(encoding="utf-8")
    )
    changed = state["steps"]["fix_round_1"]["changed"]
    assert "CMP-01" in changed

    summary = (workspace / "summary.md").read_text(encoding="utf-8")
    assert summary.splitlines()[0].startswith("DECISION: PASS")
    assert "## Read these by hand" in summary
    assert "RV-01 -> SNK-01" in summary
    assert "fixed finding" in summary
    assert "- Findings: 1 fixed / 0 rebutted / 0 open" in summary

    assert "summary:" in result.stdout
    for line in summary.splitlines()[:12]:
        assert line in result.stdout
    assert "## Trust" not in result.stdout

    calls = invocations(workspace)
    rechecks = [
        call
        for call in calls
        if "Re-check only these finding targets:" in call["prompt"]
    ]
    assert len(rechecks) == 1
    assert "Architecture items changed by the mapper: CMP-01" in (
        rechecks[0]["prompt"]
    )


def test_phase1_accepts_mapper_rebuttal(tmp_path):
    workspace, environment = make_workspace(
        tmp_path,
        {"STUB_OPEN_FINDING_ONCE": "1", "STUB_FIX_MODE": "rebuttal"},
    )

    result = run_phase1(workspace, environment)

    assert result.returncode == 0, result.stdout + result.stderr
    review = read_yaml(workspace / "review" / "review.yaml")
    finding = review["findings"][0]
    assert finding["status"] == "rebuttal_accepted"
    assert "Stub rebuttal" in finding["note"]

    state = json.loads(
        (workspace / ".state" / "phase1.json").read_text(encoding="utf-8")
    )
    assert state["steps"]["fix_round_1"]["changed"] == []

    components = yaml.safe_load(
        (workspace / "architecture" / "components.yaml").read_text(
            encoding="utf-8"
        )
    )
    assert "(stub fix)" not in components[0]["description"]

    summary = (workspace / "summary.md").read_text(encoding="utf-8")
    assert summary.splitlines()[0].startswith("DECISION: PASS")
    assert "accepted rebuttal" in summary
    assert "Stub rebuttal" in summary
    assert "- Findings: 0 fixed / 1 rebutted / 0 open" in summary


def test_phase1_rejected_rebuttal_stays_open_after_two_rounds(tmp_path):
    workspace, environment = make_workspace(
        tmp_path,
        {
            "STUB_OPEN_FINDING_ONCE": "1",
            "STUB_FIX_MODE": "rebuttal",
            "STUB_REBUTTAL_ACCEPTED": "0",
        },
    )

    result = run_phase1(workspace, environment)

    assert result.returncode == 1, result.stdout + result.stderr
    assert "fix round 1/2" in result.stdout
    assert "fix round 2/2" in result.stdout
    assert "PHASE1: FAIL" in result.stdout

    review = read_yaml(workspace / "review" / "review.yaml")
    assert review["findings"][0]["status"] == "rebuttal_rejected"

    state = json.loads(
        (workspace / ".state" / "phase1.json").read_text(encoding="utf-8")
    )
    assert state["steps"]["fix_round_1"]["status"] == "done"
    assert state["steps"]["fix_round_2"]["status"] == "done"
    assert "gate" not in state["steps"]

    calls = invocations(workspace)
    assert sum(call["agent"] == "mapper" for call in calls) == 3
    assert sum(call["agent"] == "reviewer" for call in calls) == 4

    summary = (workspace / "summary.md").read_text(encoding="utf-8")
    assert summary.splitlines()[0].startswith("DECISION: RETEST")
    assert "rejected rebuttal" in summary
    assert "RV-01 -> SNK-01" in summary


def test_phase1_medium_finding_is_report_only_but_still_rechecked(tmp_path):
    workspace, environment = make_workspace(
        tmp_path,
        {
            "STUB_OPEN_FINDING_ONCE": "1",
            "STUB_FINDING_SEVERITY": "medium",
            "STUB_FIX_MODE": "rebuttal",
            "STUB_REBUTTAL_ACCEPTED": "0",
        },
    )

    result = run_phase1(workspace, environment)

    assert result.returncode == 0, result.stdout + result.stderr
    assert (
        "open_findings_total: 1 (high 0, medium 1, low 0) (max 0): PASS "
        "[medium/low report-only]" in result.stdout
    )
    assert "fix round 2/2" in result.stdout
    assert "PHASE1: PASS" in result.stdout

    summary = (workspace / "summary.md").read_text(encoding="utf-8")
    assert summary.splitlines()[0].startswith("DECISION: NEEDS HUMAN")
    assert "rejected rebuttal (open finding)" in summary
    assert "RV-01 -> SNK-01" in summary
    assert "open finding(s)" in summary


def test_phase1_repairs_invalid_review_once(tmp_path):
    workspace, environment = make_workspace(
        tmp_path, {"STUB_INVALID_REVIEW_ONCE": "1"}
    )

    result = run_phase1(workspace, environment)

    assert result.returncode == 0, result.stdout + result.stderr
    check_calls = [
        call
        for call in invocations(workspace)
        if "/review-check" in call["prompt"]
    ]
    assert len(check_calls) == 2
    assert "Fix these validate_review.py errors:" in check_calls[1]["prompt"]
    assert all(call["model"] == REVIEWER_MODEL for call in check_calls)
    assert "PHASE1: PASS" in result.stdout


def test_phase1_turns_uncovered_blind_observations_into_gap_findings(tmp_path):
    target = make_gap_target(tmp_path)
    workspace, environment = make_workspace(
        tmp_path, {"STUB_BLIND_GAP": "1"}
    )

    result = run_phase1(workspace, environment, target=target)

    assert result.returncode == 0, result.stdout + result.stderr
    review = read_yaml(workspace / "review" / "review.yaml")
    gaps = [
        finding
        for finding in review["findings"]
        if finding.get("type") == "gap"
    ]
    assert len(gaps) == 3
    by_lines = {
        tuple(finding["evidence"]["lines"]): finding for finding in gaps
    }
    assert by_lines[(1, 1)]["severity"] == "medium"
    assert by_lines[(2, 2)]["severity"] == "medium"
    assert by_lines[(3, 3)]["severity"] == "low"
    assert all(finding["target"] == "none" for finding in gaps)
    assert all(finding["evidence"]["file"] == "extra.py" for finding in gaps)
    assert all(finding["status"] == "resolved" for finding in gaps)

    components = yaml.safe_load(
        (workspace / "architecture" / "components.yaml").read_text(
            encoding="utf-8"
        )
    )
    assert any(
        component.get("file") == "extra.py"
        and component.get("lines") == [1, 1]
        for component in components
    )

    fix_prompts = [
        call["prompt"]
        for call in invocations(workspace)
        if "/fix-review" in call["prompt"]
    ]
    assert fix_prompts
    assert "Blind-pass gap findings must be added" in fix_prompts[0]

    summary = (workspace / "summary.md").read_text(encoding="utf-8")
    assert "## Blind-pass gaps" in summary
    assert "- Found: 3" in summary
    assert "- Fixed: 3" in summary
    assert "- Rebutted: 0" in summary
    assert "- Open: 0" in summary


def test_phase1_accepts_blind_gap_rebuttal(tmp_path):
    target = make_gap_target(tmp_path)
    workspace, environment = make_workspace(
        tmp_path,
        {"STUB_BLIND_GAP": "1", "STUB_FIX_MODE": "rebuttal"},
    )

    result = run_phase1(workspace, environment, target=target)

    assert result.returncode == 0, result.stdout + result.stderr
    review = read_yaml(workspace / "review" / "review.yaml")
    gaps = [
        finding
        for finding in review["findings"]
        if finding.get("type") == "gap"
    ]
    assert len(gaps) == 3
    assert all(
        finding["status"] == "rebuttal_accepted" for finding in gaps
    )
    assert all("Stub rebuttal" in finding.get("note", "") for finding in gaps)

    summary = (workspace / "summary.md").read_text(encoding="utf-8")
    assert "## Blind-pass gaps" in summary
    assert "- Found: 3" in summary
    assert "- Fixed: 0" in summary
    assert "- Rebutted: 3" in summary
    assert "- Open: 0" in summary
