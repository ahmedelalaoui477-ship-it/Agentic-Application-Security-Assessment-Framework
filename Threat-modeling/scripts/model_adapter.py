"""Small model-call adapter boundary and the current fake adapter."""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

import yaml


RATE_LIMIT_MARKERS = (
    "429",
    "too many requests",
    "rate limit",
    "rate_limit",
    "ratelimit",
)


class ModelAdapterError(RuntimeError):
    kind = "failed"


class ModelRateLimitError(ModelAdapterError):
    kind = "rate_limited"


@dataclass
class ModelRequest:
    stage: str
    model: str
    prompt: str
    context: dict[str, Any] = field(default_factory=dict)
    cwd: Path | None = None


class ModelAdapter(Protocol):
    def generate(self, request: ModelRequest) -> str:
        ...


def _fake_finding(finding_id: str = "RV-01") -> dict[str, Any]:
    return {
        "id": finding_id,
        "type": "missed",
        "problem": "Fake reviewer issue.",
        "searched": "fake reviewer search",
        "suggested_fix": "Fix the fake reviewer issue.",
    }


def _fake_chunk_payload(request: ModelRequest) -> dict[str, Any]:
    context = request.context
    chunk = context["chunk"]
    threat_id = context["threat_id"]
    scenario_id = context["scenario_id"]
    evidence = context.get("evidence") or []
    if not evidence:
        raise ModelAdapterError(
            f"fake adapter has no code evidence for chunk {chunk.get('id')}"
        )

    paths = chunk.get("paths") or []
    if paths:
        map_path = list(paths[0]["shortest"])
    elif chunk.get("entry_points"):
        map_path = [chunk["entry_points"][0]]
    elif chunk.get("sink_ids"):
        map_path = [chunk["sink_ids"][0]]
    else:
        map_path = [chunk["map_ids"][0]]

    attacker = (
        "planted_text"
        if chunk.get("start_kind") == "data_store"
        else "outsider"
    )
    start_id = map_path[0]
    threat = {
        "id": threat_id,
        "title": f"Candidate threat from {chunk.get('id')}",
        "attacker": attacker,
        "asset": f"{start_id} ({chunk.get('id')})",
        "map_path": map_path,
        "code_evidence": [dict(evidence[0])],
        "controls": [],
        "labels": {
            "stride": ["spoofing"],
            "cwe": ["CWE-79"],
            "owasp_llm": ["LLM01"],
            "owasp_agentic": ["ASI01"],
            "atlas": ["AML.T0000"],
        },
        "likelihood": {"level": "High", "reason": "Fake analyst likelihood."},
        "impact": {"level": "High", "reason": "Fake analyst impact."},
        "overall": "High",
        "confidence": {"level": "Low", "unknown": "Fake adapter output."},
        "status": "listed_only",
    }
    scenario = {
        "id": scenario_id,
        "threat_ids": [threat_id],
        "preconditions": ["Fake adapter test target."],
        "steps": ["Run the fake adapter test step."],
        "success_proof": "The fake marker is observed.",
        "failure_signs": ["The fake marker is absent."],
        "tries": 0,
        "safety": {
            "possible_damage": "None; fake adapter only.",
            "reset": "No reset required.",
        },
    }
    covered = set(map_path)
    coverage = []
    for map_id in list(chunk.get("entry_points", [])) + list(
        chunk.get("sink_ids", [])
    ):
        if map_id in covered:
            coverage.append({"map_id": map_id, "threat_ids": [threat_id]})
        else:
            coverage.append(
                {
                    "map_id": map_id,
                    "no_threat_reason": "No threat path recorded in this chunk.",
                }
            )
    return {
        "threats": [threat],
        "scenarios": [scenario],
        "coverage": coverage,
        "map_problems": [],
    }


def _make_finding(finding_id: str = "RV-01", finding_type: str = "missed",
                  problem: str = "Fake reviewer issue.",
                  evidence: dict[str, Any] | None = None,
                  searched: str | None = None,
                  suggested_fix: str = "Fix the fake reviewer issue.",
                  threat_id: str | None = None) -> dict[str, Any]:
    """Create a reviewer finding matching the reviewer_findings schema."""
    finding: dict[str, Any] = {
        "id": finding_id,
        "type": finding_type,
        "problem": problem,
        "suggested_fix": suggested_fix,
    }
    if evidence is not None:
        finding["evidence"] = evidence
    if searched is not None:
        finding["searched"] = searched
    if threat_id is not None:
        finding["threat_id"] = threat_id
    return finding


