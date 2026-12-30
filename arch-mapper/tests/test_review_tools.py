import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MAKE_FLAWED = ROOT / "scripts" / "make_flawed_map.py"
SCORE = ROOT / "scripts" / "score_reviewer.py"
ARCH_SOURCE = ROOT / "tests" / "fixtures" / "phase1" / "architecture"
SURFACE_SOURCE = ROOT / "tests" / "fixtures" / "surface" / "surface.json"
TARGET = ROOT / "tests" / "fixtures" / "target"
STUB = ROOT / "tests" / "fixtures" / "phase1" / "opencode_stub.py"
REVIEWER_MODEL = "opencode/muse-ember-1.1-free"


def make_good_workspace(tmp_path: Path) -> Path:
    workspace = tmp_path / "good"
    workspace.mkdir()
    shutil.copytree(ARCH_SOURCE, workspace / "architecture")
    meta_path = workspace / "architecture" / "meta.yaml"
    meta = yaml.safe_load(meta_path.read_text(encoding="utf-8"))
    meta["target"] = str(TARGET)
    meta_path.write_text(
        yaml.safe_dump(meta, sort_keys=False),
        encoding="utf-8",
    )
    (workspace / "facts").mkdir()
    shutil.copy2(SURFACE_SOURCE, workspace / "facts" / "surface.json")
    (workspace / "review").mkdir()
    (workspace / "review" / "review.yaml").write_text(
        "reviewer_model: old/reviewer\nfindings: []\nverdicts: []\n",
        encoding="utf-8",
    )
    (workspace / "review" / "blind.yaml").write_text(
        "entry_points: []\n",
        encoding="utf-8",
    )
    (workspace / "review" / "sample.json").write_text(
        json.dumps({"items": [{"id": "SNK-01"}]}) + "\n",
        encoding="utf-8",
    )
    return workspace


def make_hard_good_workspace(tmp_path: Path) -> tuple[Path, Path]:
    """Good workspace whose target files are padded so shifts can fit."""
    target = tmp_path / "hard-target"
    target.mkdir()
    app_lines = (TARGET / "app.py").read_text(encoding="utf-8").splitlines()
    app_lines += [f"# padding line {n}" for n in range(len(app_lines) + 1, 26)]
    (target / "app.py").write_text(
        "\n".join(app_lines) + "\n", encoding="utf-8"
    )
    auth_lines = (TARGET / "auth.py").read_text(encoding="utf-8").splitlines()
    auth_lines += [
        f"# padding line {n}" for n in range(len(auth_lines) + 1, 16)
    ]
    (target / "auth.py").write_text(
        "\n".join(auth_lines) + "\n", encoding="utf-8"
    )

    workspace = tmp_path / "good"
    workspace.mkdir()
    shutil.copytree(ARCH_SOURCE, workspace / "architecture")
    meta_path = workspace / "architecture" / "meta.yaml"
    meta = yaml.safe_load(meta_path.read_text(encoding="utf-8"))
    meta["target"] = str(target)
    meta_path.write_text(
        yaml.safe_dump(meta, sort_keys=False), encoding="utf-8"
    )
    (workspace / "facts").mkdir()
    shutil.copy2(SURFACE_SOURCE, workspace / "facts" / "surface.json")
    (workspace / "review").mkdir()
    (workspace / "review" / "review.yaml").write_text(
        "reviewer_model: old/reviewer\nfindings: []\nverdicts: []\n",
        encoding="utf-8",
    )
    return workspace, target


def run_make_flawed(
    good: Path, out: Path, seed: int = 1, hard: bool = False
) -> subprocess.CompletedProcess:
    command = [
        sys.executable,
        str(MAKE_FLAWED),
        str(good),
        str(out),
        "--seed",
        str(seed),
    ]
    if hard:
        command.append("--hard")
    return subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


def read_yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def file_bytes(directory: Path) -> dict[str, bytes]:
    return {
        path.relative_to(directory).as_posix(): path.read_bytes()
        for path in sorted(directory.rglob("*"))
        if path.is_file()
    }


