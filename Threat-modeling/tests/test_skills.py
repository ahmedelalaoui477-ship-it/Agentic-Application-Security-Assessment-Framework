from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
ANALYST = ROOT / "agents" / "analyst.md"
RUN_PHASE2 = ROOT / "scripts" / "run_phase2.py"

NEW_SKILLS = ["ai-threats", "attack-chains", "rating", "scenarios"]


def skill_text(name: str) -> str:
    path = SKILLS / name / "SKILL.md"
    assert path.is_file(), f"missing skill file: {path}"
    return path.read_text(encoding="utf-8")


def frontmatter(text: str) -> dict:
    assert text.startswith("---\n"), "skill must start with YAML frontmatter"
    _, _, rest = text.partition("---\n")
    _, _, body = rest.partition("---\n")
    data = yaml.safe_load(data_part := rest.split("---\n", 1)[0])
    assert isinstance(data, dict)
    assert "name" in data and "description" in data
    return data


@pytest.mark.parametrize("name", NEW_SKILLS)
def test_skill_exists_with_frontmatter(name: str) -> None:
    data = frontmatter(skill_text(name))
    assert data["name"] == name


@pytest.mark.parametrize("name", NEW_SKILLS)
def test_skill_has_steps_and_checks(name: str) -> None:
    text = skill_text(name)
    assert re.search(r"## Step \d+", text), f"{name} has no numbered steps"
    assert "## Checks" in text or re.search(r"- \[ \]", text), (
        f"{name} has no checks"
    )


def test_ai_threats_opens_full_entry() -> None:
    text = skill_text("ai-threats")
    assert "full entry" in text.lower() or "open" in text.lower()
    assert "resources/owasp-llm/full/" in text
    assert "resources/owasp-agentic/full/" in text
    assert "direct" in text.lower()
    assert "planted" in text.lower()


def test_attack_chains_shows_both_legs() -> None:
    text = skill_text("attack-chains")
    assert "planted" in text.lower()
    assert "how it gets in" in text.lower() or "gets in" in text
    assert "reaches the model" in text.lower() or "reach" in text.lower()
    assert "map_path" in text


def test_rating_defines_levels() -> None:
    text = skill_text("rating")
    for level in ("High", "Medium", "Low"):
        assert level in text
    assert "normal access" in text
    assert "special conditions" in text
    assert "other users' data" in text or "other users data" in text
    assert "code execution" in text
    assert "controls" in text.lower()
    assert "unknown" in text.lower()
    assert "merge" in text.lower()
    assert "normal design behaviour" in text or "normal design behavior" in text


def test_scenarios_for_high_threats() -> None:
    text = skill_text("scenarios")
    assert "High" in text
    assert "preconditions" in text.lower()
    assert "steps" in text.lower()
    assert "success proof" in text.lower()
    assert "failure signs" in text.lower()
    assert "tries" in text.lower()
    assert "safety" in text.lower()


def test_analyst_allows_new_skills() -> None:
    text = ANALYST.read_text(encoding="utf-8")
    for name in NEW_SKILLS:
        assert f'"{name}": allow' in text, f"analyst.md does not allow {name}"


def test_run_phase2_copies_new_skills() -> None:
    text = RUN_PHASE2.read_text(encoding="utf-8")
    for name in NEW_SKILLS:
        src = f"skills/{name}/SKILL.md"
        assert src in text, f"run_phase2.py does not copy {src}"
        assert f".opencode/skills/{name}/SKILL.md" in text
        assert f".dsh/skills/{name}/SKILL.md" in text


def test_no_dvla_examples() -> None:
    for name in NEW_SKILLS:
        text = skill_text(name).lower()
        assert "dvla" not in text, f"{name} references dvla"
