#!/usr/bin/env python3
"""Minimal OpenCode stub for run_with_usage tests."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def _load_state(path: Path) -> dict:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {"phase": "before", "api_calls": []}
    return document if isinstance(document, dict) else {"phase": "before", "api_calls": []}


def _save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state), encoding="utf-8")


def _read_fixture(name: str) -> dict:
    document = json.loads(Path(name).read_text(encoding="utf-8"))
    return document if isinstance(document, dict) else {"data": {}}


def _api_parts(args: list[str]) -> tuple[str | None, dict, dict[str, str]]:
    operation = None
    data: dict = {}
    params: dict[str, str] = {}
    index = 0
    while index < len(args):
        argument = args[index]
        if argument in ("-d", "--data") and index + 1 < len(args):
            try:
                parsed = json.loads(args[index + 1])
            except json.JSONDecodeError:
                parsed = {}
            data = parsed if isinstance(parsed, dict) else {}
            index += 2
            continue
        if argument == "--param" and index + 1 < len(args):
            key, _, value = args[index + 1].partition("=")
            params[key] = value
            index += 2
            continue
        if operation is None and not argument.startswith("-"):
            operation = argument
        index += 1
    return operation, data, params


def _handle_api(args: list[str], state_path: Path, state: dict) -> int:
    operation, data, _params = _api_parts(args)
    state.setdefault("api_calls", []).append(operation)
    _save_state(state_path, state)

    if os.environ.get("STUB_API_FAIL") == "1":
        print("stub api unavailable", file=sys.stderr)
        return 1

    if operation == "session.create":
        document = _read_fixture(os.environ["STUB_BEFORE_FIXTURE"])
        session = document.get("data")
        session = dict(session) if isinstance(session, dict) else {}
        if isinstance(data.get("id"), str):
            session["id"] = data["id"]
        print(json.dumps({"data": session}))
        return 0

    if operation == "session.get":
        phase = state.get("phase", "before")
        if (
            phase == "after"
            and os.environ.get("STUB_API_FAIL_AFTER_RUN") == "1"
        ):
            print("stub api failed after run", file=sys.stderr)
            return 1
        name = (
            os.environ.get("STUB_AFTER_FIXTURE", os.environ["STUB_BEFORE_FIXTURE"])
            if phase == "after"
            else os.environ["STUB_BEFORE_FIXTURE"]
        )
        print(json.dumps(_read_fixture(name)))
        return 0

    if operation == "session.list":
        if os.environ.get("STUB_LIST_EMPTY") == "1":
            print(json.dumps({"data": [], "cursor": {"previous": None, "next": None}}))
            return 0
        document = _read_fixture(os.environ["STUB_BEFORE_FIXTURE"])
        print(
            json.dumps(
                {
                    "data": [document.get("data", {})],
                    "cursor": {"previous": None, "next": None},
                }
            )
        )
        return 0

    print(f"stub unknown api operation: {operation}", file=sys.stderr)
    return 1


def main() -> int:
    args = sys.argv[1:]
    state_path = Path(os.environ.get("STUB_STATE", "stub-state.json"))
    state = _load_state(state_path)

    if args and args[0] == "run":
        sys.stdout.write(os.environ.get("STUB_STDOUT", "agent final response\n"))
        sys.stdout.flush()
        sys.stderr.write(os.environ.get("STUB_STDERR", ""))
        sys.stderr.flush()
        state["phase"] = "after"
        state["run_args"] = args[1:]
        _save_state(state_path, state)
        return int(os.environ.get("STUB_RUN_EXIT", "0"))

    if "api" in args:
        index = args.index("api")
        return _handle_api(args[index + 1 :], state_path, state)

    print("stub: expected run or api", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
