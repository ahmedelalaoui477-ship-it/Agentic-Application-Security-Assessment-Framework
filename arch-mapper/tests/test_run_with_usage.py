import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WRAPPER = ROOT / "scripts" / "run_with_usage.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "token_usage"
STUB = FIXTURES / "opencode_stub.py"
BEFORE = FIXTURES / "session_before.json"
AFTER = FIXTURES / "session_after.json"
MISSING = FIXTURES / "session_missing_usage.json"


def make_env(tmp_path: Path, **overrides: str) -> dict[str, str]:
    environment = os.environ.copy()
    environment.update(
        {
            "OPENCODE_BIN": f"{sys.executable} {STUB}",
            "OPENCODE_USAGE_SUMMARY_STATE_DIR": str(tmp_path / "plugin-state"),
            "STUB_STATE": str(tmp_path / "stub-state.json"),
            "STUB_BEFORE_FIXTURE": str(BEFORE),
            "STUB_AFTER_FIXTURE": str(AFTER),
            "STUB_STDOUT": "agent final response\n",
            "STUB_STDERR": "agent diagnostic\n",
        }
    )
    environment.update(overrides)
    return environment


def run_wrapper(
    tmp_path: Path, *args: str, **env_overrides: str
) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(WRAPPER), *args],
        cwd=tmp_path,
        env=make_env(tmp_path, **env_overrides),
        capture_output=True,
        text=True,
    )


def summary_lines(output: str) -> list[str]:
    lines = output.splitlines()
    start = lines.index("Token usage & cost")
    return lines[start:]


def test_existing_session_appends_delta_summary_once(tmp_path):
    result = run_wrapper(
        tmp_path,
        "--session",
        "ses_fixture",
        "--model",
        "provider/model",
        "hello",
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.startswith("agent final response\n")
    assert result.stderr == "agent diagnostic\n"
    assert result.stdout.count("Token usage & cost") == 1
    assert summary_lines(result.stdout) == [
        "Token usage & cost",
        "Total tokens: 900",
        "Input tokens: 500",
        "Output tokens: 150",
        "Reasoning tokens: 30",
        "Cache read tokens: 200",
        "Cache write tokens: 20",
        "Cost (USD): $0.062345",
    ]

    state = json.loads((tmp_path / "stub-state.json").read_text(encoding="utf-8"))
    assert state["phase"] == "after"
    assert state["run_args"] == [
        "--session",
        "ses_fixture",
        "--model",
        "provider/model",
        "hello",
    ]


def test_new_session_reports_only_available_fields(tmp_path):
    result = run_wrapper(
        tmp_path,
        "hello",
        STUB_AFTER_FIXTURE=str(MISSING),
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.count("Token usage & cost") == 1
    assert summary_lines(result.stdout) == [
        "Token usage & cost",
        "Total tokens: Unavailable",
        "Input tokens: 500",
        "Output tokens: 150",
        "Reasoning tokens: Unavailable",
        "Cache read tokens: Unavailable",
        "Cache write tokens: Unavailable",
        "Cost (USD): Unavailable",
    ]

    state = json.loads((tmp_path / "stub-state.json").read_text(encoding="utf-8"))
    session_index = state["run_args"].index("--session")
    assert state["run_args"][session_index + 1].startswith("ses_usage_")


def test_wrapper_preserves_nonzero_exit_and_still_summarizes(tmp_path):
    result = run_wrapper(
        tmp_path,
        "--session",
        "ses_fixture",
        "hello",
        STUB_RUN_EXIT="7",
    )

    assert result.returncode == 7
    assert result.stdout.startswith("agent final response\n")
    assert summary_lines(result.stdout)[0] == "Token usage & cost"
    assert summary_lines(result.stdout)[1] == "Total tokens: 900"


def test_wrapper_reports_unavailable_when_api_fails(tmp_path):
    result = run_wrapper(
        tmp_path,
        "hello",
        STUB_API_FAIL="1",
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.startswith("agent final response\n")
    assert summary_lines(result.stdout) == [
        "Token usage & cost",
        "Total tokens: Unavailable",
        "Input tokens: Unavailable",
        "Output tokens: Unavailable",
        "Reasoning tokens: Unavailable",
        "Cache read tokens: Unavailable",
        "Cache write tokens: Unavailable",
        "Cost (USD): Unavailable",
    ]


def test_wrapper_uses_plugin_state_when_session_api_fails_after_run(tmp_path):
    state_dir = tmp_path / "plugin-state"
    sessions = state_dir / "sessions"
    sessions.mkdir(parents=True)
    (sessions / "ses_plugin_fixture.json").write_text(
        json.dumps(
            {
                "sessionID": "ses_plugin_fixture",
                "usage": {
                    "cost": 0.312345,
                    "tokens": {
                        "input": 1500,
                        "output": 350,
                        "reasoning": 80,
                        "cache": {"read": 500, "write": 40},
                    },
                },
                "completion": {"status": "succeeded"},
            }
        ),
        encoding="utf-8",
    )

    result = run_wrapper(
        tmp_path,
        "--session",
        "ses_plugin_fixture",
        "hello",
        STUB_API_FAIL_AFTER_RUN="1",
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert summary_lines(result.stdout) == [
        "Token usage & cost",
        "Total tokens: 900",
        "Input tokens: 500",
        "Output tokens: 150",
        "Reasoning tokens: 30",
        "Cache read tokens: 200",
        "Cache write tokens: 20",
        "Cost (USD): $0.062345",
    ]


def test_wrapper_rejects_standalone_before_running(tmp_path):
    result = run_wrapper(tmp_path, "--standalone", "hello")

    assert result.returncode == 2
    assert "--standalone is not supported" in result.stderr
    assert not (tmp_path / "stub-state.json").exists()
