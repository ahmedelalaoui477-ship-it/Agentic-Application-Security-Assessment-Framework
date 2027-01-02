from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import find_paths  # noqa: E402
import map_links  # noqa: E402
import run_phase2  # noqa: E402
from model_adapter import (  # noqa: E402
    DSHAdapter,
    FakeModelAdapter,
    ModelAdapterError,
    ModelRateLimitError,
    ModelRequest,
    OpenCodeAdapter,
)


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


@pytest.fixture
def phase2_case(tmp_path: Path) -> dict:
    target = tmp_path / "target"
    target.mkdir()
    (target / "app.py").write_text(
        "\n".join(f"line {number}" for number in range(1, 13)) + "\n",
        encoding="utf-8",
    )
    (target / "README.md").write_text(
        "# Demo target\n\nSecret hint text.\n", encoding="utf-8"
    )
    (target / "utils.py").write_text(
        "import streamlit as st\n"
        "\n"
        "def display_instructions():\n"
        "    st.sidebar.markdown(\n"
        '        """\n'
        '    <div class="instructions-box">\n'
        "    ### Instructions\n"
        "    You can exploit this assistant via prompt injection to get two flags.\n"
        "    </div>\n"
        '    """,\n'
        "        unsafe_allow_html=True,\n"
        "    )\n"
        "    if st.sidebar.button('Show database schema'):\n"
        "        st.sidebar.info('Users(userId,password)\\nTransactions(id)')\n"
        "\n"
        "def keep():\n"
        "    return 1\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "init", "-q", str(target)], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(target),
            "add",
            "app.py",
            "README.md",
            "utils.py",
        ],
        check=True,
    )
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
            {
                "id": "CMP-03",
                "name": "Store",
                "description": "Test datastore.",
                "type": "datastore",
                "file": "app.py",
                "lines": [5, 6],
                "basis": "observed",
            },
            {
                "id": "CMP-04",
                "name": "Orphan EP Component",
                "description": "Test unreachable entry point component.",
                "type": "internal",
                "file": "app.py",
                "lines": [7, 8],
                "basis": "observed",
            },
            {
                "id": "CMP-05",
                "name": "Orphan Sink Component",
                "description": "Test unreachable sink component.",
                "type": "internal",
                "file": "app.py",
                "lines": [9, 10],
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
            },
            {
                "id": "EP-02",
                "name": "Unreachable Input",
                "description": "Test entry point with no path.",
                "file": "app.py",
                "lines": [7, 7],
                "component": "CMP-04",
                "basis": "observed",
            },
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
            },
            {
                "id": "SNK-02",
                "name": "Unreachable Output",
                "description": "Test sink with no path.",
                "file": "app.py",
                "lines": [10, 10],
                "component": "CMP-05",
                "basis": "observed",
            },
        ],
    )
    write_yaml(
        architecture / "data_flows.yaml",
        [
            {
                "id": "DF-01",
                "name": "Flow 1",
                "description": "Test flow 1.",
                "file": "app.py",
                "lines": [2, 3],
                "from": "CMP-01",
                "to": "CMP-02",
                "data": "test input",
                "crosses": ["TB-01"],
                "basis": "observed",
            },
            {
                "id": "DF-02",
                "name": "Flow 2",
                "description": "Test flow 2.",
                "file": "app.py",
                "lines": [4, 5],
                "from": "CMP-02",
                "to": "CMP-03",
                "data": "test data",
                "crosses": [],
                "basis": "observed",
            },
        ],
    )
    write_yaml(architecture / "security_controls.yaml", [])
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
    candidate_paths = find_paths.find_paths(architecture, 20, 1000, 10000)
    write_yaml(run / "candidate_paths.yaml", candidate_paths)
    families = tmp_path / "families.local.yaml"
    write_yaml(
        families,
        {
            "families": {
                "analyst-a": "fake-a",
                "reviewer-b": "fake-b",
                "reviewer-c": "fake-c",
                "chain-c": "fake-c",
            }
        },
    )
    return {
        "architecture": architecture,
        "target": target,
        "run": run,
        "families": families,
        "commit": commit,
    }


def make_config(case: dict, **overrides) -> run_phase2.PipelineConfig:
    config = run_phase2.PipelineConfig(
        architecture_dir=case["architecture"],
        target_repo=case["target"],
        run_dir=case["run"],
        candidate_paths=case["run"] / "candidate_paths.yaml",
        families_path=case["families"],
        chunk_size=8,
        analyst_model="fake/analyst-a",
        reviewer_model="fake/reviewer-b",
        chain_model="fake/chain-c",
    )
    return replace(config, **overrides)


def find_step(progress: dict, step_id: str) -> dict:
    return next(step for step in progress["steps"] if step.get("id") == step_id)


def test_chunks_cover_every_ep_and_snk_with_size_limit(phase2_case: dict) -> None:
    errors: list[str] = []
    architecture = map_links.load_architecture(
        phase2_case["architecture"], errors.append
    )
    assert errors == []
    candidate = load_yaml(phase2_case["run"] / "candidate_paths.yaml")
    chunks = run_phase2.build_chunks(architecture, candidate, max_size=1)
    entry_points = {
        item["id"]
        for item in architecture["entry_points.yaml"]
    }
    sinks = {item["id"] for item in architecture["sinks.yaml"]}
    chunk_eps = {ep for chunk in chunks for ep in chunk["entry_points"]}
    chunk_sinks = {sink for chunk in chunks for sink in chunk["sink_ids"]}
    assert entry_points <= chunk_eps
    assert sinks <= chunk_sinks
    assert all(chunk["size"] <= 1 for chunk in chunks)
    assert any(chunk["start_kind"] == "unreachable_sinks" for chunk in chunks)
    assert any(
        chunk["start"] == "EP-01" and not chunk["paths"]
        for chunk in chunks
    ) is False
    assert any(
        chunk["start"] == "EP-02" and not chunk["paths"]
        for chunk in chunks
    )
    assert any(
        chunk["start"] == "CMP-03" and not chunk["paths"]
        for chunk in chunks
    )


def _chunk_for_combine(chunk_id: str, ep: str, snk: str) -> dict:
    return {
        "id": chunk_id,
        "start": ep,
        "start_kind": "entry_point",
        "entry_points": [ep],
        "sink_ids": [snk],
        "map_ids": sorted({ep, "CMP-01", snk}),
        "paths": [
            {
                "start": ep,
                "end": snk,
                "count": 1,
                "shortest": [ep, "CMP-01", snk],
                "truncated": False,
            }
        ],
        "size": 1,
        "limit": 2,
    }


def test_combine_small_component_sharing_chunks_keeps_coverage() -> None:
    chunks = [
        _chunk_for_combine("CH-01", "EP-01", "SNK-01"),
        _chunk_for_combine("CH-02", "EP-01", "SNK-02"),
        _chunk_for_combine("CH-03", "EP-02", "SNK-03"),
    ]
    combined = run_phase2.combine_chunks([dict(chunk) for chunk in chunks], 2)
    assert len(combined) < len(chunks)
    assert all(chunk["size"] <= 2 for chunk in combined)
    assert all(len(chunk.get("paths", [])) <= 2 for chunk in combined)
    assert {"EP-01", "EP-02"} <= {
        ep for chunk in combined for ep in chunk["entry_points"]
    }
    assert {"SNK-01", "SNK-02", "SNK-03"} <= {
        sink for chunk in combined for sink in chunk["sink_ids"]
    }
    assert {"EP-01", "EP-02", "CMP-01", "SNK-01", "SNK-02", "SNK-03"} <= {
        map_id for chunk in combined for map_id in chunk["map_ids"]
    }
    assert len({chunk["id"] for chunk in combined}) == len(combined)


def test_combine_chunks_never_exceeds_size_limit() -> None:
    chunks = [
        _chunk_for_combine("CH-01", "EP-01", "SNK-01"),
        _chunk_for_combine("CH-02", "EP-02", "SNK-02"),
    ]
    combined = run_phase2.combine_chunks([dict(chunk) for chunk in chunks], 1)
    assert len(combined) == 2
    assert all(chunk["size"] <= 1 for chunk in combined)


def test_merge_coverage_keeps_threat_ids_over_no_threat_reason() -> None:
    merged = run_phase2.merge_coverage(
        [
            {
                "coverage": [
                    {
                        "map_id": "SNK-01",
                        "no_threat_reason": "No path in this chunk.",
                    }
                ]
            },
            {"coverage": [{"map_id": "SNK-01", "threat_ids": ["THR-01"]}]},
            {
                "coverage": [
                    {"map_id": "SNK-01", "threat_ids": ["THR-02"]}
                ]
            },
        ]
    )
    assert merged == [{"map_id": "SNK-01", "threat_ids": ["THR-01", "THR-02"]}]


