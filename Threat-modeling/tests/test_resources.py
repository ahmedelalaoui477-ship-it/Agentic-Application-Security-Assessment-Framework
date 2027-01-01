from __future__ import annotations

import hashlib
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import pytest
import yaml
from bs4 import BeautifulSoup
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
RESOURCES = ROOT / "resources"
BUILDER = ROOT / "scripts" / "build_resources.py"

EXPECTED_COUNTS = {
    "stride": 6,
    "cwe": 985,
    "owasp-llm": 10,
    "owasp-agentic": 10,
    "atlas": 257,
}
CARD_FRAMEWORKS = ["stride", "owasp-llm", "owasp-agentic", "atlas"]
CARD_HEADING_RE = re.compile(r"^##\s+(\S+)\s+—\s+.+$", re.MULTILINE)


def normalize_space(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def load_ids(framework: str) -> list[dict]:
    data = yaml.safe_load((RESOURCES / framework / "ids.yaml").read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    assert isinstance(data.get("framework"), str) and data["framework"]
    entries = data.get("ids")
    assert isinstance(entries, list)
    return entries


@pytest.fixture(scope="session")
def ids_by_framework() -> dict[str, list[dict]]:
    return {framework: load_ids(framework) for framework in EXPECTED_COUNTS}


def split_full_file(path: Path) -> tuple[str, str]:
    text = path.read_text(encoding="utf-8")
    header, separator, body = text.partition("\n\n")
    assert separator, f"full file has no source header separator: {path}"
    assert header.startswith("Source: "), f"full file has no source header: {path}"
    return header, body


def card_ids(framework: str) -> list[str]:
    text = (RESOURCES / framework / "cards.md").read_text(encoding="utf-8")
    return CARD_HEADING_RE.findall(text)


@pytest.mark.parametrize("framework,expected", EXPECTED_COUNTS.items())
def test_expected_counts(framework: str, expected: int, ids_by_framework) -> None:
    assert len(ids_by_framework[framework]) == expected


def test_atlas_kind_counts(ids_by_framework) -> None:
    atlas = ids_by_framework["atlas"]
    assert sum(entry.get("kind") == "tactic" for entry in atlas) == 17
    assert sum(entry.get("kind") == "technique" for entry in atlas) == 240


@pytest.mark.parametrize("framework", list(EXPECTED_COUNTS))
def test_ids_are_unique_and_well_formed(framework: str, ids_by_framework) -> None:
    IDs = [entry["id"] for entry in ids_by_framework[framework]]
    assert len(IDs) == len(set(IDs))
    assert all(isinstance(entry.get("name"), str) and entry["name"].strip() for entry in ids_by_framework[framework])

    if framework == "stride":
        schema = yaml.safe_load((ROOT / "schemas" / "threat.schema.yaml").read_text(encoding="utf-8"))
        enum = schema["properties"]["labels"]["properties"]["stride"]["items"]["enum"]
        assert set(IDs) == set(enum)
    elif framework == "cwe":
        assert all(re.fullmatch(r"CWE-\d+", entry_id) for entry_id in IDs)
    elif framework == "owasp-llm":
        assert all(re.fullmatch(r"LLM\d{2}", entry_id) for entry_id in IDs)
    elif framework == "owasp-agentic":
        assert all(re.fullmatch(r"ASI\d{2}", entry_id) for entry_id in IDs)
    elif framework == "atlas":
        assert all(
            re.fullmatch(r"AML\.T(?:A\d{4}|\d{4}(?:\.\d{3})?)", entry_id)
            for entry_id in IDs
        )
        assert all(entry.get("kind") in {"tactic", "technique"} for entry in ids_by_framework[framework])


def test_cwe_ids_match_zip_contents(ids_by_framework) -> None:
    archive = RESOURCES / "cwe" / "original" / "cwec_latest.xml.zip"
    with zipfile.ZipFile(archive) as zipped:
        xml_name = [name for name in zipped.namelist() if name.endswith(".xml")][0]
        root = ElementTree.fromstring(zipped.read(xml_name))
    weaknesses = [
        node for node in root.iter() if node.tag.rsplit("}", 1)[-1] == "Weakness"
    ]
    expected = {
        f"CWE-{node.get('ID')}": normalize_space(node.get("Name", ""))
        for node in weaknesses
    }
    assert len(expected) == EXPECTED_COUNTS["cwe"]
    actual = {
        entry["id"]: entry["name"] for entry in ids_by_framework["cwe"]
    }
    assert actual == expected


def cwe_xml_root() -> ElementTree.Element:
    archive = RESOURCES / "cwe" / "original" / "cwec_latest.xml.zip"
    with zipfile.ZipFile(archive) as zipped:
        xml_name = [name for name in zipped.namelist() if name.endswith(".xml")][0]
        return ElementTree.fromstring(zipped.read(xml_name))


def cwe_xml_nodes() -> dict[str, ElementTree.Element]:
    local = lambda element: element.tag.rsplit("}", 1)[-1]
    return {
        f"CWE-{node.get('ID')}": node
        for node in cwe_xml_root().iter()
        if local(node) == "Weakness"
    }


def shortlist_ids() -> list[str]:
    data = yaml.safe_load((RESOURCES / "cwe" / "shortlist.yaml").read_text(encoding="utf-8"))
    return [
        item["id"]
        for group in data["groups"]
        for item in group["weaknesses"]
    ]


def test_cwe_shortlist_is_final_and_complete() -> None:
    assert not (RESOURCES / "cwe" / "shortlist_proposed.yaml").exists()
    data = yaml.safe_load((RESOURCES / "cwe" / "shortlist.yaml").read_text(encoding="utf-8"))
    assert data["status"] == "final"
    assert len(data["groups"]) == 5
    ids = shortlist_ids()
    assert len(ids) == 42
    assert len(set(ids)) == 42
    assert {"CWE-287", "CWE-400", "CWE-113", "CWE-384"}.isdisjoint(ids)
    assert {"CWE-250", "CWE-441", "CWE-256", "CWE-307"} <= set(ids)
    assert "CWE-338" in ids
    assert "CWE-330" not in ids
    nodes = cwe_xml_nodes()
    for group in data["groups"]:
        for item in group["weaknesses"]:
            node = nodes[item["id"]]
            assert item["name"] == normalize_space(node.get("Name", ""))
            assert node.get("Status") != "Deprecated"
            assert local_name(node) == "Weakness"
            assert isinstance(item["reason"], str) and item["reason"].strip()


def local_name(element: ElementTree.Element) -> str:
    return element.tag.rsplit("}", 1)[-1]


def mapping_usage(node: ElementTree.Element) -> str:
    notes = [item for item in node.iter() if local_name(item) == "Mapping_Notes"]
    assert len(notes) == 1
    usages = [item for item in notes[0].iter() if local_name(item) == "Usage"]
    assert len(usages) == 1
    return normalize_space(usages[0].text or "")


def test_cwe_shortlist_mapping_usage_flags() -> None:
    nodes = cwe_xml_nodes()
    flagged = []
    for entry_id in shortlist_ids():
        usage = mapping_usage(nodes[entry_id])
        if usage in {"Discouraged", "Prohibited"}:
            flagged.append((entry_id, usage))
    assert flagged == [("CWE-1426", "Discouraged")]
    assert mapping_usage(nodes["CWE-338"]) == "Allowed"


def test_cwe_1426_card_has_required_note() -> None:
    text = (RESOURCES / "cwe" / "cards.md").read_text(encoding="utf-8")
    section = text.split("## CWE-1426 — ", 1)[1].split("\n## ", 1)[0]
    assert "use only if nothing more specific fits" in section
    assert "**Note:** use only if nothing more specific fits" in section


def test_cwe_cards_and_full_use_shortlist_only(ids_by_framework) -> None:
    shortlist = shortlist_ids()
    all_ids = {entry["id"] for entry in ids_by_framework["cwe"]}
    assert set(shortlist) <= all_ids
    assert len(all_ids) == EXPECTED_COUNTS["cwe"]
    assert card_ids("cwe") == shortlist
    full_dir = RESOURCES / "cwe" / "full"
    assert {path.stem for path in full_dir.glob("*.md")} == set(shortlist)
    assert len(list(full_dir.glob("*.md"))) == 42


def test_cwe_full_text_comes_from_xml() -> None:
    nodes = cwe_xml_nodes()
    for entry_id in shortlist_ids():
        header, body = split_full_file(
            RESOURCES / "cwe" / "full" / f"{entry_id}.md"
        )
        assert header.startswith("Source: resources/cwe/original/cwec_latest.xml.zip")
        match = re.search(r"```xml\n(.*)\n```", body, re.DOTALL)
        assert match, f"missing XML fragment in {entry_id}"
        fragment = ElementTree.fromstring(match.group(1))
        original = nodes[entry_id]
        assert local_name(fragment) == "Weakness"
        assert fragment.get("ID") == original.get("ID")
        assert fragment.get("Name") == original.get("Name")
        assert fragment.get("Status") == original.get("Status")
        original_description = normalize_space(
            " ".join(
                "".join(element.itertext())
                for element in original
                if local_name(element) == "Description"
            )
        )
        fragment_description = normalize_space(
            " ".join(
                "".join(element.itertext())
                for element in fragment
                if local_name(element) == "Description"
            )
        )
        assert fragment_description == original_description
        assert mapping_usage(fragment) == mapping_usage(original)


@pytest.mark.parametrize("framework", CARD_FRAMEWORKS)
def test_every_card_id_has_full_file(framework: str, ids_by_framework) -> None:
    ids = [entry["id"] for entry in ids_by_framework[framework]]
    cards = card_ids(framework)
    assert cards == ids
    full_dir = RESOURCES / framework / "full"
    full_files = {path.stem for path in full_dir.glob("*.md")}
    assert full_files == set(ids)
    for entry_id in cards:
        assert (full_dir / f"{entry_id}.md").is_file()


def test_stride_full_text_is_in_original(ids_by_framework) -> None:
    source = RESOURCES / "stride" / "original" / "threat-modeling-tool-threats.html"
    table = BeautifulSoup(source.read_text(encoding="utf-8"), "html.parser").find("table")
    name_to_id = {entry["name"]: entry["id"] for entry in ids_by_framework["stride"]}
    checked = 0
    for row in table.find_all("tr")[1:]:
        cells = row.find_all("td")
        name = normalize_space(cells[0].get_text(" ", strip=True))
        description = normalize_space(cells[1].get_text(" ", strip=True))
        entry_id = name_to_id[name]
        _, body = split_full_file(RESOURCES / "stride" / "full" / f"{entry_id}.md")
        normalized_body = normalize_space(body)
        assert normalize_space(name) in normalized_body
        assert description in normalized_body
        checked += 1
    assert checked == EXPECTED_COUNTS["stride"]


def test_llm_full_text_matches_original_file(ids_by_framework) -> None:
    originals = RESOURCES / "owasp-llm" / "original"
    source_by_id = {
        path.name[3:5]: path
        for path in originals.glob("LLM[0-9][0-9]_*.md")
        if path.name[3:5] in {entry["id"][3:5] for entry in ids_by_framework["owasp-llm"]}
    }
    for entry in ids_by_framework["owasp-llm"]:
        source = source_by_id[entry["id"][3:5]]
        _, body = split_full_file(
            RESOURCES / "owasp-llm" / "full" / f"{entry['id']}.md"
        )
        assert body == source.read_text(encoding="utf-8")


def test_agentic_full_text_contains_original_pages(ids_by_framework) -> None:
    source = (
        RESOURCES
        / "owasp-agentic"
        / "original"
        / "OWASP-Top-10-for-Agentic-Applications-2026-12.6-1-1.pdf"
    )
    reader = PdfReader(str(source))
    for entry in ids_by_framework["owasp-agentic"]:
        header, body = split_full_file(
            RESOURCES / "owasp-agentic" / "full" / f"{entry['id']}.md"
        )
        match = re.search(r"PDF pages (\d+)-(\d+)$", header)
        assert match, f"missing page range in {entry['id']} full header"
        start, end = (int(group) for group in match.groups())
        normalized_body = normalize_space(body)
        for page_number in range(start, end + 1):
            page_text = normalize_space(reader.pages[page_number - 1].extract_text() or "")
            assert page_text and page_text in normalized_body


def test_atlas_full_text_matches_original_entry(ids_by_framework) -> None:
    source = RESOURCES / "atlas" / "original" / "ATLAS-2026.12.yaml"
    source_text = source.read_text(encoding="utf-8")
    original = yaml.safe_load(source_text)
    normalized_source = normalize_space(source_text)
    for entry in ids_by_framework["atlas"]:
        _, body = split_full_file(
            RESOURCES / "atlas" / "full" / f"{entry['id']}.md"
        )
        full_object = yaml.safe_load(body)
        section = "tactics" if entry["kind"] == "tactic" else "techniques"
        assert full_object == original[section][entry["id"]]
        assert isinstance(full_object.get("description"), str) and full_object["description"].strip()
        # The complete parsed entry equality above is the YAML equivalent of
        # finding the full text in the original; raw source comparison would
        # trip over YAML's apostrophe escaping.
        assert normalize_space(full_object["name"]) in normalized_source


def test_atlas_mapping_check_matches_current_resources() -> None:
    check = (RESOURCES / "atlas" / "mapping_check.md").read_text(encoding="utf-8")
    assert "ATLAS IDs referenced: 16" in check
    assert "IDs missing from ATLAS 2026.12: 0" in check
    assert "## Missing IDs" in check
    assert "None." in check


def generated_snapshot() -> dict[str, bytes]:
    snapshot: dict[str, bytes] = {}
    for framework in EXPECTED_COUNTS:
        paths = [RESOURCES / framework / "ids.yaml"]
        cards = RESOURCES / framework / "cards.md"
        if cards.exists():
            paths.append(cards)
        full = RESOURCES / framework / "full"
        if full.is_dir():
            paths.extend(sorted(full.glob("*.md")))
        for path in paths:
            snapshot[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    mapping_check = RESOURCES / "atlas" / "mapping_check.md"
    snapshot[mapping_check.relative_to(ROOT).as_posix()] = mapping_check.read_bytes()
    return snapshot


def original_snapshot() -> dict[str, str]:
    snapshot: dict[str, str] = {}
    for framework_dir in sorted(RESOURCES.iterdir()):
        original = framework_dir / "original"
        if not original.is_dir():
            continue
        for path in sorted(original.rglob("*")):
            if path.is_file():
                snapshot[path.relative_to(ROOT).as_posix()] = hashlib.sha256(
                    path.read_bytes()
                ).hexdigest()
    return snapshot


def test_build_is_idempotent_and_keeps_originals_unchanged() -> None:
    before_generated = generated_snapshot()
    before_originals = original_snapshot()
    result = subprocess.run(
        [sys.executable, str(BUILDER)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    assert result.returncode == 0, result.stderr
    assert generated_snapshot() == before_generated
    assert original_snapshot() == before_originals
