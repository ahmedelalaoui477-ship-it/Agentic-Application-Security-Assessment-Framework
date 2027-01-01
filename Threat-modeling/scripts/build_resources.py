#!/usr/bin/env python3
"""Build normalized framework resources from the pinned originals.

The source trees under ``resources/*/original/`` are read-only. This script
creates ``ids.yaml``, ``cards.md``, and ``full/<ID>.md`` beside each original
tree. All framework text is copied from the originals; no descriptions are
invented or summarized.
"""

from __future__ import annotations

import logging
import re
import shutil
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import yaml
from bs4 import BeautifulSoup
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
RESOURCES = ROOT / "resources"
THREAT_SCHEMA = ROOT / "schemas" / "threat.schema.yaml"

# pypdf reports broken xref entries in the published PDF as warnings. The
# text extraction is still complete, so keep those implementation warnings
# out of the build output.
logging.getLogger("pypdf").setLevel(logging.ERROR)

ATLAS_ID_RE = re.compile(r"AML\.T(?:A\d{4}|\d{4}(?:\.\d{3})?)")
ATLAS_ACTUAL_ID_RE = re.compile(r"AML\.T(?:A\d{4}|\d{4}(?:\.\d{3})?)")
LLM_FILE_RE = re.compile(r"^LLM(0[1-9]|10)_.+\.md$")
LLM_HEADING_RE = re.compile(r"^##\s+(LLM\d{2}):2026\s+(.+?)\s*$")
ASI_HEADING_RE = re.compile(r"^(ASI\d{2}):\s*(.+?)\s+Description\b", re.DOTALL)
PDF_HEADER_RE = re.compile(r"^\s*Page\s+\d+\s+genai\.owasp\.org\s*")
APPENDIX_RE = re.compile(r"^Appendix\s+[A-Z]\b")
SCHEMA_ID_PATTERNS = {
    "owasp-llm": re.compile(r"^LLM\d{2}$"),
    "owasp-agentic": re.compile(r"^ASI\d{2}$"),
    "atlas": ATLAS_ACTUAL_ID_RE,
}


class BuildError(RuntimeError):
    """Raised when an original cannot be extracted cleanly."""


@dataclass(frozen=True)
class Entry:
    id: str
    name: str
    summary: str | None = None
    kind: str | None = None
    note: str | None = None


@dataclass
class FrameworkOutput:
    directory: str
    framework_label: str
    label_key: str
    entries: list[Entry]
    cards_title: str | None
    card_entries: list[Entry] | None = None
    full: dict[str, tuple[str, str]] = field(default_factory=dict)
    mapping_check: str | None = None
    warnings: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.card_entries is None and self.cards_title is not None:
            self.card_entries = self.entries