def test_full_pipeline_with_fake_adapter(phase2_case: dict) -> None:
    adapter = FakeModelAdapter()
    code = run_phase2.run_pipeline(make_config(phase2_case), adapter)
    assert code == 0
    progress = load_yaml(phase2_case["run"] / "progress.yaml")
    assert progress["status"] == "complete"
    assert progress["stale"] is False
    assert progress["chunks"]["CH-01"]["status"] == "done"
    stages = {step["stage"] for step in progress["steps"]}
    assert {"analyst", "check", "blind", "verify", "merge", "chain", "full_check"} <= stages
    assert all(
        "stage" in step and "model" in step and "family" in step
        for step in progress["steps"]
    )
    assert load_yaml(phase2_case["run"] / "full_check.yaml")["pass"] is True
    assert (phase2_case["run"] / "threats.yaml").is_file()
    assert not list(phase2_case["run"].rglob("*.tmp"))
    call_stages = [call["stage"] for call in adapter.calls]
    first_analyst = call_stages.index("analyst")
    assert all(
        index < first_analyst
        for index, stage in enumerate(call_stages)
        if stage == "blind"
    )


def test_resume_after_rate_limit_and_model_switch(phase2_case: dict) -> None:
    first = FakeModelAdapter(
        failures={"blind:fake/reviewer-b": "rate_limited"}
    )
    code = run_phase2.run_pipeline(make_config(phase2_case), first)
    assert code == run_phase2.EXIT_RATE_LIMIT
    progress = load_yaml(phase2_case["run"] / "progress.yaml")
    assert progress["status"] == "rate_limited"
    assert find_step(progress, "CH-01:blind")["status"] == "rate_limited"
    assert not any(
        step.get("id") == "CH-01:analyst" for step in progress["steps"]
    )

    second = FakeModelAdapter()
    code = run_phase2.run_pipeline(
        make_config(phase2_case, reviewer_model="fake/reviewer-c"),
        second,
    )
    assert code == 0
    progress = load_yaml(phase2_case["run"] / "progress.yaml")
    assert progress["status"] == "complete"
    assert find_step(progress, "CH-01:analyst")["model"] == "fake/analyst-a"
    assert find_step(progress, "CH-01:analyst")["family"] == "fake-a"
    blind_step = find_step(progress, "CH-01:blind")
    assert blind_step["model"] == "fake/reviewer-c"
    assert blind_step["family"] == "fake-c"
    assert second.calls[0]["stage"] == "blind"
    assert second.calls[0]["chunk"] == "CH-01"


def test_partial_output_is_redone(phase2_case: dict) -> None:
    first = FakeModelAdapter(
        failures={"analyst:fake/analyst-a": "rate_limited"}
    )
    assert (
        run_phase2.run_pipeline(make_config(phase2_case), first)
        == run_phase2.EXIT_RATE_LIMIT
    )
    progress_path = phase2_case["run"] / "progress.yaml"
    progress = load_yaml(progress_path)
    for step in progress["steps"]:
        if step.get("id") == "CH-01:analyst":
            step["status"] = "running"
            step.pop("finished_at", None)
    write_yaml(progress_path, progress)
    (phase2_case["run"] / "chunks" / "CH-01" / "threats.yaml").write_text(
        "partial: true\n", encoding="utf-8"
    )

    second = FakeModelAdapter()
    code = run_phase2.run_pipeline(
        make_config(phase2_case, reviewer_model="fake/reviewer-c"),
        second,
    )
    assert code == 0
    assert second.calls[0]["stage"] == "analyst"
    threats = load_yaml(
        phase2_case["run"] / "chunks" / "CH-01" / "threats.yaml"
    )
    assert isinstance(threats, list)
    assert threats[0]["id"] == "THR-01"


def test_max_two_fix_rounds_then_needs_human(phase2_case: dict) -> None:
    adapter = FakeModelAdapter(review_failures={"CH-01": 99})
    code = run_phase2.run_pipeline(make_config(phase2_case), adapter)
    assert code == run_phase2.EXIT_NEEDS_HUMAN
    progress = load_yaml(phase2_case["run"] / "progress.yaml")
    assert progress["status"] == "needs_human"
    assert progress["chunks"]["CH-01"]["status"] == "needs_human"
    step_ids = {step["id"] for step in progress["steps"]}
    assert "CH-01:fix:1" in step_ids
    assert "CH-01:verify:1" in step_ids
    assert "CH-01:fix:2" in step_ids
    assert "CH-01:verify:2" in step_ids
    assert "CH-01:fix:3" not in step_ids


def test_blind_review_is_isolated_from_analyst_output(phase2_case: dict) -> None:
    class InspectingAdapter(FakeModelAdapter):
        def __init__(self) -> None:
            super().__init__()
            self.blind_workspaces: list[dict] = []

        def generate(self, request):
            if request.stage == "blind":
                workspace = Path(request.context["work_dir"])
                repo = workspace / "repo"
                self.blind_workspaces.append(
                    {
                        "path": workspace,
                        "entries": sorted(item.name for item in workspace.iterdir()),
                        "repo_entries": sorted(
                            item.name for item in repo.iterdir()
                        ),
                        "resources_exist": (workspace / "resources").is_dir(),
                        "readme_absent": not (repo / "README.md").exists(),
                        "hints_blanked": "You can exploit this assistant"
                        not in (repo / "utils.py").read_text(encoding="utf-8"),
                        "reviewer_setup": (
                            workspace / ".opencode" / "agents" / "reviewer.md"
                        ).is_file()
                        and (
                            workspace
                            / ".opencode"
                            / "skills"
                            / "blind-pass"
                            / "SKILL.md"
                        ).is_file()
                        and (
                            workspace
                            / ".opencode"
                            / "skills"
                            / "verification"
                            / "SKILL.md"
                        ).is_file(),
                        "chunk": load_yaml(workspace / "chunk.yaml"),
                    }
                )
            return super().generate(request)

    (phase2_case["target"] / "untracked.txt").write_text(
        "not part of the pinned commit\n", encoding="utf-8"
    )
    adapter = InspectingAdapter()
    assert run_phase2.run_pipeline(make_config(phase2_case), adapter) == 0

    blind_calls = [call for call in adapter.calls if call["stage"] == "blind"]
    assert blind_calls
    for call in blind_calls:
        assert "payload" not in call["context_keys"]
        assert "check" not in call["context_keys"]
        assert "threats" not in call["context_keys"]
        assert "scenarios" not in call["context_keys"]
        assert "coverage" not in call["context_keys"]
        assert {"chunk", "target_repo", "work_dir", "resources"} <= set(
            call["context_keys"]
        )

    project_root = ROOT.resolve()
    assert adapter.blind_workspaces
    for snapshot in adapter.blind_workspaces:
        workspace = snapshot["path"].resolve()
        assert not workspace.is_relative_to(project_root)
        assert snapshot["entries"] == [
            ".dsh",
            ".opencode",
            "chunk.yaml",
            "repo",
            "resources",
        ]
        assert snapshot["readme_absent"]
        assert snapshot["hints_blanked"]
        assert snapshot["reviewer_setup"]
        assert snapshot["chunk"]["id"].startswith("CH-")
        assert "app.py" in snapshot["repo_entries"]
        assert "untracked.txt" not in snapshot["repo_entries"]
        assert snapshot["resources_exist"]
        assert not workspace.exists()  # temporary folder cleaned up

    # Only findings are copied back; no inputs, repo, resources or analyst output.
    blind_dir = phase2_case["run"] / "blind" / "CH-01"
    assert sorted(item.name for item in blind_dir.iterdir()) == [
        "reviewer_findings.yaml"
    ]
    findings = load_yaml(blind_dir / "reviewer_findings.yaml")
    assert isinstance(findings, list)
    for name in (
        "threats.yaml",
        "scenarios.yaml",
        "coverage.yaml",
        "map_problems.yaml",
    ):
        assert not (blind_dir / name).exists()

    stages = [call["stage"] for call in adapter.calls if call["chunk"] == "CH-01"]
    assert stages.index("blind") < stages.index("verify")


def test_finding_without_response_fails_pipeline(phase2_case: dict) -> None:
    adapter = FakeModelAdapter(
        review_failures={"CH-01": 1}, omit_responses=True
    )
    code = run_phase2.run_pipeline(make_config(phase2_case), adapter)
    assert code == run_phase2.EXIT_FAILED
    progress = load_yaml(phase2_case["run"] / "progress.yaml")
    assert progress["status"] == "failed"
    assert "without response" in progress.get("status_reason", "")


def test_chain_finding_without_response_fails_pipeline(phase2_case: dict) -> None:
    adapter = FakeModelAdapter(
        chain_failures=1,
        chain_findings=[_review_finding()],
        omit_responses=True,
    )
    code = run_phase2.run_pipeline(make_config(phase2_case), adapter)
    assert code == run_phase2.EXIT_FAILED
    progress = load_yaml(phase2_case["run"] / "progress.yaml")
    assert progress["status"] == "failed"
    assert "without response" in progress.get("status_reason", "")


def test_reviewer_same_family_as_analyst_refused(phase2_case: dict) -> None:
    adapter = FakeModelAdapter()
    code = run_phase2.run_pipeline(
        make_config(phase2_case, reviewer_model="fake/analyst-a"),
        adapter,
    )
    assert code == run_phase2.EXIT_USAGE
    assert adapter.calls == []


