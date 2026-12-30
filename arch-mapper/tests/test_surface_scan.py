import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "surface_scan.py"
TARGET = Path(__file__).resolve().parent / "fixtures" / "target_ai"


def run_scan(out: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(TARGET), "--out", str(out), *extra],
        capture_output=True,
        text=True,
    )


def load_scan(out: Path, *extra: str) -> dict:
    result = run_scan(out, *extra)
    assert result.returncode == 0, result.stdout + result.stderr
    return json.loads(out.read_text(encoding="utf-8"))


def matching(items, needle):
    return [item for item in items if needle in item["snippet"]]


def load_scanner_module():
    spec = importlib.util.spec_from_file_location("surface_scan_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    "needle, category, file_name",
    [
        ('@app.route("/users/<int:user_id>")', "http_route", "app.py"),
        ("subprocess.check_output(command, shell=True)", "subprocess_exec", "app.py"),
        ("str(eval(expression))", "code_eval", "app.py"),
        ('os.getenv("APP_MODE", "dev")', "env_var_read", "app.py"),
        ("fetch_user_tool = Tool(", "tool_registration", "tools.py"),
        (
            'cursor.execute(f"SELECT * FROM users WHERE id = {user_id}")',
            "sql_query",
            "tools.py",
        ),
    ],
)
def test_expected_surface_is_found_with_right_category(tmp_path, needle, category, file_name):
    document = load_scan(tmp_path / "surface.json")
    matches = matching(document["items"], needle)

    assert matches, f"no item contained {needle!r}"
    assert any(item["category"] == category for item in matches)
    assert any(item["file"] == file_name for item in matches)


def test_scan_is_deterministic(tmp_path):
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"

    assert run_scan(first).returncode == 0
    assert run_scan(second).returncode == 0
    assert first.read_bytes() == second.read_bytes()


def test_overlapping_findings_from_different_tools_are_merged(tmp_path):
    document = load_scan(tmp_path / "surface.json")
    items = document["items"]

    sql = matching(items, 'cursor.execute(f"SELECT * FROM users')
    assert len(sql) == 1
    assert sql[0]["category"] == "sql_query"
    assert "python_ast" in sql[0]["tools"]
    assert len(sql[0]["tools"]) >= 2


def test_dedup_merges_overlap_and_keeps_specific_category():
    module = load_scanner_module()
    items = [
        module.Item("subprocess_exec", "app.py", 5, 5, "shell call", "regex"),
        module.Item("code_eval", "app.py", 4, 6, "eval call", "python_ast"),
    ]

    merged = module._deduplicate(items)

    assert len(merged) == 1
    assert merged[0].category == "code_eval"
    assert (merged[0].start, merged[0].end) == (4, 6)
    assert merged[0].tools == ("python_ast", "regex")
    assert merged[0].tool == "python_ast"


def test_ids_are_renumbered_after_dedup_in_file_line_order(tmp_path):
    document = load_scan(tmp_path / "surface.json")
    items = document["items"]

    expected_ids = [f"SRF-{number:03d}" for number in range(1, len(items) + 1)]
    assert [item["id"] for item in items] == expected_ids
    assert len({item["id"] for item in items}) == len(items)
    positions = [(item["file"], item["lines"][0], item["lines"][1]) for item in items]
    assert positions == sorted(positions)


