import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAKE_SCRIPT = ROOT / "scripts" / "make_planted_app.py"
SCORE_SCRIPT = ROOT / "scripts" / "score_mapper.py"
FIXTURES = ROOT / "tests" / "fixtures" / "planted"
FIXTURE_SOURCE = FIXTURES / "source"
FIXTURE_ARCHITECTURE = FIXTURES / "architecture"
OVERLAP_SINK = FIXTURES / "overlap_sink.yaml"


def make_source(base: Path) -> Path:
    source = base / "source-target"
    shutil.copytree(FIXTURE_SOURCE, source, dirs_exist_ok=True)
    return source


def run_make(tmp_path: Path) -> Path:
    source = make_source(tmp_path)
    dest = tmp_path / "planted-app"
    out_dir = tmp_path / "planted"
    result = subprocess.run(
        [
            sys.executable,
            str(MAKE_SCRIPT),
            str(dest),
            "--source",
            str(source),
            "--planted-out",
            str(out_dir),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return out_dir / "planted.yaml"


def make_workspace(tmp_path: Path, overlap: bool = False) -> Path:
    workspace = tmp_path / "workspace"
    architecture = workspace / "architecture"
    architecture.mkdir(parents=True, exist_ok=True)
    sinks = (FIXTURE_ARCHITECTURE / "sinks.yaml").read_text(encoding="utf-8")
    if overlap:
        sinks += OVERLAP_SINK.read_text(encoding="utf-8")
    (architecture / "sinks.yaml").write_text(sinks, encoding="utf-8")
    return workspace


def run_score(workspace: Path, planted_yaml: Path, *extra: str):
    return subprocess.run(
        [
            sys.executable,
            str(SCORE_SCRIPT),
            str(workspace),
            "--planted",
            str(planted_yaml),
            *extra,
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


def test_score_mapper_reports_split_and_total(tmp_path):
    planted_yaml = run_make(tmp_path)
    workspace = make_workspace(tmp_path)
    result = run_score(workspace, planted_yaml)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "Split by scanner_visible:" in result.stdout
    assert "visible: found=0 missed=2 total=2" in result.stdout
    assert "hidden:  found=0 missed=4 total=4" in result.stdout
    assert "Total:   found=0 missed=6 total=6" in result.stdout
    for planted_id in (f"P-{n:02d}" for n in range(1, 7)):
        assert planted_id in result.stdout


def test_score_mapper_found_when_architecture_overlaps(tmp_path):
    planted_yaml = run_make(tmp_path)
    workspace = make_workspace(tmp_path, overlap=True)
    result = run_score(workspace, planted_yaml)

    assert result.returncode == 0, result.stdout + result.stderr
    rows = {
        line.split()[0]: line
        for line in result.stdout.splitlines()
        if line.startswith("P-")
    }
    # P-01 (api.py [6,9], visible) overlaps the added sink -> found.
    assert rows["P-01"].endswith(" found")
    # P-06 (http_client.py [4,6], hidden) has no architecture coverage -> missed.
    assert rows["P-06"].endswith(" missed")
    assert "visible: found=1 missed=1 total=2" in result.stdout
    assert "hidden:  found=0 missed=4 total=4" in result.stdout
    assert "Total:   found=1 missed=5 total=6" in result.stdout


def test_score_mapper_errors_on_missing_workspace(tmp_path):
    planted_yaml = run_make(tmp_path)
    result = run_score(tmp_path / "does-not-exist", planted_yaml)
    assert result.returncode == 2
    assert "workspace not found" in result.stderr


def test_score_mapper_errors_on_missing_planted(tmp_path):
    workspace = make_workspace(tmp_path)
    result = run_score(workspace, tmp_path / "missing.yaml")
    assert result.returncode == 2
    assert "planted file not found" in result.stderr
