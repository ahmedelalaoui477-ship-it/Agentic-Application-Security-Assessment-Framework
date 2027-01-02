from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
PROJECT_PATH = str(ROOT)
AGENTS = ROOT / "agents"


def _parse_agent_frontmatter(agent_file: Path) -> dict:
    """Parse the YAML frontmatter block from an agent .md file."""
    text = agent_file.read_text(encoding="utf-8")
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    assert match is not None, f"{agent_file.name} has no YAML frontmatter"
    return yaml.safe_load(match.group(1))


def _allowed_paths(permission: dict, category: str) -> list[str]:
    """Return the allow-listed path patterns for a permission category."""
    rules = permission.get(category, {})
    return [pat for pat, action in rules.items() if action == "allow"]


@pytest.mark.parametrize("agent_name", ["analyst.md", "reviewer.md"])
def test_agent_allowed_paths_match_project_folder(agent_name: str) -> None:
    """Each agent's allowed read/glob/grep/list paths must include the project folder
    and must not reference any other absolute project path."""
    agent_file = AGENTS / agent_name
    frontmatter = _parse_agent_frontmatter(agent_file)
    permission = frontmatter["permission"]

    expected_prefix = PROJECT_PATH + "/**"

    for category in ("read", "glob", "grep", "list"):
        allowed = _allowed_paths(permission, category)

        # The project folder itself must be allow-listed.
        assert expected_prefix in allowed, (
            f"{agent_name} {category} permission does not allow the project folder "
            f"'{expected_prefix}'; got {allowed}"
        )

        # No other absolute path (besides the catch-all '**') may be allow-listed.
        for pattern in allowed:
            if pattern == "**":
                continue
            assert pattern.startswith(expected_prefix.rstrip("/**")), (
                f"{agent_name} {category} permission allows '{pattern}' "
                f"which is outside the project folder '{PROJECT_PATH}'"
            )


def test_analyst_has_no_write_allow() -> None:
    """The analyst must not have any write/edit allow rules."""
    frontmatter = _parse_agent_frontmatter(AGENTS / "analyst.md")
    permission = frontmatter["permission"]

    for category in ("edit",):
        allowed = _allowed_paths(permission, category)
        assert allowed == [], (
            f"analyst edit permission should have no allow rules; got {allowed}"
        )