def test_new_surface_categories_and_flags(tmp_path):
    document = load_scan(tmp_path / "surface.json")
    items = document["items"]
    by_category = {}
    for item in items:
        by_category.setdefault(item["category"], []).append(item)

    for category in (
        "build_dependency_install",
        "container_entrypoint",
        "container_healthcheck",
        "llm_client",
        "agent_executor",
        "memory_store",
        "ui_input",
        "tool_invocation",
        "http_route",
        "websocket",
    ):
        assert by_category.get(category), f"missing category {category}"

    builds = by_category["build_dependency_install"]
    assert any(item.get("pinned") is True for item in builds)
    assert any(item.get("pinned") is False for item in builds)

    deserialization = by_category.get("deserialization", [])
    assert any(item.get("safe_variant") is True for item in deserialization)
    assert any("yaml.safe_load" in item["snippet"] for item in deserialization)

    assert any("ChatOpenAI" in item["snippet"] for item in by_category["llm_client"])
    assert any(
        "create_react_agent" in item["snippet"] for item in by_category["agent_executor"]
    )
    assert any(
        "ConversationBufferMemory" in item["snippet"]
        for item in by_category["memory_store"]
    )
    assert any("st.text_input" in item["snippet"] for item in by_category["ui_input"])
    assert any(
        "fetch_user_tool.run" in item["snippet"]
        for item in by_category["tool_invocation"]
    )


def test_build_dependency_pinning_detects_version_pins():
    module = load_scanner_module()

    assert module._pinned_dependencies("RUN pip install flask==3.0.0") is True
    assert module._pinned_dependencies("RUN pip install -r requirements.txt") is False
    assert module._pinned_dependencies("RUN apt-get install -y curl") is False
    assert module._pinned_dependencies("RUN apt-get install -y curl=8.0.1") is True
    assert module._pinned_dependencies("npm install left-pad@1.3.0") is True


def test_metadata_and_item_shape(tmp_path):
    document = load_scan(tmp_path / "surface.json")
    items = document["items"]
    counts = document["meta"]["counts_by_category"]

    assert document["meta"]["target"] == str(TARGET.resolve())
    assert document["meta"]["commit_or_hash"]
    assert "python_ast" in document["meta"]["tools_run"]
    assert "regex" in document["meta"]["tools_run"]
    assert {"semgrep", "bandit", "gitleaks"} <= set(document["meta"]["tools_run"])
    assert document["meta"]["tools_skipped"] == []
    assert set(document["meta"]["tools"]) == {"semgrep", "bandit", "gitleaks"}
    assert all(document["meta"]["tools"].values())
    assert sum(counts.values()) == len(items)
    assert set(counts) >= {
        "http_route",
        "tool_registration",
        "subprocess_exec",
        "sql_query",
        "code_eval",
        "env_var_read",
    }
    required = {"id", "category", "file", "lines", "snippet", "tool", "tools"}
    optional = {"pinned", "safe_variant"}
    for item in items:
        assert required <= set(item) <= required | optional
        assert item["tool"] == item["tools"][0]
        assert len(item["tools"]) == len(set(item["tools"]))
        assert len(item["snippet"]) <= 200
        assert 1 <= item["lines"][0] <= item["lines"][1]
        assert not Path(item["file"]).is_absolute()


def test_metadata_counts_source_files_by_language(tmp_path):
    document = load_scan(tmp_path / "surface.json")

    counts = document["meta"]["source_files_by_language"]
    assert counts == {"python": 4}
    assert document["meta"]["counts_by_language"] == counts


def test_exclude_globs_remove_files(tmp_path):
    document = load_scan(
        tmp_path / "surface.json",
        "--exclude",
        "*.py",
        "--exclude",
        "Dockerfile",
        "--exclude",
        "*.sh",
    )

    assert document["items"] == []
    assert sum(document["meta"]["counts_by_category"].values()) == 0


def test_missing_required_tool_is_fatal(monkeypatch):
    module = load_scanner_module()

    monkeypatch.setattr(module, "_tool_path", lambda name: None)

    with pytest.raises(module.MissingToolsError) as error:
        module._required_tools()

    assert error.value.missing == ["bandit", "gitleaks", "semgrep"]


def test_workspace_writes_facts_surface_json(tmp_path):
    workspace = tmp_path / "runs" / "ai"
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--target",
            str(TARGET),
            "--workspace",
            str(workspace),
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert (workspace / "facts" / "surface.json").is_file()


def test_default_workspace_is_derived_from_target_name(tmp_path):
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(TARGET)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert (
        tmp_path / "runs" / TARGET.name / "facts" / "surface.json"
    ).is_file()
