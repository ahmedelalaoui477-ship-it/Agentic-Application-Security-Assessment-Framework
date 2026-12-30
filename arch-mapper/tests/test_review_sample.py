import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "review_sample.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
VALID = FIXTURES / "valid"
TARGET = FIXTURES / "target"
RANDOM_SAMPLE_FILES = (
    "components.yaml",
    "entry_points.yaml",
    "data_flows.yaml",
    "security_controls.yaml",
)
INFERRED_FILES = RANDOM_SAMPLE_FILES + ("sinks.yaml",)


def run_sample(tmp_path: Path, seed: int = 1) -> tuple[subprocess.CompletedProcess, dict]:
    out = tmp_path / "review" / "sample.json"
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(VALID),
            "--seed",
            str(seed),
            "--out",
            str(out),
        ],
        capture_output=True,
        text=True,
    )
    document = json.loads(out.read_text(encoding="utf-8")) if out.is_file() else {}
    return result, document


def load_items() -> dict[str, list[dict]]:
    return {
        filename: yaml.safe_load((VALID / filename).read_text(encoding="utf-8")) or []
        for filename in INFERRED_FILES + ("accounting.yaml",)
    }


def test_sample_contains_all_required_categories(tmp_path):
    result, document = run_sample(tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr
    by_id = {item["id"]: item for item in document["items"]}

    accounting = load_items()["accounting.yaml"]
    dismissed = {
        entry["surface_id"]
        for entry in accounting
        if entry.get("disposition") == "dismissed"
    }
    assert dismissed
    assert dismissed <= set(by_id)
    for surface_id in dismissed:
        assert "dismissed" in by_id[surface_id]["reasons"]

    sinks = {item["id"] for item in load_items()["sinks.yaml"]}
    assert sinks
    assert sinks <= set(by_id)
    for sink_id in sinks:
        assert "sink" in by_id[sink_id]["reasons"]

    inferred = {
        item["id"]
        for filename in INFERRED_FILES
        for item in load_items()[filename]
        if item.get("basis") == "inferred"
    }
    assert inferred
    assert inferred <= set(by_id)
    for item_id in inferred:
        assert "inferred" in by_id[item_id]["reasons"]


def test_small_map_samples_all_remaining_items(tmp_path):
    # The VALID fixture has far fewer than 80 items, so every component,
    # entry point, flow and control is sampled.
    result, document = run_sample(tmp_path, seed=1)
    items = load_items()

    remaining = {
        item["id"]
        for filename in RANDOM_SAMPLE_FILES
        for item in items[filename]
    }
    sampled_ids = set(document["sampled_ids"])

    assert result.returncode == 0, result.stdout + result.stderr
    assert document["total_items"] < 80
    assert remaining <= sampled_ids
    assert not any(
        "random" in item["reasons"] for item in document["items"]
    )
    small_entries = [
        item for item in document["items"] if "small_map" in item["reasons"]
    ]
    assert small_entries
    for entry in small_entries:
        assert entry["source"] in RANDOM_SAMPLE_FILES


def _write_items(architecture: Path, filename: str, items: list[dict]) -> None:
    architecture.mkdir(parents=True, exist_ok=True)
    (architecture / filename).write_text(
        yaml.safe_dump(items, sort_keys=False), encoding="utf-8"
    )


def _synthetic_architecture(tmp_path: Path, counts: dict[str, int]) -> Path:
    architecture = tmp_path / "architecture"
    prefixes = {
        "components.yaml": "CMP",
        "trust_boundaries.yaml": "TB",
        "entry_points.yaml": "EP",
        "data_flows.yaml": "DF",
        "security_controls.yaml": "SC",
        "sinks.yaml": "SNK",
    }
    for filename, prefix in prefixes.items():
        items = [
            {
                "id": f"{prefix}-{number:02d}",
                "name": f"Item {number}",
                "description": f"Synthetic {filename} item {number}.",
                "basis": "observed",
            }
            for number in range(1, counts.get(filename, 0) + 1)
        ]
        _write_items(architecture, filename, items)
    _write_items(architecture, "accounting.yaml", [])
    return architecture


def run_sample_for(architecture: Path, tmp_path: Path, seed: int = 1):
    out = tmp_path / "review" / "sample.json"
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(architecture),
            "--seed",
            str(seed),
            "--out",
            str(out),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    document = json.loads(out.read_text(encoding="utf-8")) if out.is_file() else {}
    return result, document


def test_large_map_keeps_seeded_random_portion(tmp_path):
    architecture = _synthetic_architecture(
        tmp_path,
        {
            "components.yaml": 30,
            "trust_boundaries.yaml": 5,
            "entry_points.yaml": 20,
            "data_flows.yaml": 20,
            "security_controls.yaml": 15,
            "sinks.yaml": 5,
        },
    )
    result, document = run_sample_for(architecture, tmp_path / "large", seed=1)

    assert result.returncode == 0, result.stdout + result.stderr
    assert document["total_items"] == 95
    random_ids = {
        item["id"]
        for item in document["items"]
        if "random" in item["reasons"]
    }
    random_files_ids = [
        f"CMP-{n:02d}" for n in range(1, 31)
    ] + [f"EP-{n:02d}" for n in range(1, 21)] + [
        f"DF-{n:02d}" for n in range(1, 21)
    ] + [f"SC-{n:02d}" for n in range(1, 16)]
    sink_ids = {f"SNK-{n:02d}" for n in range(1, 6)}
    remaining_count = len(random_files_ids)
    assert len(random_ids) == math.ceil(0.15 * remaining_count)
    assert random_ids < set(random_files_ids)
    assert sink_ids <= set(document["sampled_ids"])


def test_absence_claim_items_are_always_sampled(tmp_path):
    architecture = _synthetic_architecture(
        tmp_path,
        {
            "components.yaml": 30,
            "trust_boundaries.yaml": 5,
            "entry_points.yaml": 20,
            "data_flows.yaml": 20,
            "security_controls.yaml": 15,
            "sinks.yaml": 5,
        },
    )
    boundaries = yaml.safe_load(
        (architecture / "trust_boundaries.yaml").read_text(encoding="utf-8")
    )
    boundaries[0]["description"] = (
        "No authentication control was found (searched: app.py)."
    )
    (architecture / "trust_boundaries.yaml").write_text(
        yaml.safe_dump(boundaries, sort_keys=False), encoding="utf-8"
    )

    result, document = run_sample_for(
        architecture, tmp_path / "absence", seed=2
    )

    assert result.returncode == 0, result.stdout + result.stderr
    by_id = {item["id"]: item for item in document["items"]}
    assert "TB-01" in by_id
    assert "absence_claim" in by_id["TB-01"]["reasons"]


def test_sample_is_deterministic_for_the_same_seed(tmp_path):
    first_result, _ = run_sample(tmp_path / "first", seed=4)
    second_result, _ = run_sample(tmp_path / "second", seed=4)

    first = (tmp_path / "first" / "review" / "sample.json").read_text(
        encoding="utf-8"
    )
    second = (tmp_path / "second" / "review" / "sample.json").read_text(
        encoding="utf-8"
    )

    assert first_result.returncode == 0, first_result.stdout + first_result.stderr
    assert second_result.returncode == 0, second_result.stdout + second_result.stderr
    assert first == second
    assert '"seed": 4' in first


def test_sample_ids_are_unique_and_match_items(tmp_path):
    result, document = run_sample(tmp_path, seed=9)

    assert result.returncode == 0, result.stdout + result.stderr
    ids = [item["id"] for item in document["items"]]
    assert len(ids) == len(set(ids))
    assert document["sampled_ids"] == ids
    assert document["sampled_count"] == len(ids)
    assert document["seed"] == 9


def test_workspace_mode_writes_default_sample(tmp_path):
    workspace = tmp_path / "runs" / "target"
    shutil.copytree(VALID, workspace / "architecture")

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--workspace",
            str(workspace),
            "--seed",
            "3",
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    out = workspace / "review" / "sample.json"
    assert out.is_file()
    assert json.loads(out.read_text(encoding="utf-8"))["seed"] == 3


def test_workspace_mode_accepts_target_as_positional(tmp_path):
    workspace = tmp_path / "runs" / TARGET.name
    shutil.copytree(VALID, workspace / "architecture")

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(TARGET),
            "--workspace",
            str(workspace),
            "--seed",
            "2",
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    out = workspace / "review" / "sample.json"
    assert out.is_file()
    assert json.loads(out.read_text(encoding="utf-8"))["seed"] == 2