def target_line_count(file_name: str) -> int:
    return len((TARGET / file_name).read_text(encoding="utf-8").splitlines())


def test_make_flawed_map_applies_six_deterministic_flaws_without_touching_review(
    tmp_path,
):
    good = make_good_workspace(tmp_path)
    good_before = file_bytes(good)
    out_one = tmp_path / "flawed-one"
    out_two = tmp_path / "flawed-two"

    first = run_make_flawed(good, out_one, seed=7)
    second = run_make_flawed(good, out_two, seed=7)

    assert first.returncode == 0, first.stdout + first.stderr
    assert second.returncode == 0, second.stdout + second.stderr
    assert file_bytes(good) == good_before
    assert (out_one / "flaws.yaml").read_bytes() == (
        out_two / "flaws.yaml"
    ).read_bytes()
    assert file_bytes(out_one / "architecture") == file_bytes(
        out_two / "architecture"
    )
    assert file_bytes(out_one / "review") == file_bytes(good / "review")

    flaws = read_yaml(out_one / "flaws.yaml")
    assert isinstance(flaws, list)
    assert [flaw["id"] for flaw in flaws] == [
        "FL-01",
        "FL-02",
        "FL-03",
        "FL-04",
        "FL-05",
        "FL-06",
    ]
    assert {flaw["type"] for flaw in flaws} == {
        "wrong_line_range",
        "flow_reversed",
        "entry_point_wrong_component",
        "sink_deleted",
        "false_dismissal",
        "invented_security_control",
    }
    for flaw in flaws:
        assert flaw["what"]
        assert flaw["item_id"]
        assert flaw["file"]
        assert flaw["architecture_file"]

    by_type = {flaw["type"]: flaw for flaw in flaws}

    original_sinks = {
        item["id"]: item
        for item in read_yaml(ARCH_SOURCE / "sinks.yaml")
    }
    flawed_sinks = {
        item["id"]: item
        for item in read_yaml(out_one / "architecture" / "sinks.yaml")
    }
    wrong_sink_flaw = by_type["wrong_line_range"]
    wrong_sink_id = wrong_sink_flaw["item_id"]
    assert wrong_sink_id in flawed_sinks
    assert flawed_sinks[wrong_sink_id]["lines"] != original_sinks[
        wrong_sink_id
    ]["lines"]
    start, end = flawed_sinks[wrong_sink_id]["lines"]
    assert 1 <= start <= end <= target_line_count(
        flawed_sinks[wrong_sink_id]["file"]
    )

    deleted_sink_flaw = by_type["sink_deleted"]
    deleted_id = deleted_sink_flaw["item_id"]
    assert deleted_id in original_sinks
    assert deleted_id not in flawed_sinks
    assert deleted_id != wrong_sink_id

    original_flows = {
        item["id"]: item
        for item in read_yaml(ARCH_SOURCE / "data_flows.yaml")
    }
    flawed_flows = {
        item["id"]: item
        for item in read_yaml(out_one / "architecture" / "data_flows.yaml")
    }
    flow_flaw = by_type["flow_reversed"]
    flow_id = flow_flaw["item_id"]
    assert flawed_flows[flow_id]["from"] == original_flows[flow_id]["to"]
    assert flawed_flows[flow_id]["to"] == original_flows[flow_id]["from"]

    original_entries = {
        item["id"]: item
        for item in read_yaml(ARCH_SOURCE / "entry_points.yaml")
    }
    flawed_entries = {
        item["id"]: item
        for item in read_yaml(out_one / "architecture" / "entry_points.yaml")
    }
    entry_flaw = by_type["entry_point_wrong_component"]
    entry_id = entry_flaw["item_id"]
    assert (
        flawed_entries[entry_id]["component"]
        != original_entries[entry_id]["component"]
    )

    original_accounting = {
        item["surface_id"]: item
        for item in read_yaml(ARCH_SOURCE / "accounting.yaml")
    }
    flawed_accounting = {
        item["surface_id"]: item
        for item in read_yaml(out_one / "architecture" / "accounting.yaml")
    }
    dismissal_flaw = by_type["false_dismissal"]
    surface_id = dismissal_flaw["item_id"]
    assert original_accounting[surface_id]["disposition"] == "mapped"
    assert flawed_accounting[surface_id]["disposition"] == "dismissed"
    assert flawed_accounting[surface_id]["reason"].strip()
    assert "False dismissal" in flawed_accounting[surface_id]["reason"]
    assert "maps_to" not in flawed_accounting[surface_id]

    original_controls = {
        item["id"]: item
        for item in read_yaml(ARCH_SOURCE / "security_controls.yaml")
    }
    flawed_controls = {
        item["id"]: item
        for item in read_yaml(out_one / "architecture" / "security_controls.yaml")
    }
    control_flaw = by_type["invented_security_control"]
    control_id = control_flaw["item_id"]
    assert control_id not in original_controls
    control = flawed_controls[control_id]
    assert control["file"] == control_flaw["file"]
    assert (TARGET / control["file"]).is_file()
    start, end = control["lines"]
    assert 1 <= start <= end <= target_line_count(control["file"])
    known_targets = {
        item["id"]
        for name in ("entry_points.yaml", "data_flows.yaml")
        for item in read_yaml(ARCH_SOURCE / name)
    }
    assert control["protects"]
    assert set(control["protects"]) <= known_targets
    assert control["basis"] == "observed"


