import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_check.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
VALID = FIXTURES / "valid"
TARGET = FIXTURES / "target"
ITEM_FILES = (
    "components.yaml",
    "entry_points.yaml",
    "data_flows.yaml",
    "security_controls.yaml",
    "sinks.yaml",
)
HEADER = re.compile(r"^\[(\d+)/(\d+)\] (\S+) \((\S+\.yaml)\)$")


def run_spot_check(*arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(VALID), str(TARGET), *arguments],
        capture_output=True,
        text=True,
    )


def headers(output: str) -> list[tuple[int, int, str, str]]:
    found = []
    for line in output.splitlines():
        match = HEADER.match(line)
        if match is not None:
            found.append(
                (
                    int(match.group(1)),
                    int(match.group(2)),
                    match.group(3),
                    match.group(4),
                )
            )
    return found


def fixture_ids() -> dict[str, set[str]]:
    ids: dict[str, set[str]] = {}
    for filename in ITEM_FILES:
        document = yaml.safe_load((VALID / filename).read_text(encoding="utf-8")) or []
        ids[filename] = {item["id"] for item in document}
    return ids


def test_spot_check_prints_seeded_sample(tmp_path):
    result = run_spot_check("--n", "3", "--seed", "1")

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.count("VERDICT:") == 3
    found = headers(result.stdout)
    assert [entry[0] for entry in found] == [1, 2, 3]
    assert all(entry[1] == 3 for entry in found)
    assert all(entry[3] in ITEM_FILES for entry in found)

    known = fixture_ids()
    for _, _, item_id, filename in found:
        assert item_id in known[filename]

    assert "Name:" in result.stdout
    assert "Description:" in result.stdout
    assert "Code:" in result.stdout


def test_spot_check_is_deterministic_for_a_seed():
    first = run_spot_check("--n", "4", "--seed", "7")
    second = run_spot_check("--n", "4", "--seed", "7")

    assert first.returncode == 0, first.stdout + first.stderr
    assert second.returncode == 0, second.stdout + second.stderr
    assert first.stdout == second.stdout


def test_spot_check_samples_all_sources_when_requested():
    total = sum(len(ids) for ids in fixture_ids().values())
    result = run_spot_check("--n", "999", "--seed", "1")

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.count("VERDICT:") == total

    found = headers(result.stdout)
    assert len(found) == total
    assert {entry[3] for entry in found} == set(ITEM_FILES)
    assert [entry[0] for entry in found] == list(range(1, total + 1))


def test_spot_check_prints_code_with_three_lines_of_context():
    result = run_spot_check("--n", "999", "--seed", "1")

    assert result.returncode == 0, result.stdout + result.stderr
    # DF-01 cites app.py:8-9, so line 5 is three lines of leading context
    # and line 12 is three lines of trailing context.
    assert '   5 |     return f"Hello, {name}!"' in result.stdout
    assert '  12 | if __name__ == "__main__":' in result.stdout
    assert ">  8 | def main() -> None:" in result.stdout
    assert ">  9 |     print(hello(\"world\"))" in result.stdout


def test_spot_check_handles_items_without_cited_lines():
    result = run_spot_check("--n", "999", "--seed", "1")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "[3/8] CMP-03 (components.yaml)" in result.stdout
    assert "Code: (no file and lines cited)" in result.stdout


def test_spot_check_rejects_non_positive_n():
    result = run_spot_check("--n", "0", "--seed", "1")

    assert result.returncode == 2
    assert "--n must be at least 1" in result.stderr


def test_workspace_mode_reads_workspace_architecture(tmp_path):
    workspace = tmp_path / "runs" / "target"
    shutil.copytree(VALID, workspace / "architecture")

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--target",
            str(TARGET),
            "--workspace",
            str(workspace),
            "--n",
            "2",
            "--seed",
            "1",
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.count("VERDICT:") == 2