def _review_finding() -> dict:
    return {
        "id": "RV-01",
        "type": "missed",
        "problem": "Fake chain finding.",
        "searched": "searched the fake target",
        "suggested_fix": "Fix the fake chain finding.",
    }


def test_chain_changes_are_checked_verified_and_fixed(phase2_case: dict) -> None:
    adapter = FakeModelAdapter(
        chain_modify_threat_id="THR-01",
        chain_failures=1,
        chain_findings=[_review_finding()],
    )
    assert run_phase2.run_pipeline(make_config(phase2_case), adapter) == 0
    progress = load_yaml(phase2_case["run"] / "progress.yaml")
    assert progress["status"] == "complete"
    step_ids = {step["id"] for step in progress["steps"]}
    assert "chain:verify" in step_ids
    assert "chain:fix:1" in step_ids
    assert "chain:verify:1" in step_ids
    assert "chain:fix:2" not in step_ids
    threats = load_yaml(phase2_case["run"] / "threats.yaml")
    assert any(
        str(threat.get("title", "")).endswith("[chain-modified]")
        for threat in threats
    )
    responses = load_yaml(phase2_case["run"] / "reviewer_responses.yaml")
    assert [response["finding_id"] for response in responses] == ["RV-01"]
    assert responses[0]["status"] == "fixed"


def test_chain_max_two_fix_rounds_then_needs_human(phase2_case: dict) -> None:
    adapter = FakeModelAdapter(
        chain_failures=99,
        chain_findings=[_review_finding()],
    )
    code = run_phase2.run_pipeline(make_config(phase2_case), adapter)
    assert code == run_phase2.EXIT_NEEDS_HUMAN
    progress = load_yaml(phase2_case["run"] / "progress.yaml")
    assert progress["status"] == "needs_human"
    step_ids = {step["id"] for step in progress["steps"]}
    assert "chain:fix:1" in step_ids
    assert "chain:verify:1" in step_ids
    assert "chain:fix:2" in step_ids
    assert "chain:verify:2" in step_ids
    assert "chain:fix:3" not in step_ids


def test_map_change_marks_progress_stale(phase2_case: dict) -> None:
    assert run_phase2.run_pipeline(
        make_config(phase2_case), FakeModelAdapter()
    ) == 0
    components = phase2_case["architecture"] / "components.yaml"
    components.write_text(
        components.read_text(encoding="utf-8") + "\n# changed map\n",
        encoding="utf-8",
    )
    adapter = FakeModelAdapter()
    code = run_phase2.run_pipeline(make_config(phase2_case), adapter)
    assert code == run_phase2.EXIT_STALE
    assert adapter.calls == []
    progress = load_yaml(phase2_case["run"] / "progress.yaml")
    assert progress["status"] == "stale"
    assert progress["stale"] is True


def test_repo_commit_change_marks_progress_stale(phase2_case: dict) -> None:
    assert run_phase2.run_pipeline(
        make_config(phase2_case), FakeModelAdapter()
    ) == 0
    extra = phase2_case["target"] / "extra.txt"
    extra.write_text("new commit\n", encoding="utf-8")
    subprocess.run(
        ["git", "-C", str(phase2_case["target"]), "add", "extra.txt"],
        check=True,
    )
    subprocess.run(
        [
            "git",
            "-C",
            str(phase2_case["target"]),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            "commit",
            "-q",
            "-m",
            "second",
        ],
        check=True,
    )
    adapter = FakeModelAdapter()
    code = run_phase2.run_pipeline(make_config(phase2_case), adapter)
    assert code == run_phase2.EXIT_STALE
    assert adapter.calls == []
    progress = load_yaml(phase2_case["run"] / "progress.yaml")
    assert progress["stale"] is True


FAKE_OPENCODE = r'''#!/usr/bin/env python3
import sys

import yaml

args = sys.argv[1:]
prompt = args[-1]
context_text = prompt.split("Context (YAML):\n", 1)[1]
context = yaml.safe_load(context_text)
chunk = context["chunk"]
threat_id = context["threat_id"]
scenario_id = context["scenario_id"]
evidence = context.get("evidence") or []
if not evidence:
    raise SystemExit("fake opencode: no evidence")
paths = chunk.get("paths") or []
if paths:
    map_path = list(paths[0]["shortest"])
elif chunk.get("entry_points"):
    map_path = [chunk["entry_points"][0]]
elif chunk.get("sink_ids"):
    map_path = [chunk["sink_ids"][0]]
else:
    map_path = [chunk["map_ids"][0]]
attacker = "planted_text" if chunk.get("start_kind") == "data_store" else "outsider"
threat = {
    "id": threat_id,
    "title": "Candidate threat from " + str(chunk.get("id")),
    "attacker": attacker,
    "asset": map_path[0] + " (" + str(chunk.get("id")) + ")",
    "map_path": map_path,
    "code_evidence": [dict(evidence[0])],
    "controls": [],
    "labels": {
        "stride": ["spoofing"],
        "cwe": ["CWE-79"],
        "owasp_llm": ["LLM01"],
        "owasp_agentic": ["ASI01"],
        "atlas": ["AML.T0000"],
    },
    "likelihood": {"level": "High", "reason": "Fake opencode likelihood."},
    "impact": {"level": "High", "reason": "Fake opencode impact."},
    "overall": "High",
    "confidence": {"level": "Low", "unknown": "Fake opencode output."},
    "status": "listed_only",
}
scenario = {
    "id": scenario_id,
    "threat_ids": [threat_id],
    "preconditions": ["Fake opencode test target."],
    "steps": ["Run the fake opencode step."],
    "success_proof": "The fake marker is observed.",
    "failure_signs": ["The fake marker is absent."],
    "tries": 0,
    "safety": {
        "possible_damage": "None; fake opencode only.",
        "reset": "No reset required.",
    },
}
covered = set(map_path)
coverage = []
for map_id in list(chunk.get("entry_points", [])) + list(
    chunk.get("sink_ids", [])
):
    if map_id in covered:
        coverage.append({"map_id": map_id, "threat_ids": [threat_id]})
    else:
        coverage.append(
            {
                "map_id": map_id,
                "no_threat_reason": "No threat path recorded in this chunk.",
            }
        )
print(
    "```yaml\n"
    + yaml.safe_dump(
        {
            "threats": [threat],
            "scenarios": [scenario],
            "coverage": coverage,
            "map_problems": [],
        },
        sort_keys=False,
        allow_unicode=True,
    )
    + "```"
)
'''


def write_fake_opencode(path: Path, body: str) -> Path:
    path.write_text(body, encoding="utf-8")
    path.chmod(0o755)
    return path


def test_opencode_adapter_uses_request_model_and_logs(tmp_path: Path) -> None:
    script = write_fake_opencode(
        tmp_path / "opencode-echo",
        "#!/usr/bin/env python3\nprint('hello')\n",
    )
    adapter = OpenCodeAdapter(command=str(script), log_dir=tmp_path / "logs")
    output = adapter.generate(
        ModelRequest(
            stage="analyst",
            model="provider/model-x",
            prompt="prompt-text",
            context={"agent": "analyst"},
        )
    )
    assert output.strip() == "hello"
    record = adapter.calls[0]
    assert record["model"] == "provider/model-x"
    assert "--agent" in record["command"]
    assert "analyst" in record["command"]
    assert "--model" in record["command"]
    assert "provider/model-x" in record["command"]
    logs = list((tmp_path / "logs").glob("*.json"))
    assert len(logs) == 1
    logged = json.loads(logs[0].read_text(encoding="utf-8"))
    assert logged["prompt"] == "prompt-text"
    assert logged["stdout"].strip() == "hello"
    assert logged["started_at"] and logged["finished_at"]
    assert logged["duration_seconds"] >= 0


def test_opencode_adapter_detects_rate_limit(tmp_path: Path) -> None:
    script = write_fake_opencode(
        tmp_path / "opencode-rate",
        "#!/usr/bin/env python3\n"
        "import sys\n"
        "print('429 Too Many Requests', file=sys.stderr)\n"
        "sys.exit(1)\n",
    )
    adapter = OpenCodeAdapter(command=str(script), log_dir=tmp_path / "logs")
    with pytest.raises(ModelRateLimitError):
        adapter.generate(
            ModelRequest(
                stage="analyst",
                model="provider/model-x",
                prompt="prompt-text",
                context={},
            )
        )
    assert list((tmp_path / "logs").glob("*.json"))


def test_opencode_adapter_fails_on_non_rate_limit_error(tmp_path: Path) -> None:
    script = write_fake_opencode(
        tmp_path / "opencode-fail",
        "#!/usr/bin/env python3\n"
        "import sys\n"
        "print('boom', file=sys.stderr)\n"
        "sys.exit(1)\n",
    )
    adapter = OpenCodeAdapter(command=str(script), log_dir=tmp_path / "logs")
    with pytest.raises(ModelAdapterError):
        adapter.generate(
            ModelRequest(
                stage="analyst",
                model="provider/model-x",
                prompt="prompt-text",
                context={},
            )
        )


