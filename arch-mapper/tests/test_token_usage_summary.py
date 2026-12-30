import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / ".opencode" / "plugins" / "token-usage-summary.js"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "token_usage"
HARNESS = FIXTURES / "plugin_harness.mjs"
EVENTS = FIXTURES / "events.json"


def test_server_plugin_records_latest_usage_and_completion(tmp_path):
    plugin_copy = tmp_path / "token-usage-summary.mjs"
    plugin_copy.write_text(PLUGIN.read_text(encoding="utf-8"), encoding="utf-8")
    state_dir = tmp_path / "state"

    result = subprocess.run(
        ["node", str(HARNESS), str(plugin_copy), str(EVENTS), str(state_dir)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    marker = json.loads(result.stdout)
    assert marker == {"id": "token-usage-summary", "aborted": True}

    state = json.loads(
        (state_dir / "sessions" / "ses_plugin_fixture.json").read_text(
            encoding="utf-8"
        )
    )
    # usage.updated is cumulative: the second event replaces the first, not adds.
    assert state["usage"]["cost"] == 0.2
    assert state["usage"]["tokens"] == {
        "input": 200,
        "output": 40,
        "reasoning": 10,
        "cache": {"read": 60, "write": 4},
    }
    assert state["completion"]["status"] == "succeeded"
    assert "idle" in state
