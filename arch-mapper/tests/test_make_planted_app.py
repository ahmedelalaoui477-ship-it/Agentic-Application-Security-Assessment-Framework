import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MAKE_SCRIPT = ROOT / "scripts" / "make_planted_app.py"
FIXTURE_SOURCE = ROOT / "tests" / "fixtures" / "planted" / "source"

PLANTED_FILES = (
    "api.py",
    "dispatch.py",
    "plugin_loader.py",
    "query_builder.py",
    "query_executor.py",
    "http_client.py",
)


def baseline_files() -> dict[str, str]:
    return {
        path.name: path.read_text(encoding="utf-8")
        for path in sorted(FIXTURE_SOURCE.iterdir())
        if path.is_file()
    }


def make_source(base: Path) -> Path:
    source = base / "source-target"
    shutil.copytree(FIXTURE_SOURCE, source, dirs_exist_ok=True)
    return source


def run_make(tmp_path: Path, *extra: str):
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
            *extra,
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    return result, dest, out_dir / "planted.yaml", source


def load_planted(path: Path) -> list[dict]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_make_planted_app_creates_planted_yaml(tmp_path):
    result, _dest, planted_yaml, _source = run_make(tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr
    assert planted_yaml.is_file()
    items = load_planted(planted_yaml)
    assert len(items) == 6
    assert [item["id"] for item in items] == [f"P-{n:02d}" for n in range(1, 7)]
    for item in items:
        assert set(item) == {"id", "file", "lines", "kind", "scanner_visible"}
        assert isinstance(item["scanner_visible"], bool)
        assert len(item["lines"]) == 2
        assert 1 <= item["lines"][0] <= item["lines"][1]

    visible = [item for item in items if item["scanner_visible"]]
    hidden = [item for item in items if not item["scanner_visible"]]
    assert len(visible) == 2
    assert len(hidden) == 4
    assert {"http_route", "subprocess_exec"} <= {item["kind"] for item in visible}
    assert {
        "tool_invocation",
        "plugin_or_dynamic_import",
        "sql_query",
        "outbound_http",
    } <= {item["kind"] for item in hidden}


def test_make_planted_app_writes_planted_files(tmp_path):
    result, dest, _planted_yaml, _source = run_make(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr

    for name in PLANTED_FILES:
        assert (dest / name).is_file(), f"missing {name}"
    assert (dest / "tools.py").is_file()
    tools = (dest / "tools.py").read_text(encoding="utf-8")
    assert "def shell_report(user_input):" in tools
    assert "subprocess.check_output" in tools


def test_make_planted_app_leaves_source_untouched(tmp_path):
    result, dest, _planted_yaml, source = run_make(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr

    for name, content in baseline_files().items():
        if name == "tools.py":
            # tools.py is intentionally appended to; its original prefix stays.
            assert (dest / name).read_text(encoding="utf-8").startswith(content)
        else:
            assert (dest / name).read_text(encoding="utf-8") == (
                source / name
            ).read_text(encoding="utf-8"), f"{name} was modified"
            assert (source / name).read_text(encoding="utf-8") == content


def test_planted_code_has_no_planted_markers(tmp_path):
    result, dest, _planted_yaml, _source = run_make(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr

    for name in PLANTED_FILES + ("tools.py",):
        text = (dest / name).read_text(encoding="utf-8")
        assert "planted" not in text.lower(), f"{name} contains a planted marker"


def test_make_planted_app_is_idempotent(tmp_path):
    first, _dest, first_yaml, _source = run_make(tmp_path)
    assert first.returncode == 0, first.stdout + first.stderr
    first_items = load_planted(first_yaml)
    second, _dest, second_yaml, _source = run_make(tmp_path)
    assert second.returncode == 0, second.stdout + second.stderr
    assert load_planted(second_yaml) == first_items