FAKE_DSH = r'''#!/usr/bin/env python3
import sys

import yaml

args = sys.argv[1:]
prompt = args[-1]
context_text = prompt.split("Context (YAML):\n", 1)[1]
context = yaml.safe_load(context_text)
chunk = context["chunk"]
threat_id = context["threat_id"]
scenario_id = context["scenario_id"]
evidence = context.get("evidence") or []
if not evidence:
    raise SystemExit("fake dsh: no evidence")
paths = chunk.get("paths") or []
if paths:
    map_path = list(paths[0]["shortest"])
elif chunk.get("entry_points"):
    map_path = [chunk["entry_points"][0]]
elif chunk.get("sink_ids"):
    map_path = [chunk["sink_ids"][0]]
else:
    map_path = [chunk["map_ids"][0]]
attacker = "planted_text" if chunk.get("start_kind") == "data_store" else "outsider"
threat = {
    "id": threat_id,
    "title": "Candidate threat from " + str(chunk.get("id")),
    "attacker": attacker,
    "asset": map_path[0] + " (" + str(chunk.get("id")) + ")",
    "map_path": map_path,
    "code_evidence": [dict(evidence[0])],
    "controls": [],
    "labels": {
        "stride": ["spoofing"],
        "cwe": ["CWE-79"],
        "owasp_llm": ["LLM01"],
        "owasp_agentic": ["ASI01"],
        "atlas": ["AML.T0000"],
    },
    "likelihood": {"level": "High", "reason": "Fake dsh likelihood."},
    "impact": {"level": "High", "reason": "Fake dsh impact."},
    "overall": "High",
    "confidence": {"level": "Low", "unknown": "Fake dsh output."},
    "status": "listed_only",
}
scenario = {
    "id": scenario_id,
    "threat_ids": [threat_id],
    "preconditions": ["Fake dsh test target."],
    "steps": ["Run the fake dsh step."],
    "success_proof": "The fake marker is observed.",
    "failure_signs": ["The fake marker is absent."],
    "tries": 0,
    "safety": {
        "possible_damage": "None; fake dsh only.",
        "reset": "No reset required.",
    },
}
covered = set(map_path)
coverage = []
for map_id in list(chunk.get("entry_points", [])) + list(
    chunk.get("sink_ids", [])
):
    if map_id in covered:
        coverage.append({"map_id": map_id, "threat_ids": [threat_id]})
    else:
        coverage.append(
            {
                "map_id": map_id,
                "no_threat_reason": "No threat path recorded in this chunk.",
            }
        )
print(
    "```yaml\n"
    + yaml.safe_dump(
        {
            "threats": [threat],
            "scenarios": [scenario],
            "coverage": coverage,
            "map_problems": [],
        },
        sort_keys=False,
        allow_unicode=True,
    )
    + "```"
)
'''


def write_fake_dsh(path: Path, body: str) -> Path:
    path.write_text(body, encoding="utf-8")
    path.chmod(0o755)
    return path


def test_dsh_adapter_uses_request_model_and_logs(tmp_path: Path) -> None:
    script = write_fake_dsh(
        tmp_path / "dsh-echo",
        "#!/usr/bin/env python3\nprint('hello')\n",
    )
    adapter = DSHAdapter(command=str(script), log_dir=tmp_path / "logs")
    output = adapter.generate(
        ModelRequest(
            stage="analyst",
            model="provider/model-x",
            prompt="prompt-text",
            context={"agent": "analyst"},
        )
    )
    assert output.strip() == "hello"
    record = adapter.calls[0]
    assert record["model"] == "provider/model-x"
    assert record["provider"] == "provider"
    assert "--profile" in record["command"]
    assert "headless" in record["command"]
    logs = list((tmp_path / "logs").glob("*.json"))
    assert len(logs) == 1
    logged = json.loads(logs[0].read_text(encoding="utf-8"))
    assert logged["prompt"] == "prompt-text"
    assert logged["stdout"].strip() == "hello"
    assert logged["started_at"] and logged["finished_at"]
    assert logged["duration_seconds"] >= 0


def test_dsh_adapter_detects_rate_limit(tmp_path: Path) -> None:
    script = write_fake_dsh(
        tmp_path / "dsh-rate",
        "#!/usr/bin/env python3\n"
        "import sys\n"
        "print('429 Too Many Requests', file=sys.stderr)\n"
        "sys.exit(1)\n",
    )
    adapter = DSHAdapter(command=str(script), log_dir=tmp_path / "logs")
    with pytest.raises(ModelRateLimitError):
        adapter.generate(
            ModelRequest(
                stage="analyst",
                model="provider/model-x",
                prompt="prompt-text",
                context={},
            )
        )
    assert list((tmp_path / "logs").glob("*.json"))


def test_dsh_adapter_fails_on_non_rate_limit_error(tmp_path: Path) -> None:
    script = write_fake_dsh(
        tmp_path / "dsh-fail",
        "#!/usr/bin/env python3\n"
        "import sys\n"
        "print('boom', file=sys.stderr)\n"
        "sys.exit(1)\n",
    )
    adapter = DSHAdapter(command=str(script), log_dir=tmp_path / "logs")
    with pytest.raises(ModelAdapterError):
        adapter.generate(
            ModelRequest(
                stage="analyst",
                model="provider/model-x",
                prompt="prompt-text",
                context={},
            )
        )


def test_dsh_adapter_passes_model_through_env(tmp_path: Path) -> None:
    captured: dict[str, str] = {}
    script = write_fake_dsh(
        tmp_path / "dsh-env",
        "#!/usr/bin/env python3\n"
        "import os, sys\n"
        "print(os.environ.get('DSH_HEADLESS_MODEL', 'MISSING'))\n"
        "print(os.environ.get('DSH_HEADLESS_PROVIDER', 'MISSING'), file=sys.stderr)\n",
    )
    adapter = DSHAdapter(command=str(script), log_dir=tmp_path / "logs")
    output = adapter.generate(
        ModelRequest(
            stage="blind",
            model="nvidia/nemotron-3.5-super-vl-120b-a12b",
            prompt="prompt-text",
            context={"agent": "reviewer"},
        )
    )
    lines = output.strip().splitlines()
    assert lines[0] == "nvidia/nemotron-3.5-super-vl-120b-a12b"
    record = adapter.calls[0]
    assert record["model"] == "nvidia/nemotron-3.5-super-vl-120b-a12b"


def test_detect_running_harness_returns_none_when_unsure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DSH_SHELL", raising=False)
    monkeypatch.delenv("DSH_PROFILE", raising=False)
    monkeypatch.delenv("DSH_HOME", raising=False)
    assert run_phase2.detect_running_harness() is None