def _responses_for(findings: list[dict[str, Any]], context: dict[str, Any]) -> list[dict[str, Any]]:
    fallback = context.get("evidence") or []
    responses: list[dict[str, Any]] = []
    for finding in findings:
        if not isinstance(finding, dict):
            continue
        finding_id = finding.get("id", "RV-01")
        evidence = finding.get("evidence")
        if not isinstance(evidence, dict):
            evidence = fallback[0] if fallback else {"file": "app.py", "lines": [1, 1]}
        responses.append(
            {
                "finding_id": finding_id,
                "status": "fixed",
                "reason": "Fake analyst fixed the finding.",
                "evidence": dict(evidence),
            }
        )
    return responses


def _fenced_yaml(document: Any) -> str:
    """Return a fake model response in the required fenced yaml block."""
    return "```yaml\n" + yaml.safe_dump(
        document, sort_keys=False, allow_unicode=True
    ) + "```"


@dataclass
class FakeModelAdapter:
    failures: dict[str, str] = field(default_factory=dict)
    review_failures: dict[str, int] = field(default_factory=dict)
    blind_findings: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    chain_modify_threat_id: str | None = None
    chain_failures: int = 0
    chain_findings: list[dict[str, Any]] = field(default_factory=list)
    omit_responses: bool = False
    calls: list[dict[str, Any]] = field(default_factory=list)
    confirmed_blind: set[str] = field(default_factory=set)

    def generate(self, request: ModelRequest) -> str:
        context = request.context
        chunk = context.get("chunk")

        def chunk_id() -> str:
            if isinstance(chunk, dict):
                return str(chunk.get("id", ""))
            return ""

        self.calls.append(
            {
                "stage": request.stage,
                "model": request.model,
                "chunk": chunk_id(),
                "scope": str(context.get("scope", "")),
                "context_keys": sorted(context.keys()),
            }
        )
        failure = self.failures.get(f"{request.stage}:{request.model}")
        if failure == "rate_limited":
            raise ModelRateLimitError(
                f"fake rate limit in {request.stage} with {request.model}"
            )
        if failure == "failed":
            raise ModelAdapterError(
                f"fake failure in {request.stage} with {request.model}"
            )

        if request.stage == "analyst":
            payload = _fake_chunk_payload(request)
            return _fenced_yaml(payload)

        if request.stage == "fix":
            scope = context.get("scope")
            if scope == "chain":
                payload = deepcopy(context.get("payload", {}))
            else:
                payload = _fake_chunk_payload(request)
            findings = context.get("findings") or []
            responses = [] if self.omit_responses else _responses_for(findings, context)
            payload["responses"] = responses
            return _fenced_yaml(payload)

        if request.stage == "blind":
            findings = self.blind_findings.get(chunk_id(), [])
            if findings:
                return _fenced_yaml(
                    {"verdict": "issues", "findings": findings}
                )
            return _fenced_yaml({"verdict": "pass", "findings": []})

        if request.stage == "verify":
            if context.get("scope") == "chain":
                if self.chain_failures > 0:
                    self.chain_failures -= 1
                    findings = list(self.chain_findings)
                    return _fenced_yaml(
                        {
                            "verdict": "issues" if findings else "pass",
                            "findings": findings,
                        }
                    )
                return _fenced_yaml(
                    {"verdict": "pass", "findings": []}
                )
            cid = chunk_id()
            findings: list[dict[str, Any]] = []
            blind = context.get("blind_findings") or []
            if blind and cid not in self.confirmed_blind:
                self.confirmed_blind.add(cid)
                findings.extend(blind)
            remaining = self.review_failures.get(cid, 0)
            if remaining > 0:
                self.review_failures[cid] = remaining - 1
                findings.append(_fake_finding())
            return _fenced_yaml(
                {
                    "verdict": "issues" if findings else "pass",
                    "findings": findings,
                }
            )

        if request.stage == "recheck":
            cid = chunk_id()
            remaining = self.review_failures.get(cid, 0)
            if remaining > 0:
                self.review_failures[cid] = remaining - 1
                return _fenced_yaml(
                    {"verdict": "issues", "findings": [_fake_finding()]}
                )
            return _fenced_yaml({"verdict": "pass", "findings": []})

        if request.stage == "chain":
            payload = deepcopy(context.get("merged", {}))
            if self.chain_modify_threat_id:
                for threat in payload.get("threats", []):
                    if (
                        isinstance(threat, dict)
                        and threat.get("id") == self.chain_modify_threat_id
                    ):
                        threat["title"] = (
                            str(threat.get("title", "")) + " [chain-modified]"
                        )
            return _fenced_yaml(
                {
                    "verdict": "pass",
                    "threats": payload.get("threats", []),
                    "scenarios": payload.get("scenarios", []),
                    "coverage": payload.get("coverage", []),
                    "map_problems": payload.get("map_problems", []),
                }
            )

        raise ModelAdapterError(f"unknown fake stage: {request.stage}")


