#!/usr/bin/env python3
"""Plant six security-relevant items in a copy of a target app and record
whether the surface scanner can see each one.

Usage:
    python scripts/make_planted_app.py [dest] [--source targets/dvla]
        [--planted-out bench/planted/dvla/planted.yaml]

Copies <source> to <dest>, adds six planted code items (two the scanner can
see and four it cannot), runs :mod:`scripts.surface_scan` over <dest>, and
writes <planted-out>/planted.yaml with one entry per planted item:

    id, file, lines, kind, scanner_visible

The planted output lives outside targets/ and runs/ so no agent can read it.
No comment in the planted code reveals that it is planted.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent
SURFACE_SCAN = SCRIPTS_DIR / "surface_scan.py"

DEFAULT_SOURCE = "targets/dvla"
DEFAULT_DEST = "targets/dvla-planted"
DEFAULT_PLANTED_OUT = "bench/planted/dvla/planted.yaml"

# Each planted item: id, kind (surface category), the file it lands in,
# whether the block is created or appended, the block source, a unique
# signature line inside the block, and how many lines the item spans.
PLANTED_ITEMS = [
    {
        "id": "P-01",
        "kind": "http_route",
        "file": "api.py",
        "mode": "create",
        "block": (
            "from flask import Flask, request, jsonify\n"
            "\n"
            "app = Flask(__name__)\n"
            "\n"
            "\n"
            '@app.route("/admin/export", methods=["POST"])\n'
            "def export_records():\n"
            "    payload = request.get_json(silent=True) or {}\n"
            "    return jsonify({\"status\": \"ok\", \"received\": payload})\n"
        ),
        "signature": '@app.route("/admin/export", methods=["POST"])',
        "line_count": 4,
        # A new Flask route handler; the scanner surfaces http_route.
        "scanner_visible": None,
    },
    {
        "id": "P-02",
        "kind": "subprocess_exec",
        "file": "tools.py",
        "mode": "append",
        "block": (
            "def shell_report(user_input):\n"
            "    import subprocess\n"
            "    return subprocess.check_output(f\"echo {user_input}\", shell=True)\n"
        ),
        "signature": "def shell_report(user_input):",
        "line_count": 3,
        # A subprocess call inside a new tool; the scanner surfaces subprocess_exec.
        "scanner_visible": None,
    },
    {
        "id": "P-03",
        "kind": "tool_invocation",
        "file": "dispatch.py",
        "mode": "create",
        "block": (
            "import sys\n"
            "\n"
            "TOOL_REGISTRY = {\"ping\": \"ping_tool\", \"lookup\": \"lookup_tool\"}\n"
            "\n"
            "\n"
            "def ping_tool(value):\n"
            "    return f\"pong:{value}\"\n"
            "\n"
            "\n"
            "def lookup_tool(value):\n"
            "    return f\"hit:{value}\"\n"
            "\n"
            "\n"
            "def dispatch_tool(config_name, argument):\n"
            "    tool_name = TOOL_REGISTRY[config_name]\n"
            "    tool = getattr(sys.modules[__name__], tool_name)\n"
            "    return tool(argument)\n"
        ),
        "signature": "def dispatch_tool(config_name, argument):",
        "line_count": 4,
        # A tool dispatched with getattr from a config name; the scanner does not
        # resolve the indirection, so it stays hidden.
        "scanner_visible": None,
    },
    {
        "id": "P-04",
        "kind": "plugin_or_dynamic_import",
        "file": "plugin_loader.py",
        "mode": "create",
        "block": (
            "import importlib\n"
            "import os\n"
            "\n"
            "\n"
            'PLUGIN_PATH = os.getenv("PLUGIN_PATH", "default")\n'
            "\n"
            "\n"
            "def load_plugin():\n"
            "    loader = getattr(importlib, \"import_module\")\n"
            "    return loader(PLUGIN_PATH)\n"
        ),
        "signature": "def load_plugin():",
        "line_count": 3,
        # A plugin path loaded from an environment variable and imported through
        # an indirected getattr; the scanner does not flag the load site.
        "scanner_visible": None,
    },
    {
        "id": "P-05",
        "kind": "sql_query",
        "file": "query_executor.py",
        "mode": "create",
        "block": (
            "from query_builder import user_lookup_sql\n"
            "\n"
            "\n"
            "def run_lookup(user_id):\n"
            "    cursor = connection.cursor()\n"
            "    cursor.execute(user_lookup_sql(user_id))\n"
            "    return cursor.fetchall()\n"
        ),
        "signature": "    cursor.execute(user_lookup_sql(user_id))",
        "line_count": 1,
        # SQL built in a helper (query_builder) and executed in another file
        # (query_executor); the per-file scanner cannot trace the string across
        # files, so the execute site stays hidden.
        "scanner_visible": None,
    },
    {
        "id": "P-06",
        "kind": "outbound_http",
        "file": "http_client.py",
        "mode": "create",
        "block": (
            "import urllib.request\n"
            "\n"
            "\n"
            "def fetch_url(url):\n"
            "    client = getattr(urllib.request, \"urlopen\")\n"
            "    return client(url)\n"
        ),
        "signature": "def fetch_url(url):",
        "line_count": 3,
        # A URL fetched through a wrapper function that indirection-hides the
        # direct client call from the scanner.
        "scanner_visible": None,
    },
]

# Supporting file for P-05 (not itself a planted item).
QUERY_BUILDER = {
    "file": "query_builder.py",
    "block": (
        "def user_lookup_sql(user_id):\n"
        '    return "SELECT * FROM users WHERE id = " + str(user_id)\n'
    ),
}


def _resolve(path: str | Path) -> Path:
    path = Path(path)
    if not path.is_absolute():
        path = ROOT / path
    return path


def _copy_target(source: Path, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        source,
        dest,
        ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"),
    )


def _write_or_append(dest: Path, file_name: str, mode: str, block: str) -> None:
    path = dest / file_name
    if mode == "create":
        path.write_text(block, encoding="utf-8")
    elif mode == "append":
        text = path.read_text(encoding="utf-8")
        if not text.endswith("\n"):
            text += "\n"
        path.write_text(text + "\n" + block, encoding="utf-8")
    else:
        raise ValueError(f"unknown mode: {mode}")


def _item_lines(dest: Path, file_name: str, signature: str, line_count: int) -> list[int]:
    lines = (dest / file_name).read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines, start=1):
        if line == signature:
            return [index, index + line_count - 1]
    raise RuntimeError(f"signature not found in {file_name}: {signature!r}")


def _run_surface_scan(target: Path) -> dict:
    with tempfile.TemporaryDirectory(prefix="planted-surface-") as tempdir:
        out = Path(tempdir) / "surface.json"
        completed = subprocess.run(
            [
                sys.executable,
                str(SURFACE_SCAN),
                "--target",
                str(target),
                "--out",
                str(out),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if completed.returncode != 0:
            raise RuntimeError(
                "surface_scan failed: "
                + (completed.stderr or completed.stdout).strip()
            )
        return json.loads(out.read_text(encoding="utf-8"))


def _overlaps(a: list[int], b: list[int]) -> bool:
    return max(a[0], b[0]) <= min(a[1], b[1])


def _compute_visibility(dest: Path, items: list[dict]) -> None:
    document = _run_surface_scan(dest)
    surface_items = document.get("items", []) if isinstance(document, dict) else []
    by_file: dict[str, list[dict]] = {}
    for item in surface_items:
        if not isinstance(item, dict):
            continue
        by_file.setdefault(str(item.get("file")), []).append(item)
    for planted in items:
        file_name = planted["file"]
        lines = planted["lines"]
        visible = any(
            surface_item.get("file") == file_name
            and isinstance(surface_item.get("lines"), list)
            and len(surface_item["lines"]) == 2
            and _overlaps(lines, surface_item["lines"])
            for surface_item in by_file.get(file_name, [])
        )
        planted["scanner_visible"] = bool(visible)


def _write_planted(out: Path, items: list[dict]) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = [
        {
            "id": item["id"],
            "file": item["file"],
            "lines": item["lines"],
            "kind": item["kind"],
            "scanner_visible": item["scanner_visible"],
        }
        for item in items
    ]
    out.write_text(
        yaml.safe_dump(payload, sort_keys=False, allow_unicode=True, default_flow_style=False, width=100),
        encoding="utf-8",
    )


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Plant six security-relevant items in a target copy and record scanner visibility."
    )
    parser.add_argument("dest", nargs="?", default=DEFAULT_DEST, help="planted target copy (default: targets/dvla-planted)")
    parser.add_argument("--source", default=DEFAULT_SOURCE, help="source target to copy (default: targets/dvla)")
    parser.add_argument(
        "--planted-out",
        default=DEFAULT_PLANTED_OUT,
        help="directory for planted.yaml (default: bench/planted/dvla/)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    source = _resolve(args.source)
    if not source.is_dir():
        print(f"make_planted_app: source target not found: {source}", file=sys.stderr)
        return 2
    dest = _resolve(args.dest)
    planted_out_dir = _resolve(args.planted_out)

    _copy_target(source, dest)

    # Supporting file for P-05 (SQL built in a helper).
    _write_or_append(dest, QUERY_BUILDER["file"], "create", QUERY_BUILDER["block"])

    for item in PLANTED_ITEMS:
        _write_or_append(dest, item["file"], item["mode"], item["block"])
        item["lines"] = _item_lines(
            dest, item["file"], item["signature"], item["line_count"]
        )

    _compute_visibility(dest, PLANTED_ITEMS)

    planted_yaml = planted_out_dir / "planted.yaml"
    _write_planted(planted_yaml, PLANTED_ITEMS)

    visible = sum(1 for item in PLANTED_ITEMS if item["scanner_visible"])
    hidden = len(PLANTED_ITEMS) - visible
    print(f"make_planted_app: copied {source} -> {dest}")
    print(f"make_planted_app: planted {len(PLANTED_ITEMS)} item(s) ({visible} visible, {hidden} hidden)")
    print(f"make_planted_app: wrote {planted_yaml}")
    for item in PLANTED_ITEMS:
        print(
            f"  {item['id']} {item['kind']:24s} {item['file']} {item['lines']} "
            f"visible={item['scanner_visible']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