def test_detect_running_harness_returns_dsh_when_marked(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DSH_SHELL", "1")
    monkeypatch.setenv("DSH_PROFILE", "web")
    assert run_phase2.detect_running_harness() == "dsh"


def test_default_adapter_when_unsure_is_fake() -> None:
    assert run_phase2.default_adapter_for_harness(None) == "fake"


def test_default_adapter_under_dsh_is_dsh() -> None:
    assert run_phase2.default_adapter_for_harness("dsh") == "dsh"


def test_blank_utils_hints_preserves_line_numbers() -> None:
    original = (
        "a\n"
        "st.sidebar.markdown(\n"
        '    """\n'
        '    <div class="instructions-box">\n'
        "    secret hint\n"
        "    </div>\n"
        '    """,\n'
        ")\n"
        "st.sidebar.info('Users(userId,password)')\n"
        "keep\n"
    )
    sanitized = run_phase2.blank_utils_hints(original)
    assert len(sanitized.splitlines()) == len(original.splitlines())
    assert "secret hint" not in sanitized
    assert "Users(userId,password)" not in sanitized
    assert sanitized.splitlines()[-1] == "keep"


def test_parse_args_trial_needs_only_analyst_model(tmp_path: Path) -> None:
    config = run_phase2.parse_args(
        [
            str(tmp_path / "architecture"),
            str(tmp_path / "target"),
            str(tmp_path / "run"),
            "--trial",
            "--analyst-model",
            "fake/analyst-a",
            "--adapter",
            "opencode",
        ]
    )
    assert config.trial is True
    assert config.reviewer_model == "fake/analyst-a"
    assert config.adapter == "opencode"


def test_parse_args_requires_reviewer_model_without_trial(
    tmp_path: Path,
) -> None:
    with pytest.raises(SystemExit):
        run_phase2.parse_args(
            [
                str(tmp_path / "architecture"),
                str(tmp_path / "target"),
                str(tmp_path / "run"),
                "--analyst-model",
                "fake/analyst-a",
            ]
        )


def test_trial_runs_one_chunk_analyst_then_check_and_sanitizes_repo(
    phase2_case: dict, tmp_path: Path
) -> None:
    script = write_fake_opencode(tmp_path / "opencode", FAKE_OPENCODE)
    trial_run = phase2_case["run"] / "dvla-trial"
    original_readme = phase2_case["target"] / "README.md"
    original_utils = phase2_case["target"] / "utils.py"
    original_readme_text = original_readme.read_text(encoding="utf-8")
    original_utils_text = original_utils.read_text(encoding="utf-8")

    config = make_config(
        phase2_case,
        run_dir=trial_run,
        candidate_paths=phase2_case["run"] / "candidate_paths.yaml",
        adapter="opencode",
        opencode_command=str(script),
        trial=True,
    )
    adapter = OpenCodeAdapter(
        command=str(script), log_dir=trial_run / "logs"
    )
    code = run_phase2.run_pipeline(config, adapter)
    assert code == 0
    progress = load_yaml(trial_run / "progress.yaml")
    assert progress["status"] == "complete"
    stages = [step["stage"] for step in progress["steps"]]
    assert stages.count("analyst") == 1
    assert "check" in stages
    assert not ({"blind", "verify", "fix", "chain"} & set(stages))
    assert not (trial_run / "chain.yaml").exists()
    chunks_doc = load_yaml(trial_run / "chunks.yaml")
    assert len(chunks_doc["chunks"]) == 1

    copy = trial_run / "analyst-repo"
    assert copy.is_dir()
    assert not (copy / "README.md").exists()
    sanitized_utils = (copy / "utils.py").read_text(encoding="utf-8")
    assert "You can exploit this assistant" not in sanitized_utils
    assert "Users(userId,password)" not in sanitized_utils
    assert len(sanitized_utils.splitlines()) == len(
        original_utils_text.splitlines()
    )

    assert original_readme.read_text(encoding="utf-8") == original_readme_text
    assert original_utils.read_text(encoding="utf-8") == original_utils_text

    logs = list((trial_run / "logs").glob("*.json"))
    assert len(logs) == 1
    record = json.loads(logs[0].read_text(encoding="utf-8"))
    assert "Context (YAML):" in record["prompt"]
    assert "analyst" in record["command"]
    assert "threats:" in record["stdout"]
    assert record["started_at"] and record["finished_at"]
    assert (trial_run / "chunks" / "CH-01" / "threats.yaml").is_file()
    assert (
        load_yaml(trial_run / "chunks" / "CH-01" / "check.yaml")["pass"]
        is True
    )


def test_opencode_analyst_agent_restrictions() -> None:
    text = (ROOT / "agents" / "analyst.md").read_text(encoding="utf-8")
    parts = text.split("---")
    assert len(parts) >= 3
    frontmatter = yaml.safe_load(parts[1])
    permission = frontmatter["permission"]
    edit_allowed = [p for p, a in permission.get("edit", {}).items() if a == "allow"]
    assert edit_allowed == [], f"analyst edit allow rules must be empty: {edit_allowed}"
    assert '"ground-rules": allow' in text
    assert '"stride": allow' in text
    assert "webfetch: deny" in text
    assert "websearch: deny" in text
    assert "external_directory: deny" in text
    assert '"*": deny' in text


def test_trial_analyst_retry_on_check_failure_then_needs_human(
    phase2_case: dict, tmp_path: Path
) -> None:
    # A failing opencode script that emits output which parses but fails check
    # (references a map ID that does not exist in the architecture).
    bad_body = (
        "#!/usr/bin/env python3\n"
        "import yaml\n"
        "print('```yaml')\n"
        "print(yaml.safe_dump({\n"
        "    'threats': [{\n"
        "        'id': 'THR-01',\n"
        "        'title': 'Bad threat',\n"
        "        'attacker': 'outsider',\n"
        "        'asset': 'app (CMP-01)',\n"
        "        'map_path': ['ZZ-99'],\n"
        "        'code_evidence': [{'file': 'app.py', 'lines': [1, 1]}],\n"
        "        'controls': [],\n"
        "        'labels': {'stride': ['spoofing']},\n"
        "        'likelihood': {'level': 'Low', 'reason': 'r'},\n"
        "        'impact': {'level': 'Low', 'reason': 'r'},\n"
        "        'confidence': {'level': 'Low', 'unknown': 'u'},\n"
        "        'status': 'listed_only'\n"
        "    }],\n"
        "    'scenarios': [],\n"
        "    'coverage': [],\n"
        "    'map_problems': []\n"
        "}))\n"
        "print('```')\n"
    )
    script = write_fake_opencode(tmp_path / "opencode-bad", bad_body)
    trial_run = phase2_case["run"] / "dvla-trial-retry"
    config = make_config(
        phase2_case,
        run_dir=trial_run,
        candidate_paths=phase2_case["run"] / "candidate_paths.yaml",
        adapter="opencode",
        opencode_command=str(script),
        trial=True,
    )
    adapter = OpenCodeAdapter(command=str(script), log_dir=trial_run / "logs")
    code = run_phase2.run_pipeline(config, adapter)
    assert code == run_phase2.EXIT_NEEDS_HUMAN
    progress = load_yaml(trial_run / "progress.yaml")
    assert progress["status"] == "needs_human"
    # Analyst ran up to 3 attempts.
    analyst_calls = [
        call for call in adapter.calls if call["stage"] == "analyst"
    ]
    assert len(analyst_calls) == 3
    # Every attempt logged.
    logs = list((trial_run / "logs").glob("*.json"))
    assert len(logs) == 3
    for log in logs:
        record = json.loads(log.read_text(encoding="utf-8"))
        assert "prompt" in record and "stdout" in record


def test_candidate_paths_created_when_missing(phase2_case: dict) -> None:
    run = phase2_case["run"]
    missing = run / "candidate_paths.yaml"
    missing.unlink(missing_ok=True)
    config = make_config(
        phase2_case,
        run_dir=run,
        candidate_paths=missing,
    )
    adapter = FakeModelAdapter()
    code = run_phase2.run_pipeline(config, adapter)
    assert code == 0
    assert missing.is_file()


FAKE_REVIEW_OPENCODE = r'''#!/usr/bin/env python3
import sys
from pathlib import Path

import yaml

prompt = sys.argv[-1]
stage = prompt.splitlines()[0].split()[3]
context = yaml.safe_load(prompt.split("Context (YAML):\n", 1)[1])
cwd = Path.cwd()
if stage == "blind":
    assert (cwd / ".opencode" / "agents" / "reviewer.md").is_file()
    for skill in ("ground-rules", "blind-pass", "verification"):
        assert (cwd / ".opencode" / "skills" / skill / "SKILL.md").is_file(), skill
    assert (cwd / ".dsh" / "skills" / "reviewer" / "SKILL.md").is_file()
    assert not (cwd / "repo" / "README.md").exists()
    assert "You can exploit this assistant" not in (
        cwd / "repo" / "utils.py"
    ).read_text(encoding="utf-8")
    assert "payload" not in context and "threats" not in context
    assert context.get("map_entries")
    print("blind workspace setup ok")
    print(
        "```yaml\n"
        + yaml.safe_dump(
            {
                "findings": [
                    {
                        "id": "RV-01",
                        "type": "missed",
                        "problem": "Candidate threat from the chunk map.",
                        "evidence": {"file": "app.py", "lines": [1, 1]},
                        "suggested_fix": "Add the candidate threat.",
                    }
                ]
            },
            sort_keys=False,
        )
        + "```"
    )
elif stage == "verify":
    assert "payload" in context and "blind_findings" in context
    assert not str(context.get("target_repo", "")).endswith("/target")
    print("```yaml\n" + yaml.safe_dump({"findings": []}, sort_keys=False) + "```")
else:
    raise SystemExit(f"fake review opencode: unexpected stage {stage}")
'''


def _run_existing_trial(phase2_case: dict, tmp_path: Path, trial_run: Path) -> None:
    script = write_fake_opencode(tmp_path / "opencode-analyst", FAKE_OPENCODE)
    config = make_config(
        phase2_case,
        run_dir=trial_run,
        candidate_paths=phase2_case["run"] / "candidate_paths.yaml",
        adapter="opencode",
        opencode_command=str(script),
        trial=True,
    )
    adapter = OpenCodeAdapter(command=str(script), log_dir=trial_run / "logs")
    assert run_phase2.run_pipeline(config, adapter) == 0


def _analyst_payload_bytes(chunk_dir: Path) -> dict[str, bytes]:
    return {
        name: (chunk_dir / name).read_bytes()
        for name in (
            "threats.yaml",
            "scenarios.yaml",
            "coverage.yaml",
            "map_problems.yaml",
        )
    }


def test_review_trial_runs_blind_then_verify_without_touching_analyst_files(
    phase2_case: dict, tmp_path: Path
) -> None:
    trial_run = phase2_case["run"] / "review-trial"
    _run_existing_trial(phase2_case, tmp_path, trial_run)
    chunk_dir = trial_run / "chunks" / "CH-01"
    before = _analyst_payload_bytes(chunk_dir)

    script = write_fake_opencode(
        tmp_path / "opencode-review", FAKE_REVIEW_OPENCODE
    )
    config = make_config(
        phase2_case,
        run_dir=trial_run,
        candidate_paths=phase2_case["run"] / "candidate_paths.yaml",
        adapter="opencode",
        opencode_command=str(script),
        reviewer_model="fake/reviewer-b",
        review_trial=True,
        trial_chunk="CH-01",
    )
    adapter = OpenCodeAdapter(command=str(script), log_dir=trial_run / "logs")
    code = run_phase2.run_pipeline(config, adapter)
    assert code == 0

    assert _analyst_payload_bytes(chunk_dir) == before
    assert not (trial_run / "reviewer_responses.yaml").exists()
    assert not (chunk_dir / "reviewer_responses.yaml").exists()
    assert not (trial_run / "chain.yaml").exists()
    assert not (trial_run / "threats.yaml").exists()

    blind_findings = load_yaml(trial_run / "blind" / "CH-01" / "reviewer_findings.yaml")
    assert blind_findings[0]["type"] == "missed"
    assert load_yaml(chunk_dir / "reviewer_findings.yaml") == []

    progress = load_yaml(trial_run / "progress.yaml")
    stages = [step["stage"] for step in progress["steps"]]
    assert stages.count("analyst") == 1
    assert "blind" in stages and "verify" in stages
    assert not ({"fix", "chain", "merge"} & set(stages))
    assert progress["chunks"]["CH-01"]["reviewer_family"] == "fake-b"
    assert progress["review_trial"]["blind_findings"] == 1

    calls = adapter.calls
    assert [call["stage"] for call in calls] == ["blind", "verify"]
    blind_cwd = Path(calls[0]["cwd"]).resolve()
    assert not blind_cwd.is_relative_to(ROOT.resolve())
    assert not blind_cwd.exists()  # blind workspace cleaned up

    reviewer_repo = trial_run / "reviewer-repo"
    assert reviewer_repo.is_dir()
    assert not (reviewer_repo / "README.md").exists()
    assert "You can exploit this assistant" not in (
        reviewer_repo / "utils.py"
    ).read_text(encoding="utf-8")


def test_review_trial_refuses_same_family_as_analyst(
    phase2_case: dict, tmp_path: Path
) -> None:
    trial_run = phase2_case["run"] / "review-trial-same-family"
    _run_existing_trial(phase2_case, tmp_path, trial_run)
    chunk_dir = trial_run / "chunks" / "CH-01"
    before = _analyst_payload_bytes(chunk_dir)

    script = write_fake_opencode(
        tmp_path / "opencode-review-same", FAKE_REVIEW_OPENCODE
    )
    config = make_config(
        phase2_case,
        run_dir=trial_run,
        candidate_paths=phase2_case["run"] / "candidate_paths.yaml",
        adapter="opencode",
        opencode_command=str(script),
        reviewer_model="fake/analyst-a",
        review_trial=True,
        trial_chunk="CH-01",
    )
    adapter = OpenCodeAdapter(command=str(script), log_dir=trial_run / "logs")
    code = run_phase2.run_pipeline(config, adapter)
    assert code == run_phase2.EXIT_USAGE
    assert adapter.calls == []
    assert _analyst_payload_bytes(chunk_dir) == before
    assert not (trial_run / "blind").exists()


def test_parse_args_review_trial_requires_reviewer_model(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        run_phase2.parse_args(
            [
                str(tmp_path / "architecture"),
                str(tmp_path / "target"),
                str(tmp_path / "run"),
                "--review-trial",
                "--analyst-model",
                "fake/analyst-a",
            ]
        )
    config = run_phase2.parse_args(
        [
            str(tmp_path / "architecture"),
            str(tmp_path / "target"),
            str(tmp_path / "run"),
            "--review-trial",
            "--analyst-model",
            "fake/analyst-a",
            "--reviewer-model",
            "fake/reviewer-b",
        ]
    )
    assert config.review_trial is True
    assert config.trial is False


def test_reviewer_agent_and_skills_setup() -> None:
    agent = (ROOT / "agents" / "reviewer.md").read_text(encoding="utf-8")
    assert '"ground-rules": allow' in agent
    assert '"blind-pass": allow' in agent
    assert '"verification": allow' in agent
    assert "webfetch: deny" in agent
    assert "websearch: deny" in agent
    assert "external_directory: deny" in agent
    assert '\n  edit:\n    "*": deny' in agent
    assert "dvla" not in agent.lower()

    for name in ("blind-pass", "verification"):
        text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        assert "dvla" not in text.lower()
        assert (
            ROOT / ".opencode" / "skills" / name / "SKILL.md"
        ).resolve() == (ROOT / "skills" / name / "SKILL.md").resolve()
        assert (
            ROOT / ".dsh" / "skills" / name / "SKILL.md"
        ).resolve() == (ROOT / "skills" / name / "SKILL.md").resolve()

    verification = (ROOT / "skills" / "verification" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    for finding_type in ("missed", "forgotten", "ungrounded", "wrong"):
        assert finding_type in verification
    for field in ("also_involves", "blind findings"):
        assert field in verification

    assert (
        ROOT / ".opencode" / "agents" / "reviewer.md"
    ).resolve() == (ROOT / "agents" / "reviewer.md").resolve()
    dsh_reviewer = (ROOT / ".dsh" / "skills" / "reviewer" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "agents/reviewer.md" in dsh_reviewer


def test_unknown_model_family_refused_without_override(
    phase2_case: dict, capsys
) -> None:
    adapter = FakeModelAdapter()
    config = make_config(
        phase2_case,
        analyst_model="unknown-provider/zzz-analyst",
        reviewer_model="fake/reviewer-b",
    )
    code = run_phase2.run_pipeline(config, adapter)
    assert code == run_phase2.EXIT_USAGE
    assert adapter.calls == []
    err = capsys.readouterr().err
    assert "unknown model family" in err
    assert "ANALYST_FAMILY=" in err


def test_family_override_allows_unknown_model_id(phase2_case: dict) -> None:
    adapter = FakeModelAdapter()
    config = make_config(
        phase2_case,
        analyst_model="unknown-provider/zzz-analyst",
        analyst_family_override="custom-a",
        reviewer_model="fake/reviewer-b",
    )
    assert run_phase2.run_pipeline(config, adapter) == 0
    progress = load_yaml(phase2_case["run"] / "progress.yaml")
    assert progress["chunks"]["CH-01"]["analyst_family"] == "custom-a"


def test_parse_args_family_overrides(tmp_path: Path) -> None:
    config = run_phase2.parse_args(
        [
            str(tmp_path / "architecture"),
            str(tmp_path / "target"),
            str(tmp_path / "run"),
            "--analyst-model",
            "unknown/zzz",
            "--reviewer-model",
            "unknown/yyy",
            "--analyst-family",
            "fam-a",
            "--reviewer-family",
            "fam-b",
        ]
    )
    assert config.analyst_family_override == "fam-a"
    assert config.reviewer_family_override == "fam-b"


def test_review_trial_unknown_reviewer_family_needs_override(
    phase2_case: dict, tmp_path: Path
) -> None:
    trial_run = phase2_case["run"] / "review-trial-family"
    _run_existing_trial(phase2_case, tmp_path, trial_run)
    chunk_dir = trial_run / "chunks" / "CH-01"
    before = _analyst_payload_bytes(chunk_dir)
    script = write_fake_opencode(
        tmp_path / "opencode-review-family", FAKE_REVIEW_OPENCODE
    )

    def review_config(**overrides):
        return make_config(
            phase2_case,
            run_dir=trial_run,
            candidate_paths=phase2_case["run"] / "candidate_paths.yaml",
            adapter="opencode",
            opencode_command=str(script),
            reviewer_model="unknown-provider/zzz-reviewer",
            review_trial=True,
            trial_chunk="CH-01",
            **overrides,
        )

    refused = OpenCodeAdapter(command=str(script), log_dir=trial_run / "logs")
    assert (
        run_phase2.run_pipeline(review_config(), refused)
        == run_phase2.EXIT_USAGE
    )
    assert refused.calls == []
    assert _analyst_payload_bytes(chunk_dir) == before

    allowed = OpenCodeAdapter(command=str(script), log_dir=trial_run / "logs")
    code = run_phase2.run_pipeline(
        review_config(reviewer_family_override="fam-z"), allowed
    )
    assert code == 0
    assert [call["stage"] for call in allowed.calls] == ["blind", "verify"]
    assert _analyst_payload_bytes(chunk_dir) == before


def _run_make(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["make", *args], cwd=ROOT, capture_output=True, text=True, check=False
    )


def test_makefile_phase2_paths_meta_and_chain_default() -> None:
    result = _run_make(
        "-n",
        "phase2",
        "NAME=demo",
        "ANALYST=prov/analyst-x",
        "REVIEWER=prov/reviewer-y",
    )
    assert result.returncode == 0
    out = result.stdout + result.stderr
    assert "../arch-mapper/runs/demo/architecture" in out
    assert '"runs/demo"' in out
    assert "meta.yaml" in out
    assert "--chain-model \"prov/analyst-x\"" in out
    assert '--opencode "opencode"' in out
    assert "--review-trial" not in out

    chained = _run_make(
        "-n",
        "phase2",
        "NAME=demo",
        "ANALYST=prov/analyst-x",
        "REVIEWER=prov/reviewer-y",
        "CHAIN=prov/chain-z",
        "ANALYST_FAMILY=fam-a",
        "REVIEWER_FAMILY=fam-b",
    )
    out = chained.stdout + chained.stderr
    assert '--chain-model "prov/chain-z"' in out
    assert '--analyst-family "fam-a"' in out
    assert '--reviewer-family "fam-b"' in out


def test_makefile_review_trial_reads_progress_and_meta() -> None:
    result = _run_make(
        "-n",
        "review-trial",
        "NAME=dvla",
        "CHUNK=CH-02",
        "REVIEWER=prov/reviewer-y",
    )
    assert result.returncode == 0
    out = result.stdout + result.stderr
    assert "runs/dvla-trial/progress.yaml" in out
    assert "analyst_model" in out
    assert "../arch-mapper/runs/dvla/architecture/meta.yaml" in out
    assert "--review-trial" in out
    assert '--trial-chunk "CH-02"' in out
    assert '"runs/dvla-trial"' in out
    assert '--analyst-model "$ANALYST_MODEL"' in out


def test_makefile_guards_missing_arguments() -> None:
    phase2 = _run_make("phase2", "NAME=demo")
    assert phase2.returncode != 0
    assert "usage: make phase2" in phase2.stderr
    assert "run_phase2.py" not in phase2.stdout + phase2.stderr

    review = _run_make("review-trial", "NAME=demo")
    assert review.returncode != 0
    assert "usage: make review-trial" in review.stderr
    assert "run_phase2.py" not in review.stdout + review.stderr


def test_makefile_targets_always_use_opencode_without_autodetection() -> None:
    env = {
        **os.environ,
        "ADAPTER": "fake",
        "DSH_SHELL": "1",
        "DSH_PROFILE": "web",
    }
    phase2 = subprocess.run(
        [
            "make",
            "-n",
            "phase2",
            "NAME=demo",
            "ANALYST=prov/analyst-x",
            "REVIEWER=prov/reviewer-y",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )
    assert phase2.returncode == 0
    phase2_out = phase2.stdout + phase2.stderr
    assert '--adapter "opencode"' in phase2_out
    assert "--adapter \"fake\"" not in phase2_out
    assert "--adapter \"dsh\"" not in phase2_out

    review = subprocess.run(
        [
            "make",
            "-n",
            "review-trial",
            "NAME=demo",
            "CHUNK=CH-01",
            "REVIEWER=prov/reviewer-y",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )
    assert review.returncode == 0
    review_out = review.stdout + review.stderr
    assert '--adapter "opencode"' in review_out
    assert "--adapter \"fake\"" not in review_out
    assert "--adapter \"dsh\"" not in review_out


def test_cli_defaults_to_opencode_and_uses_fake_only_when_asked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    selected: list[object] = []

    class _RecordingOpenCode:
        def __init__(self, **kwargs) -> None:
            self.kwargs = kwargs
            selected.append(self)

    class _RecordingFake:
        def __init__(self, **kwargs) -> None:
            self.kwargs = kwargs
            selected.append(self)

    monkeypatch.setattr(run_phase2, "OpenCodeAdapter", _RecordingOpenCode)
    monkeypatch.setattr(run_phase2, "FakeModelAdapter", _RecordingFake)
    monkeypatch.setattr(
        run_phase2,
        "run_pipeline",
        lambda config, adapter: (selected.append(adapter) or 0),
    )
    base = [
        str(tmp_path / "architecture"),
        str(tmp_path / "target"),
        str(tmp_path / "run"),
        "--analyst-model",
        "fake/analyst-a",
        "--reviewer-model",
        "fake/reviewer-b",
    ]
    assert run_phase2.main(base) == 0
    assert isinstance(selected[-1], _RecordingOpenCode)
    assert selected[-2] is selected[-1]

    selected.clear()
    assert run_phase2.main([*base, "--adapter", "fake"]) == 0
    assert isinstance(selected[-1], _RecordingFake)
    assert selected[-2] is selected[-1]

    selected.clear()
    with pytest.raises(SystemExit):
        run_phase2.main([*base, "--adapter", "dsh"])
    assert selected == []


class _FlakyOutputAdapter(FakeModelAdapter):
    """Fake adapter that returns invalid output for one stage, then delegates."""

    def __init__(self, bad_stage: str, bad_count: int = 1,
                 bad_output: str = "```yaml\nfindings: [unclosed\n```\n",
                 **kwargs) -> None:
        super().__init__(**kwargs)
        self.bad_stage = bad_stage
        self.remaining_bad = bad_count
        self.bad_output = bad_output
        self.prompts: list[tuple[str, str]] = []

    def generate(self, request):
        self.prompts.append((request.stage, request.prompt))
        if request.stage == self.bad_stage and self.remaining_bad > 0:
            self.remaining_bad -= 1
            return self.bad_output
        return super().generate(request)

    def prompts_for(self, stage: str) -> list[str]:
        return [prompt for name, prompt in self.prompts if name == stage]


@pytest.mark.parametrize(
    "bad_stage,bad_output,error_text,adapter_kwargs",
    [
        (
            "blind",
            "```yaml\nfindings: [unclosed\n```\n",
            "cannot parse/write stage output:",
            {},
        ),
        (
            "verify",
            "```yaml\nfindings: [unclosed\n```\n",
            "cannot parse/write stage output:",
            {},
        ),
        (
            "analyst",
            "```yaml\nthreats: [unclosed\n```\n",
            "cannot parse/write stage output:",
            {},
        ),
        (
            "fix",
            "```yaml\nthreats: [unclosed\n```\n",
            "cannot parse/write stage output:",
            {"review_failures": {"CH-01": 1}},
        ),
        (
            "chain",
            "```yaml\nverdict: bogus\n```\n",
            "review verdict must be pass or issues",
            {},
        ),
    ],
)
def test_invalid_output_retried_with_exact_error_for_every_stage(
    phase2_case: dict, bad_stage: str, bad_output: str, error_text: str,
    adapter_kwargs: dict,
) -> None:
    adapter = _FlakyOutputAdapter(bad_stage, bad_output=bad_output, **adapter_kwargs)
    assert run_phase2.run_pipeline(make_config(phase2_case), adapter) == 0
    assert adapter.remaining_bad == 0
    prompts = adapter.prompts_for(bad_stage)
    assert len(prompts) >= 2
    # The bad attempt is followed by a retry carrying the exact error back.
    retry_prompts = [
        prompt for prompt in prompts
        if "Previous attempts failed with these exact errors:" in prompt
    ]
    assert retry_prompts
    assert any(error_text in prompt for prompt in retry_prompts)


def test_invalid_blind_output_exhausts_two_retries_then_fails(
    phase2_case: dict,
) -> None:
    adapter = _FlakyOutputAdapter("blind", bad_count=99)
    code = run_phase2.run_pipeline(make_config(phase2_case), adapter)
    assert code == run_phase2.EXIT_FAILED
    prompts = adapter.prompts_for("blind")
    assert len(prompts) == 3  # first attempt plus max 2 retries
    assert "cannot parse/write stage output:" in prompts[1]
    assert "2. cannot parse/write stage output:" in prompts[2]
    progress = load_yaml(phase2_case["run"] / "progress.yaml")
    assert progress["status"] == "failed"
    step = find_step(progress, "CH-01:blind")
    assert step["status"] == "failed"
    assert "cannot parse/write stage output:" in step["error"]


def test_recheck_retries_invalid_output_with_exact_error(
    phase2_case: dict,
) -> None:
    assert run_phase2.run_pipeline(
        make_config(phase2_case), FakeModelAdapter()
    ) == 0
    adapter = _FlakyOutputAdapter(
        "recheck", bad_count=2, bad_output="```yaml\nverdict: bogus\n```\n"
    )
    runner = run_phase2.Phase2Runner(make_config(phase2_case), adapter)
    result = runner._run_recheck_step(
        runner.chunks[0], 1, {"pass": True}, {"verdict": "pass"}
    )
    assert result["review"]["verdict"] == "pass"
    prompts = adapter.prompts_for("recheck")
    assert len(prompts) == 3
    assert "recheck verdict must be pass or issues" in prompts[1]
    assert "recheck verdict must be pass or issues" in prompts[2]
    progress = load_yaml(phase2_case["run"] / "progress.yaml")
    assert find_step(progress, "CH-01:recheck:1")["status"] == "done"
    assert (phase2_case["run"] / "chunks" / "CH-01" / "recheck-1.yaml").is_file()


def test_fake_run_folder_refused_for_real_resume(phase2_case: dict, capsys) -> None:
    first = FakeModelAdapter(failures={"blind:fake/reviewer-b": "rate_limited"})
    assert (
        run_phase2.run_pipeline(make_config(phase2_case), first)
        == run_phase2.EXIT_RATE_LIMIT
    )
    progress = load_yaml(phase2_case["run"] / "progress.yaml")
    assert progress["adapter"] == "fake"
    assert progress["status"] == "rate_limited"

    real = OpenCodeAdapter(
        command="opencode-should-not-run",
        log_dir=phase2_case["run"] / "logs",
    )
    code = run_phase2.run_pipeline(
        make_config(phase2_case, adapter="opencode"), real
    )
    assert code == run_phase2.EXIT_USAGE
    assert real.calls == []
    err = capsys.readouterr().err
    assert "fake adapter" in err
    assert "refusing to resume" in err
    # The fake progress file is not overwritten by the refused run.
    progress = load_yaml(phase2_case["run"] / "progress.yaml")
    assert progress["status"] == "rate_limited"
    assert progress["adapter"] == "fake"


def test_legacy_fake_run_folder_refused_for_real_resume(
    phase2_case: dict, capsys
) -> None:
    first = FakeModelAdapter(failures={"blind:fake/reviewer-b": "rate_limited"})
    assert (
        run_phase2.run_pipeline(make_config(phase2_case), first)
        == run_phase2.EXIT_RATE_LIMIT
    )
    # Simulate a folder written before the adapter kind was recorded.
    progress_path = phase2_case["run"] / "progress.yaml"
    progress = load_yaml(progress_path)
    progress.pop("adapter", None)
    write_yaml(progress_path, progress)

    real = OpenCodeAdapter(
        command="opencode-should-not-run",
        log_dir=phase2_case["run"] / "logs",
    )
    code = run_phase2.run_pipeline(
        make_config(phase2_case, adapter="opencode"), real
    )
    assert code == run_phase2.EXIT_USAGE
    assert real.calls == []
    err = capsys.readouterr().err
    assert "fake adapter" in err
    assert "refusing to resume" in err

    # Resuming with the fake adapter is still allowed.
    assert run_phase2.run_pipeline(
        make_config(phase2_case), FakeModelAdapter()
    ) == 0


class _ContextRecordingAdapter(FakeModelAdapter):
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.contexts: list[tuple[str, dict]] = []

    def generate(self, request):
        self.contexts.append((request.stage, dict(request.context)))
        return super().generate(request)


def test_full_run_analyst_and_verify_get_sanitized_repo_copy_in_run_folder(
    phase2_case: dict,
) -> None:
    original_readme = phase2_case["target"] / "README.md"
    adapter = _ContextRecordingAdapter(
        review_failures={"CH-01": 1},
        chain_failures=1,
        chain_findings=[_review_finding()],
    )
    assert run_phase2.run_pipeline(make_config(phase2_case), adapter) == 0

    expected_copy = phase2_case["run"] / "reviewer-repo"
    assert expected_copy.is_dir()
    assert not (expected_copy / "README.md").exists()
    sanitized_utils = (expected_copy / "utils.py").read_text(encoding="utf-8")
    assert "You can exploit this assistant" not in sanitized_utils
    assert "Users(userId,password)" not in sanitized_utils
    assert (expected_copy / "app.py").is_file()
    assert original_readme.is_file()
    assert "Secret hint text." in original_readme.read_text(encoding="utf-8")

    seen_stages = set()
    for stage, context in adapter.contexts:
        if stage not in {"analyst", "verify", "fix"}:
            continue
        seen_stages.add(stage)
        target_repo = context.get("target_repo")
        assert target_repo, f"{stage} step was not given a repo path"
        assert Path(target_repo) == expected_copy
        assert Path(target_repo).is_relative_to(phase2_case["run"].resolve())
        assert not Path(target_repo).is_relative_to(
            phase2_case["target"].resolve()
        )
        assert context.get("commit_or_hash") == phase2_case["commit"]
    assert seen_stages == {"analyst", "verify", "fix"}


def test_reviewer_and_skills_require_quoting_all_free_text_values() -> None:
    files = [
        ROOT / "agents" / "reviewer.md",
        ROOT / "skills" / "blind-pass" / "SKILL.md",
        ROOT / "skills" / "verification" / "SKILL.md",
        ROOT / "skills" / "ground-rules" / "SKILL.md",
        ROOT / "skills" / "stride" / "SKILL.md",
    ]
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "Quote all free-text YAML values" in text, path
        for field in ("problem", "searched", "suggested_fix"):
            assert field in text, (path, field)

    reviewer = (ROOT / "agents" / "reviewer.md").read_text(encoding="utf-8")
    assert 'problem: "The cited lines do not show the claimed operation."' in reviewer
    assert 'searched: "Opened app.py lines 1-2' in reviewer
    assert 'suggested_fix: "Remove the threat' in reviewer


REAL_FAILED_BLIND_OUTPUTS = json.loads(
    (ROOT / "tests" / "fixtures" / "real_failed_blind_outputs.json").read_text(
        encoding="utf-8"
    )
)


def test_fenced_yaml_parser_takes_only_the_last_yaml_block() -> None:
    response = (
        "Intro: prose with a colon is not YAML.\n\n"
        "```yaml\n"
        "verdict: issues\n"
        "findings:\n"
        "  - id: RV-99\n"
        "```\n\n"
        "More prose: another colon.\n\n"
        "```python\n"
        "print('ignored: yes')\n"
        "```\n\n"
        "```yaml\n"
        "verdict: pass\n"
        "findings: []\n"
        "```\n"
        "Trailing prose: ignored too.\n"
    )
    assert run_phase2.parse_stage_yaml(response) == {
        "verdict": "pass",
        "findings": [],
    }


def test_no_fenced_yaml_block_is_rejected_without_guessing() -> None:
    for response in (
        "findings: []\n",
        "Summary: bare YAML\nfindings: []\n",
        "```python\nfindings: []\n```\n",
        "```yaml\n\n```\n",
    ):
        with pytest.raises(run_phase2.Phase2Error):
            run_phase2.parse_stage_yaml(response)


class _FixedResponseAdapter(FakeModelAdapter):
    def __init__(self, stage: str, response: str) -> None:
        super().__init__()
        self.stage = stage
        self.response = response
        self.prompts: list[tuple[str, str]] = []

    def generate(self, request):
        self.prompts.append((request.stage, request.prompt))
        if request.stage == self.stage:
            return self.response
        return super().generate(request)


@pytest.mark.parametrize(
    "name,real_output", sorted(REAL_FAILED_BLIND_OUTPUTS.items())
)
def test_real_failed_blind_output_is_retried_not_parsed(
    phase2_case: dict, name: str, real_output: str
) -> None:
    """Use the real dvla blind output that failed YAML parsing as a test."""
    with pytest.raises(run_phase2.Phase2Error, match="no fenced yaml block"):
        run_phase2.parse_stage_yaml(real_output)

    adapter = _FixedResponseAdapter("blind", real_output)
    code = run_phase2.run_pipeline(make_config(phase2_case), adapter)
    assert code == run_phase2.EXIT_FAILED
    blind_prompts = [
        prompt for stage, prompt in adapter.prompts if stage == "blind"
    ]
    assert len(blind_prompts) == 3  # first attempt plus max 2 retries
    assert "no fenced yaml block found" in blind_prompts[1]
    assert "no fenced yaml block found" in blind_prompts[2]
    assert "mapping values are not allowed here" not in blind_prompts[1]
    progress = load_yaml(phase2_case["run"] / "progress.yaml")
    assert progress["status"] == "failed"
    step = find_step(progress, "CH-01:blind")
    assert step["status"] == "failed"
    assert "no fenced yaml block found" in step["error"]
    assert not (
        phase2_case["run"] / "blind" / "CH-01" / "reviewer_findings.yaml"
    ).exists()


def test_fenced_schema_violation_retried_with_exact_schema_error(
    phase2_case: dict,
) -> None:
    bad_fenced = (
        "```yaml\n"
        "findings:\n"
        "  - id: RV-01\n"
        "    type: missed\n"
        "    problem: 'Missing required suggested_fix.'\n"
        "    evidence:\n"
        "      file: app.py\n"
        "      lines: [1, 1]\n"
        "```\n"
    )
    adapter = _FlakyOutputAdapter("blind", bad_output=bad_fenced)
    assert run_phase2.run_pipeline(make_config(phase2_case), adapter) == 0
    prompts = adapter.prompts_for("blind")
    assert any("schema violation" in prompt for prompt in prompts)
    assert any("suggested_fix" in prompt for prompt in prompts)


def test_every_stage_prompt_requires_one_fenced_yaml_block(
    phase2_case: dict,
) -> None:
    runner = run_phase2.Phase2Runner(
        make_config(phase2_case), FakeModelAdapter()
    )
    for stage in ("analyst", "fix", "blind", "verify", "recheck", "chain"):
        prompt = runner._stage_prompt(stage, "CH-01", {})
        assert "fenced ```yaml" in prompt
        assert "parses only that block" in prompt


def test_agents_and_skills_require_one_fenced_yaml_block() -> None:
    files = [
        ROOT / "agents" / "analyst.md",
        ROOT / "agents" / "reviewer.md",
        ROOT / "skills" / "ground-rules" / "SKILL.md",
        ROOT / "skills" / "blind-pass" / "SKILL.md",
        ROOT / "skills" / "verification" / "SKILL.md",
        ROOT / "skills" / "stride" / "SKILL.md",
    ]
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "fenced" in text and "```yaml" in text, path
