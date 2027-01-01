from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "schemas" / "threat.schema.yaml"
ATLAS_IDS_PATH = ROOT / "resources" / "atlas" / "ids.yaml"


def valid_threat() -> dict:
    return {
        "id": "THR-01",
        "title": "Test threat",
        "attacker": "outsider",
        "asset": "Test asset (CMP-01)",
        "map_path": ["CMP-01"],
        "code_evidence": [{"file": "app.py", "lines": [1, 1]}],
        "controls": [],
        "labels": {"stride": ["spoofing"]},
        "likelihood": {"level": "Low", "reason": "Test reason."},
        "impact": {"level": "High", "reason": "Test reason."},
        "overall": "Low",
        "confidence": {"level": "Low", "unknown": "Test unknown."},
        "status": "listed_only",
    }


def test_overall_is_optional_and_not_required() -> None:
    schema = yaml.safe_load(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    threat = valid_threat()
    threat.pop("overall")
    assert list(validator.iter_errors(threat)) == []


def test_overall_must_be_a_valid_level_when_present() -> None:
    schema = yaml.safe_load(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    threat = valid_threat()
    threat["overall"] = "Critical"
    errors = list(validator.iter_errors(threat))
    assert errors
    assert any("overall" in error.path for error in errors)


def test_also_involves_accepts_valid_eps_and_snks() -> None:
    schema = yaml.safe_load(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    threat = valid_threat()
    threat["also_involves"] = [
        {
            "id": "EP-01",
            "reason": "Entry point also reaches the asset.",
            "code_evidence": [{"file": "app.py", "lines": [1, 1]}],
        },
        {
            "id": "SNK-01",
            "reason": "Sink returns the asset.",
            "code_evidence": [{"file": "app.py", "lines": [2, 2]}],
        },
    ]
    assert list(validator.iter_errors(threat)) == []


def test_also_involves_rejects_non_epsnk_ids() -> None:
    schema = yaml.safe_load(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    threat = valid_threat()
    threat["also_involves"] = [
        {
            "id": "CMP-01",
            "reason": "A component is not an EP or SNK.",
            "code_evidence": [{"file": "app.py", "lines": [1, 1]}],
        }
    ]
    errors = list(validator.iter_errors(threat))
    assert errors
    assert any("also_involves" in str(error.path) for error in errors)




def test_maestro_label_is_disabled_with_documented_comment() -> None:
    raw = SCHEMA_PATH.read_text(encoding="utf-8")
    assert "Disabled in v1. Remove 'not' when a MAESTRO resource exists." in raw
    schema = yaml.safe_load(raw)
    assert schema["properties"]["labels"]["properties"]["maestro"]["not"] == {}
    Draft202012Validator.check_schema(schema)


@pytest.mark.parametrize("value", [["L2"], [], "L2", 1, None])
def test_any_maestro_label_value_is_rejected(value) -> None:
    schema = yaml.safe_load(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    threat = valid_threat()
    threat["labels"]["maestro"] = value
    errors = list(validator.iter_errors(threat))
    assert errors
    assert any("maestro" in error.path for error in errors)


def test_valid_threat_without_maestro_still_passes() -> None:
    schema = yaml.safe_load(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    assert list(validator.iter_errors(valid_threat())) == []


def test_atlas_labels_accept_only_technique_ids() -> None:
    schema = yaml.safe_load(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    entries = yaml.safe_load(ATLAS_IDS_PATH.read_text(encoding="utf-8"))["ids"]
    techniques = [entry["id"] for entry in entries if entry["kind"] == "technique"]
    tactics = [entry["id"] for entry in entries if entry["kind"] == "tactic"]
    assert len(techniques) == 240
    assert len(tactics) == 17

    threat = valid_threat()
    threat["labels"]["atlas"] = techniques
    assert list(validator.iter_errors(threat)) == []

    for tactic in tactics:
        threat = valid_threat()
        threat["labels"]["atlas"] = [tactic]
        errors = list(validator.iter_errors(threat))
        assert errors
        assert any("atlas" in error.path for error in errors)
