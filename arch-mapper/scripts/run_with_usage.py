#!/usr/bin/env python3
"""Run `opencode run` and append an authoritative token and cost summary.

Usage:
    python scripts/run_with_usage.py [run] [opencode run options...] [message...]

The wrapper streams the normal `opencode run` output unchanged, then prints one
summary block after the child exits. Usage comes from the local
`token-usage-summary` server plugin state when available, with a fallback to
`GET /api/session/{sessionID}`. Missing values are reported as `Unavailable`.

Environment:
    OPENCODE_BIN                        opencode command/path (default: opencode)
    OPENCODE_USAGE_SUMMARY_STATE_DIR    plugin state directory
"""

from __future__ import annotations

import json
import math
import os
import shlex
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from urllib.parse import quote

SUMMARY_HEADING = "Token usage & cost"
USAGE_FIELDS = (
    "cost",
    "input",
    "output",
    "reasoning",
    "cache_read",
    "cache_write",
)
TOKEN_FIELDS = ("input", "output", "reasoning", "cache_read", "cache_write")
TOKEN_LABELS = (
    ("input", "Input tokens"),
    ("output", "Output tokens"),
    ("reasoning", "Reasoning tokens"),
    ("cache_read", "Cache read tokens"),
    ("cache_write", "Cache write tokens"),
)
API_TIMEOUT_SECONDS = 30


class WrapperError(RuntimeError):
    pass


def _opencode_command() -> list[str]:
    value = os.environ.get("OPENCODE_BIN", "opencode").strip()
    command = shlex.split(value) if value else ["opencode"]
    return command or ["opencode"]


def _state_dir() -> Path:
    value = os.environ.get("OPENCODE_USAGE_SUMMARY_STATE_DIR")
    if value and value.strip():
        return Path(value.strip()).expanduser()
    uid = os.getuid() if hasattr(os, "getuid") else "user"
    return Path(tempfile.gettempdir()) / f"opencode-token-usage-summary-{uid}"


def _state_file(session_id: str) -> Path:
    return _state_dir() / "sessions" / f"{quote(session_id, safe='')}.json"


def _api_json(
    base: list[str],
    operation: str,
    *,
    data: dict | None = None,
    params: dict[str, object] | None = None,
    server: str | None = None,
) -> dict | None:
    command = [*base]
    if server:
        command += ["--server", server]
    command += ["api", operation]
    if data is not None:
        command += ["-d", json.dumps(data)]
    for key, value in (params or {}).items():
        command += ["--param", f"{key}={value}"]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=API_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    try:
        payload = json.loads(result.stdout)
    except (json.JSONDecodeError, UnicodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _session_from_response(payload: dict | None) -> dict | None:
    if not isinstance(payload, dict):
        return None
    data = payload.get("data")
    return data if isinstance(data, dict) else None


def _number(value: object) -> int | float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)) and math.isfinite(value) and value >= 0:
        return value
    return None


def _empty_usage() -> dict[str, int | float | None]:
    return {field: None for field in USAGE_FIELDS}


def _zero_usage() -> dict[str, int | float | None]:
    return {field: 0 for field in USAGE_FIELDS}


def _extract_usage(document: object) -> dict[str, int | float | None]:
    usage = _empty_usage()
    if not isinstance(document, dict):
        return usage
    usage["cost"] = _number(document.get("cost"))
    tokens = document.get("tokens")
    if not isinstance(tokens, dict):
        return usage
    usage["input"] = _number(tokens.get("input"))
    usage["output"] = _number(tokens.get("output"))
    usage["reasoning"] = _number(tokens.get("reasoning"))
    cache = tokens.get("cache")
    if isinstance(cache, dict):
        usage["cache_read"] = _number(cache.get("read"))
        usage["cache_write"] = _number(cache.get("write"))
    return usage


def _combine_usage(
    primary: dict[str, int | float | None] | None,
    fallback: dict[str, int | float | None] | None,
) -> dict[str, int | float | None]:
    primary = primary if isinstance(primary, dict) else {}
    fallback = fallback if isinstance(fallback, dict) else {}
    combined = _empty_usage()
    for field in USAGE_FIELDS:
        value = primary.get(field)
        if value is None:
            value = fallback.get(field)
        combined[field] = value
    return combined


def _usage_delta(
    before: dict[str, int | float | None] | None,
    after: dict[str, int | float | None] | None,
) -> dict[str, int | float | None]:
    delta = _empty_usage()
    if not isinstance(before, dict) or not isinstance(after, dict):
        return delta
    for field in USAGE_FIELDS:
        prior = before.get(field)
        current = after.get(field)
        if prior is None or current is None or current < prior:
            continue
        delta[field] = current - prior
    return delta


def _read_plugin_usage(session_id: str) -> dict[str, int | float | None]:
    path = _state_file(session_id)
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return _empty_usage()
    if not isinstance(document, dict):
        return _empty_usage()
    return _extract_usage(document.get("usage"))


def _has_usage(usage: dict[str, int | float | None]) -> bool:
    return any(usage.get(field) is not None for field in USAGE_FIELDS)


def _format_tokens(value: int | float | None) -> str:
    if value is None:
        return "Unavailable"
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, int):
        return f"{value:,}"
    return f"{value:,.2f}"


def _format_cost(value: int | float | None) -> str:
    if value is None:
        return "Unavailable"
    return f"${value:.6f}"


def _total_tokens(usage: dict[str, int | float | None]) -> int | float | None:
    components = [usage.get(field) for field in TOKEN_FIELDS]
    if any(value is None for value in components):
        return None
    return sum(component for component in components if component is not None)