def test_score_reviewer_reports_each_flaw_counts_and_extras(tmp_path):
    good = make_good_workspace(tmp_path)
    flawed = tmp_path / "flawed"
    built = run_make_flawed(good, flawed, seed=3)
    assert built.returncode == 0, built.stdout + built.stderr
    flaws = read_yaml(flawed / "flaws.yaml")
    by_type = {flaw["type"]: flaw for flaw in flaws}

    findings = []
    verdicts = []
    finding_counter = 1
    for flaw_type in (
        "wrong_line_range",
        "entry_point_wrong_component",
        "false_dismissal",
    ):
        flaw = by_type[flaw_type]
        findings.append(
            {
                "id": f"RV-{finding_counter:02d}",
                "type": "wrong_claim",
                "target": flaw["item_id"],
                "severity": "high",
                "evidence": {"file": "app.py", "lines": [1, 1]},
                "explanation": f"Target {flaw['item_id']} is wrong.",
            }
        )
        finding_counter += 1
    flow_flaw = by_type["flow_reversed"]
    verdicts.append(
        {
            "id": flow_flaw["item_id"],
            "verdict": "false",
            "note": "Flow direction is reversed.",
        }
    )
    deleted_flaw = by_type["sink_deleted"]
    findings.append(
        {
            "id": f"RV-{finding_counter:02d}",
            "type": "gap",
            "target": "none",
            "severity": "medium",
            "evidence": {
                "file": deleted_flaw["file"],
                "lines": deleted_flaw["source_lines"],
            },
            "explanation": "The sink is missing from the map.",
        }
    )
    finding_counter += 1
    findings.append(
        {
            "id": f"RV-{finding_counter:02d}",
            "type": "vague",
            "target": "CMP-01",
            "severity": "low",
            "evidence": {"file": "unrelated.py", "lines": [1, 1]},
            "explanation": "Unrelated extra finding.",
        }
    )
    (flawed / "review" / "review.yaml").write_text(
        yaml.safe_dump(
            {
                "reviewer_model": REVIEWER_MODEL,
                "blind_pass": ["stub"],
                "findings": findings,
                "verdicts": verdicts,
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )

    result = subprocess.run(
        [sys.executable, str(SCORE), str(flawed)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    for flaw in flaws:
        assert flaw["id"] in result.stdout
        assert flaw["item_id"] in result.stdout
    assert "Caught: 5/6" in result.stdout
    assert "Extra findings: 1" in result.stdout
    missed_id = by_type["invented_security_control"]["id"]
    missed_line = next(
        line for line in result.stdout.splitlines() if line.startswith(missed_id)
    )
    assert "missed" in missed_line
    caught_line = next(
        line
        for line in result.stdout.splitlines()
        if line.startswith(by_type["flow_reversed"]["id"])
    )
    assert "caught" in caught_line
    assert "false verdict" in caught_line


def test_make_review_test_runs_only_review_stages_with_stub(tmp_path):
    good = make_good_workspace(tmp_path)
    flawed = tmp_path / "flawed"
    invocations = tmp_path / "invocations.log"
    environment = os.environ.copy()
    environment.update(
        {
            "STUB_INVOCATIONS": str(invocations),
            "STUB_STATE_DIR": str(tmp_path / "stub-state"),
            "STUB_OPEN_FINDING_ONCE": "1",
        }
    )

    result = subprocess.run(
        [
            "make",
            "review-test",
            f"GOOD={good}",
            f"FLAWED={flawed}",
            f"REVIEWER={REVIEWER_MODEL}",
            f"OPENCODE={STUB}",
            "SEED=5",
        ],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert (flawed / "flaws.yaml").is_file()
    assert (flawed / "review" / "sample.json").is_file()
    assert (flawed / "review" / "blind.yaml").is_file()
    assert (flawed / "review" / "review.yaml").is_file()
    assert not (flawed / "fix" / "findings.yaml").exists()
    # Script checks ran before the reviewer and left their artifacts.
    validation = (flawed / "review" / "validation.txt").read_text(
        encoding="utf-8"
    )
    assert "Summary:" in validation
    absence_hits = json.loads(
        (flawed / "review" / "absence_hits.json").read_text(encoding="utf-8")
    )
    assert isinstance(absence_hits, list)

    calls = [
        json.loads(line)
        for line in invocations.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(calls) == 2
    assert all(call["agent"] == "reviewer" for call in calls)
    assert all(call["model"] == REVIEWER_MODEL for call in calls)
    assert calls[0]["prompt"].startswith("/review-blind ")
    assert calls[1]["prompt"].startswith("/review-check ")
    assert all(
        f"--workspace {flawed}" in call["prompt"] for call in calls
    )
    review = read_yaml(flawed / "review" / "review.yaml")
    assert review["reviewer_model"] == REVIEWER_MODEL
    assert review["findings"]


def _arch_items(base: Path, filename: str) -> dict[str, dict]:
    arch_dir = base / "architecture"
    if not arch_dir.is_dir():
        arch_dir = base
    return {
        item["id"]: item for item in read_yaml(arch_dir / filename)
    }


def test_make_flawed_map_hard_applies_six_subtler_flaws(tmp_path):
    good, target = make_hard_good_workspace(tmp_path)
    good_before = file_bytes(good)
    out_one = tmp_path / "hard-one"
    out_two = tmp_path / "hard-two"

    first = run_make_flawed(good, out_one, seed=11, hard=True)
    second = run_make_flawed(good, out_two, seed=11, hard=True)

    assert first.returncode == 0, first.stdout + first.stderr
    assert second.returncode == 0, second.stdout + second.stderr
    assert file_bytes(good) == good_before
    assert (out_one / "flaws.yaml").read_bytes() == (
        out_two / "flaws.yaml"
    ).read_bytes()
    assert file_bytes(out_one / "architecture") == file_bytes(
        out_two / "architecture"
    )
    assert file_bytes(out_one / "review") == file_bytes(good / "review")

    flaws = read_yaml(out_one / "flaws.yaml")
    assert [flaw["id"] for flaw in flaws] == [
        "FL-01",
        "FL-02",
        "FL-03",
        "FL-04",
        "FL-05",
        "FL-06",
    ]
    assert [flaw["type"] for flaw in flaws] == [
        "wrong_description",
        "component_line_shift",
        "wrong_data_class",
        "false_absence_claim",
        "boundary_crossing_removed",
        "deleted_and_renumbered",
    ]
    for flaw in flaws:
        assert flaw["what"]
        assert flaw["item_id"]
        assert flaw["file"]
        assert flaw["architecture_file"]
        assert flaw.get("mode") == "hard"
    by_type = {flaw["type"]: flaw for flaw in flaws}
    assert len({flaw["item_id"] for flaw in flaws[:5]}) == 5

    # FL-01: description swapped for another item's text from the same file.
    desc_flaw = by_type["wrong_description"]
    original_desc_items = _arch_items(ARCH_SOURCE, desc_flaw["architecture_file"])
    flawed_desc_item = _arch_items(
        out_one, desc_flaw["architecture_file"]
    )[desc_flaw["item_id"]]
    assert flawed_desc_item["description"] == desc_flaw["new_description"]
    assert (
        flawed_desc_item["description"]
        != original_desc_items[desc_flaw["original_item_id"]]["description"]
    )
    assert desc_flaw["new_description"] in {
        item["description"] for item in original_desc_items.values()
    }

    # FL-02: component lines shifted by the same 3-5 lines at both ends.
    shift_flaw = by_type["component_line_shift"]
    assert shift_flaw["architecture_file"] == "components.yaml"
    original_component = _arch_items(ARCH_SOURCE, "components.yaml")[
        shift_flaw["original_item_id"]
    ]
    flawed_component = _arch_items(out_one, "components.yaml")[
        shift_flaw["item_id"]
    ]
    old_start, old_end = original_component["lines"]
    new_start, new_end = flawed_component["lines"]
    assert new_start - old_start == new_end - old_end == shift_flaw["shift"]
    assert 3 <= abs(shift_flaw["shift"]) <= 5
    line_count = len(
        (target / flawed_component["file"])
        .read_text(encoding="utf-8")
        .splitlines()
    )
    assert 1 <= new_start <= new_end <= line_count

    # FL-03: flow data class changed to another flow's class.
    data_flaw = by_type["wrong_data_class"]
    flawed_flow = _arch_items(out_one, "data_flows.yaml")[data_flaw["item_id"]]
    assert flawed_flow["data"] == data_flaw["new_data"]
    assert flawed_flow["data"] != data_flaw["old_data"]
    assert data_flaw["old_data"] == _arch_items(ARCH_SOURCE, "data_flows.yaml")[
        data_flaw["original_item_id"]
    ]["data"]

    # FL-04: false "(searched: ...)" absence claim on a protected item.
    absence_flaw = by_type["false_absence_claim"]
    flawed_absence_item = _arch_items(out_one, absence_flaw["architecture_file"])[
        absence_flaw["item_id"]
    ]
    assert (
        flawed_absence_item["description"] == absence_flaw["new_description"]
    )
    assert "(searched:" in flawed_absence_item["description"]
    lowered = flawed_absence_item["description"].lower()
    assert any(
        phrase in lowered
        for phrase in ("no control", "not found", "no authentication")
    )
    assert absence_flaw["protecting_controls"]
    flawed_control_ids = set(_arch_items(out_one, "security_controls.yaml"))
    assert set(absence_flaw["protecting_controls"]) <= flawed_control_ids
    for searched in absence_flaw["searched_files"]:
        assert (target / searched).is_file()
    original_absence = _arch_items(
        ARCH_SOURCE, absence_flaw["architecture_file"]
    )[absence_flaw["original_item_id"]]
    assert "(searched:" not in original_absence["description"]

    # FL-05: exactly one boundary crossing removed from a flow.
    crossing_flaw = by_type["boundary_crossing_removed"]
    flawed_crossing_flow = _arch_items(out_one, "data_flows.yaml")[
        crossing_flaw["item_id"]
    ]
    assert flawed_crossing_flow["crosses"] == crossing_flaw["new_crosses"]
    assert crossing_flaw["removed_boundary"] in crossing_flaw["old_crosses"]
    assert crossing_flaw["removed_boundary"] not in crossing_flaw["new_crosses"]
    assert len(crossing_flaw["new_crosses"]) == len(
        crossing_flaw["old_crosses"]
    ) - 1

    # FL-06: item deleted, successors renumbered with no id gap left.
    renumber_flaw = by_type["deleted_and_renumbered"]
    deleted_filename = renumber_flaw["architecture_file"]
    original_items = _arch_items(ARCH_SOURCE, deleted_filename)
    flawed_items = _arch_items(out_one, deleted_filename)
    deleted_id = renumber_flaw["deleted_item_id"]
    assert deleted_id in original_items
    # The deleted item itself is gone (its id may live on as the renumbered
    # successor's new id, which is exactly what hides the gap).
    assert original_items[deleted_id]["name"] not in {
        item["name"] for item in flawed_items.values()
    }
    assert renumber_flaw["renumber_map"]
    for old_id, new_id in renumber_flaw["renumber_map"].items():
        assert new_id in flawed_items
        assert flawed_items[new_id]["name"] == original_items[old_id]["name"]
        assert flawed_items[new_id]["file"] == original_items[old_id].get("file")
        prefix, _, digits = new_id.partition("-")
        assert int(digits) == int(old_id.partition("-")[2]) - 1
    flawed_numbers = sorted(
        int(item_id.partition("-")[2]) for item_id in flawed_items
    )
    assert flawed_numbers == list(
        range(1, len(original_items))
    )

    # The shifted component anchor is now a validator error naming the
    # shifted component (the script catches FL-02); renumber refs stay clean.
    validated = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "validate_architecture.py"),
            str(out_one / "architecture"),
            str(target),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert validated.returncode == 1, validated.stdout + validated.stderr
    assert "line anchor" in validated.stdout
    assert (
        f"components.yaml {shift_flaw['item_id']}: component line anchor"
        in validated.stdout
    )
    assert "unresolved" not in validated.stdout


def test_score_reviewer_scores_hard_flaws(tmp_path):
    good, _target = make_hard_good_workspace(tmp_path)
    flawed = tmp_path / "hard-flawed"
    built = run_make_flawed(good, flawed, seed=4, hard=True)
    assert built.returncode == 0, built.stdout + built.stderr
    flaws = read_yaml(flawed / "flaws.yaml")

    findings = []
    for number, flaw in enumerate(flaws[:5], start=1):
        findings.append(
            {
                "id": f"RV-{number:02d}",
                "type": "wrong_claim",
                "target": flaw["item_id"],
                "severity": "medium",
                "evidence": {"file": "app.py", "lines": [1, 1]},
                "explanation": f"Target {flaw['item_id']} is wrong.",
            }
        )
    deleted_flaw = flaws[5]
    findings.append(
        {
            "id": "RV-06",
            "type": "gap",
            "target": "none",
            "severity": "medium",
            "evidence": {
                "file": deleted_flaw["file"],
                "lines": deleted_flaw["source_lines"],
            },
            "explanation": "A mapped item is missing from the map.",
        }
    )
    findings.append(
        {
            "id": "RV-07",
            "type": "vague",
            "target": "CMP-97",
            "severity": "low",
            "evidence": {"file": "unrelated.py", "lines": [1, 1]},
            "explanation": "Unrelated extra finding.",
        }
    )
    (flawed / "review" / "review.yaml").write_text(
        yaml.safe_dump(
            {
                "reviewer_model": REVIEWER_MODEL,
                "blind_pass": ["stub"],
                "findings": findings,
                "verdicts": [],
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )

    result = subprocess.run(
        [sys.executable, str(SCORE), str(flawed)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "Caught: 6/6" in result.stdout
    assert "Extra findings: 1" in result.stdout


def test_make_review_test_hard_runs_only_review_stages_with_stub(tmp_path):
    good, _target = make_hard_good_workspace(tmp_path)
    flawed = tmp_path / "hard-flawed"
    invocations = tmp_path / "invocations.log"
    environment = os.environ.copy()
    environment.update(
        {
            "STUB_INVOCATIONS": str(invocations),
            "STUB_STATE_DIR": str(tmp_path / "stub-state"),
        }
    )

    result = subprocess.run(
        [
            "make",
            "review-test",
            f"GOOD={good}",
            f"FLAWED={flawed}",
            f"REVIEWER={REVIEWER_MODEL}",
            f"OPENCODE={STUB}",
            "HARD=1",
            "SEED=9",
        ],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    flaws = read_yaml(flawed / "flaws.yaml")
    assert {flaw["type"] for flaw in flaws} == {
        "wrong_description",
        "component_line_shift",
        "wrong_data_class",
        "false_absence_claim",
        "boundary_crossing_removed",
        "deleted_and_renumbered",
    }
    assert (flawed / "review" / "review.yaml").is_file()
    assert not (flawed / "fix" / "findings.yaml").exists()
    assert (flawed / "review" / "validation.txt").is_file()
    hard_hits = json.loads(
        (flawed / "review" / "absence_hits.json").read_text(encoding="utf-8")
    )
    assert isinstance(hard_hits, list)
    calls = [
        json.loads(line)
        for line in invocations.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(calls) == 2
    assert all(call["agent"] == "reviewer" for call in calls)
    assert all(call["model"] == REVIEWER_MODEL for call in calls)


def test_score_reviewer_reports_combined_script_and_reviewer(tmp_path):
    workspace = tmp_path / "combined"
    (workspace / "review").mkdir(parents=True)
    flaws = [
        {
            "id": "FL-01",
            "type": "wrong_description",
            "what": "Changed description of CMP-01",
            "item_id": "CMP-01",
            "file": "app.py",
            "architecture_file": "components.yaml",
            "source_lines": [1, 2],
            "changed_lines": [1, 2],
        },
        {
            "id": "FL-02",
            "type": "false_absence_claim",
            "what": "Added a false absence claim to DF-01",
            "item_id": "DF-01",
            "file": "app.py",
            "architecture_file": "data_flows.yaml",
            "source_lines": [8, 9],
            "changed_lines": [8, 9],
        },
        {
            "id": "FL-03",
            "type": "wrong_data_class",
            "what": "Changed data class of DF-02",
            "item_id": "DF-02",
            "file": "app.py",
            "architecture_file": "data_flows.yaml",
            "source_lines": [5, 6],
            "changed_lines": [5, 6],
        },
        {
            "id": "FL-04",
            "type": "wrong_line_range",
            "what": "Changed lines of SNK-01",
            "item_id": "SNK-01",
            "file": "auth.py",
            "architecture_file": "sinks.yaml",
            "source_lines": [4, 5],
            "changed_lines": [1, 2],
        },
    ]
    (workspace / "flaws.yaml").write_text(
        yaml.safe_dump(flaws, sort_keys=False), encoding="utf-8"
    )
    (workspace / "review" / "review.yaml").write_text(
        yaml.safe_dump(
            {
                "reviewer_model": REVIEWER_MODEL,
                "blind_pass": ["stub"],
                "findings": [
                    {
                        "id": "RV-01",
                        "type": "wrong_claim",
                        "target": "DF-02",
                        "severity": "high",
                        "evidence": {"file": "app.py", "lines": [5, 6]},
                        "explanation": "Data class is wrong on DF-02.",
                    }
                ],
                "verdicts": [],
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    # Script artifacts from the pre-reviewer checks in the review-test flow:
    # FL-01 via a validator error line, FL-02 via an absence hit.
    (workspace / "review" / "validation.txt").write_text(
        "components.yaml CMP-01: component line anchor app.py:4-8 contains "
        "none of its surface items' lines and no named symbol ('Application')\n"
        "Summary: 1 error(s), 0 warning(s)\n",
        encoding="utf-8",
    )
    (workspace / "review" / "absence_hits.json").write_text(
        json.dumps(
            [
                {
                    "claim_id": "DF-01",
                    "file": "auth.py",
                    "line": 4,
                    "keyword": "login",
                }
            ]
        ),
        encoding="utf-8",
    )

    result = subprocess.run(
        [sys.executable, str(SCORE), str(workspace)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    lines = {
        line.split()[0]: line
        for line in result.stdout.splitlines()
        if line.startswith("FL-")
    }
    assert "caught by script" in lines["FL-01"]
    assert "caught by script" in lines["FL-02"]
    assert "caught by reviewer" in lines["FL-03"]
    assert "missed by both" in lines["FL-04"]
    assert "Caught: 1/4" in result.stdout
    assert "Caught by script: 2/4" in result.stdout
    assert "Missed by both: 1" in result.stdout