def normalize_space(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def first_sentence(text: str) -> str:
    """Return the first sentence copied verbatim from ``text``."""
    text = normalize_space(text)
    if not text:
        raise BuildError("empty description while extracting a card")
    abbreviations = {
        "e.g.",
        "i.e.",
        "etc.",
        "vs.",
        "mr.",
        "mrs.",
        "ms.",
        "dr.",
        "u.s.",
        "u.k.",
        "no.",
    }
    for match in re.finditer(r"([.!?][\"'’)\]]*)(?=\s)", text):
        end = match.end(1)
        sentence = text[:end].strip()
        last_token = sentence.rsplit(" ", 1)[-1].lower()
        if last_token in abbreviations or re.fullmatch(r"[a-z]\.", last_token):
            continue
        return sentence
    return text


def render_full(source: str, body: str) -> str:
    if not body.endswith("\n"):
        body += "\n"
    return f"Source: {source}\n\n{body}"


def output_paths(directory: str) -> tuple[Path, Path, Path]:
    framework_dir = RESOURCES / directory
    return (
        framework_dir / "ids.yaml",
        framework_dir / "cards.md",
        framework_dir / "full",
    )


def assert_safe_id(entry_id: str) -> None:
    if not entry_id or entry_id in {".", ".."} or "/" in entry_id or "\\" in entry_id:
        raise BuildError(f"unsafe identifier: {entry_id!r}")


def require_source(path: Path) -> Path:
    if not path.is_file():
        raise BuildError(f"missing original source: {path.relative_to(ROOT)}")
    return path


def read_text(path: Path) -> str:
    require_source(path)
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise BuildError(f"cannot decode original as UTF-8: {path.relative_to(ROOT)}") from exc


def source_label(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def build_stride() -> FrameworkOutput:
    source = require_source(
        RESOURCES
        / "stride"
        / "original"
        / "threat-modeling-tool-threats.html"
    )
    soup = BeautifulSoup(read_text(source), "html.parser")
    tables = soup.find_all("table")
    if len(tables) != 1:
        raise BuildError(f"STRIDE: expected 1 table in {source_label(source)}")
    rows = tables[0].find_all("tr")
    if not rows:
        raise BuildError("STRIDE: table has no rows")
    header = [normalize_space(cell.get_text(" ", strip=True)) for cell in rows[0].find_all(["th", "td"])]
    if header != ["Category", "Description"]:
        raise BuildError(f"STRIDE: unexpected table header: {header!r}")

    schema_ids = {
        "Spoofing": "spoofing",
        "Tampering": "tampering",
        "Repudiation": "repudiation",
        "Information Disclosure": "information_disclosure",
        "Denial of Service": "denial_of_service",
        "Elevation of Privilege": "elevation_of_privilege",
    }
    entries: list[Entry] = []
    full: dict[str, tuple[str, str]] = {}
    for row in rows[1:]:
        cells = row.find_all("td")
        if len(cells) != 2:
            raise BuildError("STRIDE: expected each category row to have 2 cells")
        name = normalize_space(cells[0].get_text(" ", strip=True))
        description = normalize_space(cells[1].get_text(" ", strip=True))
        if name not in schema_ids:
            raise BuildError(f"STRIDE: unexpected category name: {name!r}")
        if not description:
            raise BuildError(f"STRIDE: empty description for {name!r}")
        entry_id = schema_ids[name]
        entries.append(Entry(entry_id, name, first_sentence(description)))
        full[entry_id] = (
            source_label(source),
            f"# {name}\n\n{description}\n",
        )

    if len(entries) != 6 or {entry.name for entry in entries} != set(schema_ids):
        raise BuildError("STRIDE: expected all 6 categories exactly once")
    return FrameworkOutput(
        directory="stride",
        framework_label="STRIDE",
        label_key="stride",
        entries=entries,
        cards_title="STRIDE",
        full=full,
    )


def build_cwe() -> FrameworkOutput:
    archive = require_source(RESOURCES / "cwe" / "original" / "cwec_latest.xml.zip")
    try:
        with zipfile.ZipFile(archive) as zipped:
            xml_members = [name for name in zipped.namelist() if name.lower().endswith(".xml")]
            if len(xml_members) != 1:
                raise BuildError(
                    f"CWE: expected exactly one XML member in {source_label(archive)}, "
                    f"found {len(xml_members)}"
                )
            xml_bytes = zipped.read(xml_members[0])
            xml_member = xml_members[0]
    except zipfile.BadZipFile as exc:
        raise BuildError(f"CWE: invalid zip archive: {source_label(archive)}") from exc

    try:
        root = ElementTree.fromstring(xml_bytes)
    except ElementTree.ParseError as exc:
        raise BuildError("CWE: XML inside the zip is not parseable") from exc

    def local_name(element: ElementTree.Element) -> str:
        return element.tag.rsplit("}", 1)[-1]

    if local_name(root) != "Weakness_Catalog":
        raise BuildError("CWE: XML root is not Weakness_Catalog")
    if root.tag.startswith("{"):
        namespace = root.tag[1:].split("}", 1)[0]
        ElementTree.register_namespace("", namespace)
    ElementTree.register_namespace("html", "http://www.w3.org/1999/xhtml")
    weaknesses_nodes = [child for child in root if local_name(child) == "Weaknesses"]
    if len(weaknesses_nodes) != 1:
        raise BuildError("CWE: expected exactly one Weaknesses section")

    rows: list[tuple[int, Entry]] = []
    seen: set[int] = set()
    nodes_by_id: dict[str, ElementTree.Element] = {}
    for node in weaknesses_nodes[0]:
        if local_name(node) != "Weakness":
            continue
        raw_id = node.get("ID")
        name = node.get("Name")
        if raw_id is None or not raw_id.isdigit() or not name:
            raise BuildError(f"CWE: malformed weakness row: ID={raw_id!r} Name={name!r}")
        numeric = int(raw_id)
        if numeric in seen:
            raise BuildError(f"CWE: duplicate weakness ID: CWE-{raw_id}")
        seen.add(numeric)
        nodes_by_id[raw_id] = node
        rows.append((numeric, Entry(f"CWE-{raw_id}", normalize_space(name))))

    if not rows:
        raise BuildError("CWE: no weaknesses found")
    rows.sort(key=lambda item: item[0])

    shortlist_path = require_source(RESOURCES / "cwe" / "shortlist.yaml")
    try:
        shortlist = yaml.safe_load(read_text(shortlist_path))
    except yaml.YAMLError as exc:
        raise BuildError("CWE: shortlist.yaml is not valid YAML") from exc
    if not isinstance(shortlist, dict) or not isinstance(shortlist.get("groups"), list):
        raise BuildError("CWE: shortlist.yaml has no groups list")

    def mapping_usage(node: ElementTree.Element, cwe_id: str) -> str:
        notes = [item for item in node.iter() if local_name(item) == "Mapping_Notes"]
        if len(notes) != 1:
            raise BuildError(f"CWE: {cwe_id} has {len(notes)} Mapping_Notes entries")
        usages = [item for item in notes[0].iter() if local_name(item) == "Usage"]
        if len(usages) != 1:
            raise BuildError(f"CWE: {cwe_id} has {len(usages)} Mapping_Notes Usage entries")
        usage = normalize_space(usages[0].text or "")
        if not usage:
            raise BuildError(f"CWE: {cwe_id} has an empty Mapping_Notes Usage")
        return usage

    card_entries: list[Entry] = []
    full: dict[str, tuple[str, str]] = {}
    shortlist_seen: set[str] = set()
    flagged: list[tuple[str, str]] = []
    for group in shortlist["groups"]:
        if not isinstance(group, dict):
            raise BuildError("CWE: shortlist group is not a mapping")
        topic = group.get("topic")
        items = group.get("weaknesses")
        if not isinstance(topic, str) or not topic.strip() or not isinstance(items, list) or not items:
            raise BuildError("CWE: shortlist group needs a topic and weaknesses")
        for item in items:
            if not isinstance(item, dict):
                raise BuildError("CWE: shortlist entry is not a mapping")
            cwe_id = item.get("id")
            name = item.get("name")
            reason = item.get("reason")
            note = item.get("note")
            if not isinstance(cwe_id, str) or not re.fullmatch(r"CWE-\d+", cwe_id):
                raise BuildError(f"CWE: invalid shortlist ID: {cwe_id!r}")
            if not isinstance(name, str) or not name.strip():
                raise BuildError(f"CWE: missing name for {cwe_id}")
            if not isinstance(reason, str) or not reason.strip():
                raise BuildError(f"CWE: missing reason for {cwe_id}")
            if note is not None and (not isinstance(note, str) or not note.strip()):
                raise BuildError(f"CWE: invalid note for {cwe_id}")
            if cwe_id in shortlist_seen:
                raise BuildError(f"CWE: duplicate shortlist ID: {cwe_id}")
            shortlist_seen.add(cwe_id)

            raw_id = cwe_id.removeprefix("CWE-")
            node = nodes_by_id.get(raw_id)
            if node is None:
                raise BuildError(f"CWE: {cwe_id} is not a Weakness entry")
            xml_name = normalize_space(node.get("Name") or "")
            if normalize_space(name) != xml_name:
                raise BuildError(f"CWE: shortlist name mismatch for {cwe_id}")
            if node.get("Status") == "Deprecated":
                raise BuildError(f"CWE: {cwe_id} is deprecated")

            descriptions = [child for child in node if local_name(child) == "Description"]
            if len(descriptions) != 1:
                raise BuildError(f"CWE: {cwe_id} has {len(descriptions)} Description elements")
            description = normalize_space("".join(descriptions[0].itertext()))
            if not description:
                raise BuildError(f"CWE: {cwe_id} has an empty Description")

            usage = mapping_usage(node, cwe_id)
            if usage in {"Discouraged", "Prohibited"}:
                flagged.append((cwe_id, usage))

            card_entries.append(
                Entry(cwe_id, xml_name, first_sentence(description), note=note)
            )
            xml_fragment = ElementTree.tostring(node, encoding="unicode").strip()
            body = f"# {cwe_id}: {xml_name}\n\n```xml\n{xml_fragment}\n```\n"
            full[cwe_id] = (f"{source_label(archive)} ({xml_member})", body)

    warnings = [
        f"cwe: {cwe_id} has mapping usage {usage}" for cwe_id, usage in flagged
    ]
    return FrameworkOutput(
        directory="cwe",
        framework_label="CWE",
        label_key="cwe",
        entries=[entry for _, entry in rows],
        cards_title="CWE shortlist",
        card_entries=card_entries,
        full=full,
        warnings=warnings,
    )


def markdown_description(text: str) -> str:
    lines = text.splitlines()
    try:
        heading_index = next(
            index for index, line in enumerate(lines) if line.strip() == "### Description"
        )
    except StopIteration as exc:
        raise BuildError("LLM: entry has no '### Description' section") from exc
    paragraph: list[str] = []
    for line in lines[heading_index + 1 :]:
        if not line.strip():
            if paragraph:
                break
            continue
        paragraph.append(line.strip())
    if not paragraph:
        raise BuildError("LLM: '### Description' section is empty")
    return " ".join(paragraph)


def build_owasp_llm() -> FrameworkOutput:
    originals = RESOURCES / "owasp-llm" / "original"
    files = sorted(
        path
        for path in originals.iterdir()
        if path.is_file() and LLM_FILE_RE.match(path.name)
    )
    if len(files) != 10:
        raise BuildError(f"OWASP LLM: expected 10 entry files, found {len(files)}")

    entries: list[Entry] = []
    full: dict[str, tuple[str, str]] = {}
    seen: set[str] = set()
    for path in files:
        text = read_text(path)
        first_line = text.splitlines()[0] if text.splitlines() else ""
        match = LLM_HEADING_RE.match(first_line)
        if not match:
            raise BuildError(f"OWASP LLM: unexpected heading in {path.name}: {first_line!r}")
        entry_id, name = match.groups()
        file_id = path.name[3:5]
        if entry_id != f"LLM{file_id}":
            raise BuildError(f"OWASP LLM: heading {entry_id} does not match file {path.name}")
        if entry_id in seen:
            raise BuildError(f"OWASP LLM: duplicate entry ID: {entry_id}")
        seen.add(entry_id)
        try:
            description = markdown_description(text)
        except BuildError as exc:
            raise BuildError(f"{exc} in {path.name}") from exc
        entries.append(Entry(entry_id, normalize_space(name), first_sentence(description)))
        full[entry_id] = (source_label(path), text)

    entries.sort(key=lambda entry: entry.id)
    expected = [f"LLM{number:02d}" for number in range(1, 11)]
    if [entry.id for entry in entries] != expected:
        raise BuildError("OWASP LLM: expected entries LLM01 through LLM10")
    return FrameworkOutput(
        directory="owasp-llm",
        framework_label="OWASP LLM Top 10",
        label_key="owasp_llm",
        entries=entries,
        cards_title="OWASP LLM Top 10",
        full=full,
    )


def strip_pdf_header(text: str) -> str:
    return PDF_HEADER_RE.sub("", text, count=1).lstrip()


def build_owasp_agentic() -> FrameworkOutput:
    source = require_source(
        RESOURCES
        / "owasp-agentic"
        / "original"
        / "OWASP-Top-10-for-Agentic-Applications-2026-12.6-1-1.pdf"
    )
    try:
        reader = PdfReader(str(source))
        page_texts = [page.extract_text() or "" for page in reader.pages]
    except Exception as exc:
        raise BuildError(f"OWASP Agentic: cannot read PDF {source_label(source)}: {exc}") from exc

    stripped = [strip_pdf_header(text) for text in page_texts]
    starts: list[tuple[int, str, str]] = []
    for page_number, text in enumerate(stripped, start=1):
        match = ASI_HEADING_RE.match(text)
        if match:
            entry_id, name = match.groups()
            starts.append((page_number, entry_id, normalize_space(name)))

    expected_ids = [f"ASI{number:02d}" for number in range(1, 11)]
    if len(starts) != 10 or sorted(entry_id for _, entry_id, _ in starts) != expected_ids:
        raise BuildError(
            "OWASP Agentic: expected 10 entry headings ASI01 through ASI10, "
            f"found {[entry_id for _, entry_id, _ in starts]}"
        )

    entries: list[Entry] = []
    full: dict[str, tuple[str, str]] = {}
    for position, (start_page, entry_id, name) in enumerate(starts):
        next_start = starts[position + 1][0] if position + 1 < len(starts) else None
        end_page: int | None = None
        for page_number in range(start_page + 1, len(stripped) + 1):
            if next_start is not None and page_number == next_start:
                end_page = page_number - 1
                break
            if next_start is None and APPENDIX_RE.match(stripped[page_number - 1]):
                end_page = page_number - 1
                break
            if next_start is not None:
                continue
        if end_page is None:
            raise BuildError(
                f"OWASP Agentic: cannot find the end of entry {entry_id} after PDF page {start_page}"
            )
        if end_page < start_page:
            raise BuildError(f"OWASP Agentic: invalid page range for {entry_id}")

        heading_match = ASI_HEADING_RE.match(stripped[start_page - 1])
        if not heading_match:
            raise BuildError(f"OWASP Agentic: heading disappeared on page {start_page}")
        description = stripped[start_page - 1][heading_match.end() :]
        if not normalize_space(description):
            raise BuildError(f"OWASP Agentic: empty description for {entry_id}")

        entries.append(Entry(entry_id, name, first_sentence(description)))
        parts: list[str] = []
        for page_number in range(start_page, end_page + 1):
            parts.append(
                f"<!-- PDF page {page_number} -->\n{page_texts[page_number - 1].rstrip()}"
            )
        full[entry_id] = (
            f"{source_label(source)}, PDF pages {start_page}-{end_page}",
            "\n\n".join(parts) + "\n",
        )

    entries.sort(key=lambda entry: entry.id)
    if [entry.id for entry in entries] != expected_ids:
        raise BuildError("OWASP Agentic: expected entries ASI01 through ASI10")
    return FrameworkOutput(
        directory="owasp-agentic",
        framework_label="OWASP Top 10 for Agentic Applications",
        label_key="owasp_agentic",
        entries=entries,
        cards_title="OWASP Top 10 for Agentic Applications",
        full=full,
    )


def mapping_check_text(missing: list[str], referenced_count: int) -> str:
    missing_text = "\n".join(f"- `{entry_id}`" for entry_id in missing) if missing else "None."
    return (
        "# ATLAS mapping check\n\n"
        "ATLAS IDs found under `resources/owasp-llm/original/mappings/` were "
        "compared with the tactics and techniques in "
        "`resources/atlas/original/ATLAS-2026.12.yaml`.\n\n"
        f"- ATLAS IDs referenced: {referenced_count}\n"
        f"- IDs missing from ATLAS 2026.12: {len(missing)}\n\n"
        "## Missing IDs\n\n"
        f"{missing_text}\n"
    )


def build_atlas() -> FrameworkOutput:
    source = require_source(RESOURCES / "atlas" / "original" / "ATLAS-2026.12.yaml")
    try:
        data = yaml.safe_load(read_text(source))
    except yaml.YAMLError as exc:
        raise BuildError(f"ATLAS: cannot parse YAML: {source_label(source)}") from exc
    if not isinstance(data, dict):
        raise BuildError("ATLAS: YAML root is not a mapping")

    entries: list[Entry] = []
    full: dict[str, tuple[str, str]] = {}
    known_ids: set[str] = set()
    for section, expected_kind in (("tactics", "tactic"), ("techniques", "technique")):
        objects = data.get(section)
        if not isinstance(objects, dict) or not objects:
            raise BuildError(f"ATLAS: missing or empty {section!r} mapping")
        for source_id, obj in objects.items():
            if not isinstance(obj, dict):
                raise BuildError(f"ATLAS: {source_id} is not a mapping")
            if obj.get("id") != source_id:
                raise BuildError(f"ATLAS: key/id mismatch for {source_id}")
            if obj.get("object-type") != expected_kind:
                raise BuildError(
                    f"ATLAS: {source_id} has object-type {obj.get('object-type')!r}, "
                    f"expected {expected_kind!r}"
                )
            name = obj.get("name")
            description = obj.get("description")
            if not isinstance(name, str) or not name.strip():
                raise BuildError(f"ATLAS: missing name for {source_id}")
            if not isinstance(description, str) or not description.strip():
                raise BuildError(f"ATLAS: missing description for {source_id}")
            if source_id in known_ids:
                raise BuildError(f"ATLAS: duplicate ID: {source_id}")
            known_ids.add(source_id)
            entries.append(
                Entry(source_id, normalize_space(name), first_sentence(description), expected_kind)
            )
            body = yaml.safe_dump(
                obj,
                sort_keys=False,
                allow_unicode=True,
                default_flow_style=False,
                width=1000,
            )
            full[source_id] = (source_label(source), body)

    mapping_dir = RESOURCES / "owasp-llm" / "original" / "mappings"
    if not mapping_dir.is_dir():
        raise BuildError("ATLAS mapping check: OWASP LLM mappings directory is missing")
    referenced: set[str] = set()
    for path in sorted(mapping_dir.rglob("*")):
        if path.is_file():
            referenced.update(ATLAS_ID_RE.findall(read_text(path)))
    missing = sorted(referenced - known_ids)

    return FrameworkOutput(
        directory="atlas",
        framework_label="MITRE ATLAS",
        label_key="atlas",
        entries=entries,
        cards_title="MITRE ATLAS",
        full=full,
        mapping_check=mapping_check_text(missing, len(referenced)),
    )


def validate_outputs(outputs: list[FrameworkOutput]) -> None:
    schema = yaml.safe_load(read_text(THREAT_SCHEMA))
    label_properties = (
        schema.get("properties", {})
        .get("labels", {})
        .get("properties", {})
    )
    if not isinstance(label_properties, dict):
        raise BuildError("threat.schema.yaml: labels.properties is missing")

    for output in outputs:
        ids = [entry.id for entry in output.entries]
        if len(ids) != len(set(ids)):
            raise BuildError(f"{output.directory}: duplicate IDs in ids.yaml")
        if output.label_key not in label_properties:
            raise BuildError(
                f"{output.directory}: label {output.label_key!r} is not in threat.schema.yaml"
            )

        schema_rule = label_properties[output.label_key].get("items", {})
        schema_enum = schema_rule.get("enum")
        schema_pattern = schema_rule.get("pattern")
        own_pattern = SCHEMA_ID_PATTERNS.get(output.directory)
        for entry in output.entries:
            assert_safe_id(entry.id)
            if own_pattern and not own_pattern.fullmatch(entry.id):
                raise BuildError(
                    f"{output.directory}: {entry.id!r} does not match expected format "
                    f"{own_pattern.pattern!r}"
                )
            # Atlas tactics stay in ids.yaml as reference IDs, but the schema's
            # labels.atlas accepts technique identifiers only.
            if output.directory == "atlas" and entry.kind == "tactic":
                continue
            if schema_enum is not None and entry.id not in schema_enum:
                raise BuildError(
                    f"{output.directory}: {entry.id!r} is not in threat.schema.yaml enum"
                )
            if schema_pattern and not re.match(schema_pattern, entry.id):
                raise BuildError(
                    f"{output.directory}: {entry.id!r} does not match schema pattern "
                    f"{schema_pattern!r}"
                )
        if output.cards_title is not None:
            card_entries = output.card_entries or []
            known_ids = {entry.id for entry in output.entries}
            card_ids = [entry.id for entry in card_entries]
            if not card_entries:
                raise BuildError(f"{output.directory}: cards configured but no card entries")
            if len(card_ids) != len(set(card_ids)):
                raise BuildError(f"{output.directory}: duplicate card IDs")
            if not set(card_ids) <= known_ids:
                raise BuildError(f"{output.directory}: card ID not present in ids.yaml")
            if any(entry.summary is None for entry in card_entries):
                raise BuildError(f"{output.directory}: card entry has no summary")

    atlas = next(output for output in outputs if output.directory == "atlas")
    tactics = [entry for entry in atlas.entries if entry.kind == "tactic"]
    if tactics:
        atlas.warnings.append(
            "atlas: ids.yaml includes "
            f"{len(tactics)} tactic IDs (AML.TA...) as required, but "
            "threat.schema.yaml labels.atlas accepts only technique IDs; "
            "tactic IDs remain reference IDs and are not valid label values."
        )


def ids_document(output: FrameworkOutput) -> dict[str, Any]:
    ids: list[dict[str, str]] = []
    for entry in output.entries:
        item = {"id": entry.id, "name": entry.name}
        if entry.kind is not None:
            item["kind"] = entry.kind
        ids.append(item)
    return {
        "framework": output.framework_label,
        "ids": ids,
    }


def render_cards(output: FrameworkOutput) -> str:
    if output.cards_title is None:
        raise BuildError(f"{output.directory}: no card title configured")
    card_entries = output.card_entries or []
    if not card_entries:
        raise BuildError(f"{output.directory}: no card entries configured")
    lines = [f"# {output.cards_title} cards", ""]
    for entry in card_entries:
        if entry.summary is None:
            raise BuildError(f"{output.directory}: no summary extracted for {entry.id}")
        kind = f" ({entry.kind})" if entry.kind else ""
        lines.extend([f"## {entry.id} — {entry.name}{kind}", "", entry.summary, ""])
        if entry.note is not None:
            lines.extend([f"**Note:** {entry.note}", ""])
    return "\n".join(lines).rstrip() + "\n"


def write_yaml(path: Path, data: Any) -> None:
    text = yaml.safe_dump(
        data,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
        width=1000,
    )
    path.write_text(text, encoding="utf-8")


def write_outputs(outputs: list[FrameworkOutput]) -> None:
    for output in outputs:
        ids_path, cards_path, full_dir = output_paths(output.directory)
        if "original" in ids_path.parts or "original" in cards_path.parts:
            raise BuildError(f"refusing to write inside an original tree: {output.directory}")
        write_yaml(ids_path, ids_document(output))

        if output.cards_title is None:
            cards_path.unlink(missing_ok=True)
            if full_dir.exists():
                shutil.rmtree(full_dir)
        else:
            card_entries = output.card_entries or []
            cards_path.write_text(render_cards(output), encoding="utf-8")
            if full_dir.exists():
                shutil.rmtree(full_dir)
            full_dir.mkdir(parents=True)
            if set(output.full) != {entry.id for entry in card_entries}:
                raise BuildError(
                    f"{output.directory}: cards and full-entry set do not match"
                )
            for entry in card_entries:
                assert_safe_id(entry.id)
                source, body = output.full[entry.id]
                (full_dir / f"{entry.id}.md").write_text(
                    render_full(source, body), encoding="utf-8"
                )

        if output.mapping_check is not None:
            mapping_path = RESOURCES / output.directory / "mapping_check.md"
            mapping_path.write_text(output.mapping_check, encoding="utf-8")


def build_all() -> list[FrameworkOutput]:
    outputs = [
        build_stride(),
        build_cwe(),
        build_owasp_llm(),
        build_owasp_agentic(),
        build_atlas(),
    ]
    validate_outputs(outputs)
    return outputs


def main() -> int:
    try:
        outputs = build_all()
        write_outputs(outputs)
    except BuildError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    for output in outputs:
        print(f"{output.directory}: {len(output.entries)} IDs")
        for warning in output.warnings:
            print(f"WARNING: {warning}")
    atlas = next(output for output in outputs if output.directory == "atlas")
    missing_count = atlas.mapping_check.count("\n- `") if atlas.mapping_check else 0
    print(f"atlas: {missing_count} missing mapped ATLAS IDs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