def format_summary(usage: dict[str, int | float | None]) -> str:
    lines = [SUMMARY_HEADING]
    lines.append(f"Total tokens: {_format_tokens(_total_tokens(usage))}")
    for field, label in TOKEN_LABELS:
        lines.append(f"{label}: {_format_tokens(usage.get(field))}")
    lines.append(f"Cost (USD): {_format_cost(usage.get('cost'))}")
    return "\n".join(lines)


def _extract_server(args: list[str]) -> str | None:
    for index, argument in enumerate(args):
        if argument == "--server" and index + 1 < len(args):
            return args[index + 1]
        if argument.startswith("--server="):
            return argument.split("=", 1)[1]
    return None


def _extract_session_option(args: list[str]) -> str | None:
    for index, argument in enumerate(args):
        if argument in ("--session", "-s") and index + 1 < len(args):
            return args[index + 1]
        if argument.startswith("--session="):
            return argument.split("=", 1)[1]
        if argument.startswith("-s") and len(argument) > 2:
            return argument[2:]
    return None


def _strip_continue(args: list[str]) -> tuple[bool, list[str]]:
    found = False
    remaining: list[str] = []
    for argument in args:
        if argument in ("--continue", "-c"):
            found = True
            continue
        remaining.append(argument)
    return found, remaining


def _generated_session_id() -> str:
    return f"ses_usage_{uuid.uuid4().hex}"


def _create_session(
    base: list[str],
    session_id: str,
    cwd: Path,
    server: str | None,
) -> dict | None:
    payload = _api_json(
        base,
        "session.create",
        data={
            "id": session_id,
            "location": {"directory": str(cwd)},
        },
        server=server,
    )
    return _session_from_response(payload)


def _get_session(
    base: list[str],
    session_id: str,
    server: str | None,
) -> dict | None:
    payload = _api_json(
        base,
        "session.get",
        params={"sessionID": session_id},
        server=server,
    )
    return _session_from_response(payload)


def _latest_session(
    base: list[str],
    cwd: Path,
    server: str | None,
) -> dict | None:
    payload = _api_json(
        base,
        "session.list",
        params={
            "limit": 1,
            "order": "desc",
            "directory": str(cwd),
            "archived": "false",
        },
        server=server,
    )
    if not isinstance(payload, dict):
        return None
    data = payload.get("data")
    if not isinstance(data, list) or not data:
        return None
    first = data[0]
    return first if isinstance(first, dict) else None


def _prepare_session(
    base: list[str],
    args: list[str],
    cwd: Path,
    server: str | None,
) -> tuple[str | None, list[str], dict[str, int | float | None] | None]:
    """Return (sessionID, forwarded args, pre-run cumulative usage)."""
    session_id = _extract_session_option(args)

    if session_id:
        document = _get_session(base, session_id, server)
        if document is None:
            document = _create_session(base, session_id, cwd, server)
        before = _extract_usage(document) if document is not None else None
        return session_id, list(args), before

    continued, without_continue = _strip_continue(args)
    if continued:
        latest = _latest_session(base, cwd, server)
        if latest is not None and isinstance(latest.get("id"), str):
            session_id = latest["id"]
            before = _extract_usage(latest)
            return session_id, ["--session", session_id, *without_continue], before
        # The API is unavailable. Run untouched and report the summary as
        # unavailable rather than guessing which session was continued.
        return None, list(args), None

    session_id = _generated_session_id()
    # Creating the session first gives the server the project location and
    # lets the local plugin subscribe before the run starts. The CLI can still
    # create the session if this best-effort call fails.
    _create_session(base, session_id, cwd, server)
    return session_id, ["--session", session_id, *args], _zero_usage()


def _run_child(base: list[str], args: list[str]) -> int:
    command = [*base, "run", *args]
    try:
        result = subprocess.run(command, check=False)
    except FileNotFoundError:
        print(f"run_with_usage: opencode command not found: {base[0]}", file=sys.stderr)
        return 127
    except OSError as exc:
        print(f"run_with_usage: failed to start opencode: {exc}", file=sys.stderr)
        return 127
    if result.returncode < 0:
        return 128 + abs(result.returncode)
    return result.returncode


def _print_summary(usage: dict[str, int | float | None]) -> None:
    sys.stdout.write("\n" + format_summary(usage) + "\n")
    sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    raw_args = list(sys.argv[1:] if argv is None else argv)
    if raw_args and raw_args[0] == "run":
        raw_args = raw_args[1:]

    if "--standalone" in raw_args:
        print(
            "run_with_usage: --standalone is not supported because the summary "
            "needs the background server's session and plugin state.",
            file=sys.stderr,
        )
        return 2

    base = _opencode_command()
    cwd = Path.cwd()
    server = _extract_server(raw_args)
    session_id, forwarded_args, before = _prepare_session(base, raw_args, cwd, server)

    child_status = _run_child(base, forwarded_args)

    after = _empty_usage()
    if session_id:
        document = _get_session(base, session_id, server)
        if document is not None:
            after = _extract_usage(document)
        plugin_usage = _read_plugin_usage(session_id)
        if not _has_usage(after) or _has_usage(plugin_usage):
            after = _combine_usage(after, plugin_usage)
        summary_usage = _usage_delta(before, after)
    else:
        summary_usage = _empty_usage()

    try:
        _print_summary(summary_usage)
    except Exception:
        _print_summary(_empty_usage())
    return child_status


if __name__ == "__main__":
    sys.exit(main())