AGENT_BY_STAGE = {
    "analyst": "analyst",
    "fix": "analyst",
    "blind": "reviewer",
    "verify": "reviewer",
    "recheck": "reviewer",
    "chain": "chain",
}


@dataclass
class OpenCodeAdapter:
    """Run model stages through the OpenCode CLI.

    The model always comes from ModelRequest.model (the command line).  Every
    call is logged with its prompt, output, timestamps and exit status.
    """

    command: str = "opencode"
    log_dir: Path | None = None
    cwd: Path | None = None
    timeout: float | None = None
    calls: list[dict[str, Any]] = field(default_factory=list)
    _log_index: int = 0

    @staticmethod
    def _is_rate_limit(returncode: int, stdout: str, stderr: str) -> bool:
        if returncode == 0:
            return False
        output = (stdout + "\n" + stderr).lower()
        return any(marker in output for marker in RATE_LIMIT_MARKERS)

    @staticmethod
    def _extract_output(stdout: str) -> str:
        """Return the raw model output.

        Fenced-block extraction belongs to the runner so every model response
        is parsed by the same rule: only the last fenced yaml block is read,
        and output without one is retried instead of guessed.
        """
        return stdout.strip()

    def _agent_for(self, request: ModelRequest) -> str:
        agent = request.context.get("agent")
        if isinstance(agent, str) and agent.strip():
            return agent.strip()
        return AGENT_BY_STAGE.get(request.stage, request.stage)

    def _write_log(self, record: dict[str, Any], request: ModelRequest) -> None:
        if self.log_dir is None:
            return
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self._log_index += 1
        stage = re.sub(r"[^A-Za-z0-9_.-]", "_", request.stage)
        stamp = record["started_at"].replace(":", "").replace("+", "_")
        path = self.log_dir / f"{stamp}-{stage}-{self._log_index:03d}.json"
        path.write_text(
            json.dumps(record, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        record["log_path"] = str(path)

    def generate(self, request: ModelRequest) -> str:
        agent = self._agent_for(request)
        command = [
            self.command,
            "run",
            "--agent",
            agent,
            "--model",
            request.model,
            request.prompt,
        ]
        started_at = datetime.now(timezone.utc).isoformat()
        started = time.monotonic()
        result: subprocess.CompletedProcess[str] | None = None
        error: Exception | None = None
        effective_cwd = request.cwd if request.cwd is not None else self.cwd
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                cwd=str(effective_cwd) if effective_cwd is not None else None,
                timeout=self.timeout,
                check=False,
            )
        except FileNotFoundError as exc:
            error = ModelAdapterError(
                f"opencode command not found: {self.command}"
            )
        except subprocess.TimeoutExpired as exc:
            error = ModelAdapterError(
                f"opencode timed out after {self.timeout}s in stage "
                f"{request.stage}"
            )
        except OSError as exc:
            error = ModelAdapterError(f"cannot run opencode: {exc}")
        duration = time.monotonic() - started
        finished_at = datetime.now(timezone.utc).isoformat()
        record = {
            "stage": request.stage,
            "agent": agent,
            "model": request.model,
            "prompt": request.prompt,
            "command": command,
            "started_at": started_at,
            "finished_at": finished_at,
            "duration_seconds": round(duration, 3),
            "exit_code": result.returncode if result is not None else None,
            "cwd": str(effective_cwd) if effective_cwd is not None else None,
            "stdout": result.stdout if result is not None else "",
            "stderr": result.stderr if result is not None else "",
            "error": str(error) if error is not None else None,
        }
        self._write_log(record, request)
        self.calls.append(record)
        if error is not None:
            raise error
        assert result is not None
        if result.returncode != 0:
            if self._is_rate_limit(
                result.returncode, result.stdout, result.stderr
            ):
                raise ModelRateLimitError(
                    f"opencode rate limit in stage {request.stage}"
                )
            detail = (result.stderr or result.stdout).strip()
            raise ModelAdapterError(
                f"opencode failed with exit {result.returncode}"
                + (f": {detail}" if detail else "")
            )
        return self._extract_output(result.stdout)


@dataclass
class DSHAdapter:
    """Run model stages through the DSH headless profile.

    One ``dsh --profile headless "<task>"`` invocation per model stage.  The
    headless profile mounts no Host, HTTP server, Web runtime, or browser
    plugin, and no web tool bundle, so web tools are unavailable by default;
    the sandbox policy confines writes to the working directory (for the
    blind pass that is the temporary folder outside the project).

    The model always comes from ``ModelRequest.model`` (the command line).
    It is passed per call through ``DSH_HEADLESS_MODEL`` /
    ``DSH_HEADLESS_PROVIDER``, which the headless profile's
    ``agent-default-model`` entry reads from the environment: the model is
    supplied per call and is never stored in the profile.  Every call is
    logged with its prompt, output, timestamps and exit status.
    """

    command: str = "dsh"
    profile: str = "headless"
    log_dir: Path | None = None
    cwd: Path | None = None
    timeout: float | None = None
    calls: list[dict[str, Any]] = field(default_factory=list)
    _log_index: int = 0

    @staticmethod
    def _is_rate_limit(returncode: int, stdout: str, stderr: str) -> bool:
        if returncode == 0:
            return False
        output = (stdout + "\n" + stderr).lower()
        return any(marker in output for marker in RATE_LIMIT_MARKERS)

    @staticmethod
    def _extract_output(stdout: str) -> str:
        """Return the raw model output.

        Fenced-block extraction belongs to the runner so every model
        response is parsed by the same rule: only the last fenced yaml
        block is read, and output without one is retried instead of
        guessed.
        """
        return stdout.strip()

    def _agent_for(self, request: ModelRequest) -> str:
        agent = request.context.get("agent")
        if isinstance(agent, str) and agent.strip():
            return agent.strip()
        return AGENT_BY_STAGE.get(request.stage, request.stage)

    def _write_log(self, record: dict[str, Any], request: ModelRequest) -> None:
        if self.log_dir is None:
            return
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self._log_index += 1
        stage = re.sub(r"[^A-Za-z0-9_.-]", "_", request.stage)
        stamp = record["started_at"].replace(":", "").replace("+", "_")
        path = self.log_dir / f"{stamp}-{stage}-{self._log_index:03d}.json"
        path.write_text(
            json.dumps(record, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        record["log_path"] = str(path)

    def generate(self, request: ModelRequest) -> str:
        agent = self._agent_for(request)
        provider, _, _model = request.model.partition("/")
        env = dict(os.environ)
        env["DSH_HEADLESS_MODEL"] = request.model
        env["DSH_HEADLESS_PROVIDER"] = provider or "headless"
        command = [
            self.command,
            "--profile",
            self.profile,
            request.prompt,
        ]
        started_at = datetime.now(timezone.utc).isoformat()
        started = time.monotonic()
        result: subprocess.CompletedProcess[str] | None = None
        error: Exception | None = None
        effective_cwd = request.cwd if request.cwd is not None else self.cwd
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                cwd=str(effective_cwd) if effective_cwd is not None else None,
                env=env,
                timeout=self.timeout,
                check=False,
            )
        except FileNotFoundError as exc:
            error = ModelAdapterError(f"dsh command not found: {self.command}")
        except subprocess.TimeoutExpired as exc:
            error = ModelAdapterError(
                f"dsh timed out after {self.timeout}s in stage {request.stage}"
            )
        except OSError as exc:
            error = ModelAdapterError(f"cannot run dsh: {exc}")
        duration = time.monotonic() - started
        finished_at = datetime.now(timezone.utc).isoformat()
        record = {
            "stage": request.stage,
            "agent": agent,
            "model": request.model,
            "provider": provider or "headless",
            "prompt": request.prompt,
            "command": command,
            "started_at": started_at,
            "finished_at": finished_at,
            "duration_seconds": round(duration, 3),
            "exit_code": result.returncode if result is not None else None,
            "cwd": str(effective_cwd) if effective_cwd is not None else None,
            "stdout": result.stdout if result is not None else "",
            "stderr": result.stderr if result is not None else "",
            "error": str(error) if error is not None else None,
        }
        self._write_log(record, request)
        self.calls.append(record)
        if error is not None:
            raise error
        assert result is not None
        if result.returncode != 0:
            if self._is_rate_limit(
                result.returncode, result.stdout, result.stderr
            ):
                raise ModelRateLimitError(
                    f"dsh rate limit in stage {request.stage}"
                )
            detail = (result.stderr or result.stdout).strip()
            raise ModelAdapterError(
                f"dsh failed with exit {result.returncode}"
                + (f": {detail}" if detail else "")
            )
        return self._extract_output(result.stdout)
