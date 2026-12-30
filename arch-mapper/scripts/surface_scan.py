#!/usr/bin/env python3
"""Collect security-relevant surface facts from a source tree.

Usage:
    python scripts/surface_scan.py <target_dir> [--workspace runs/<name>] \\
        [--out runs/<name>/facts/surface.json] [--exclude GLOB ...]
    python scripts/surface_scan.py --target <target_dir> [--workspace ...]

By default the scan is written to <workspace>/facts/surface.json, where
<workspace> is runs/<target folder name> unless --workspace is given.

Python sources are inspected with :mod:`ast`; JavaScript/TypeScript,
Dockerfiles, Compose/YAML and shell files are inspected with regular
expressions.  The local analyzers (semgrep, bandit and gitleaks) are required;
if one is missing the scanner exits with an instruction to run ``make setup``.
The scanner never accesses the network and does not call an LLM.
"""

from __future__ import annotations

import argparse
import ast
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

import yaml

CATEGORIES = (
    "http_route",
    "websocket",
    "ui_input",
    "cli_entry",
    "tool_registration",
    "tool_invocation",
    "llm_client",
    "agent_executor",
    "memory_store",
    "subprocess_exec",
    "code_eval",
    "sql_query",
    "file_open_dynamic",
    "outbound_http",
    "deserialization",
    "template_render",
    "env_var_read",
    "secret_candidate",
    "port_binding",
    "plugin_or_dynamic_import",
    "html_unsafe_render",
    "build_dependency_install",
    "container_entrypoint",
    "container_healthcheck",
)

REQUIRED_TOOLS = ("bandit", "gitleaks", "semgrep")

# Lower index means the category is a more specific description of a finding.
CATEGORY_SPECIFICITY = {
    category: index
    for index, category in enumerate(
        (
            "secret_candidate",
            "html_unsafe_render",
            "sql_query",
            "code_eval",
            "deserialization",
            "tool_invocation",
            "subprocess_exec",
            "llm_client",
            "agent_executor",
            "memory_store",
            "ui_input",
            "file_open_dynamic",
            "template_render",
            "outbound_http",
            "websocket",
            "http_route",
            "tool_registration",
            "plugin_or_dynamic_import",
            "env_var_read",
            "port_binding",
            "cli_entry",
            "build_dependency_install",
            "container_entrypoint",
            "container_healthcheck",
        )
    )
}
RELATED_CATEGORIES = (
    frozenset({"template_render", "html_unsafe_render"}),
    frozenset({"llm_client", "outbound_http"}),
    frozenset({"env_var_read", "secret_candidate"}),
    frozenset({"subprocess_exec", "code_eval"}),
    frozenset({"http_route", "websocket"}),
)
TOOL_PRIORITY = {
    "python_ast": 0,
    "regex": 1,
    "semgrep": 2,
    "bandit": 3,
    "gitleaks": 4,
}

SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".tox",
    ".nox",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".eggs",
    "__pycache__",
    "node_modules",
    "venv",
    ".venv",
    "virtualenv",
    "env",
    "site-packages",
    "dist",
    "build",
}

PYTHON_SUFFIXES = {".py", ".pyw", ".pyi"}
JS_SUFFIXES = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte"}
SHELL_SUFFIXES = {".sh", ".bash", ".zsh", ".fish"}
YAML_SUFFIXES = {".yaml", ".yml"}
CONFIG_SUFFIXES = {".toml", ".ini", ".cfg", ".conf", ".properties"}
SOURCE_LANGUAGE_SUFFIXES = {
    ".py": "python",
    ".pyw": "python",
    ".pyi": "python",
    ".js": "js",
    ".jsx": "js",
    ".mjs": "js",
    ".cjs": "js",
    ".ts": "ts",
    ".mts": "ts",
    ".cts": "ts",
    ".tsx": "tsx",
    ".go": "go",
    ".java": "java",
    ".rb": "rb",
    ".php": "php",
    ".rs": "rs",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".hpp": "cpp",
    ".hh": "cpp",
    ".hxx": "cpp",
    ".cs": "cs",
}

SNIPPET_LIMIT = 200


@dataclass(frozen=True)
class Item:
    category: str
    file: str
    start: int
    end: int
    snippet: str
    tool: str
    tools: tuple[str, ...] = ()
    pinned: bool | None = None
    safe_variant: bool | None = None

    def as_dict(self, item_id: str) -> dict:
        data = {
            "id": item_id,
            "category": self.category,
            "file": self.file,
            "lines": [self.start, self.end],
            "snippet": self.snippet,
            "tool": self.tool,
            "tools": list(self.tools or (self.tool,)),
        }
        if self.pinned is not None:
            data["pinned"] = self.pinned
        if self.safe_variant is not None:
            data["safe_variant"] = self.safe_variant
        return data


def _clip(text: str) -> str:
    text = " ".join(text.strip().split())
    return text[:SNIPPET_LIMIT]


def _snippet(lines: Sequence[str], start: int, end: int) -> str:
    if not lines:
        return ""
    start = max(1, start)
    end = min(len(lines), max(start, end))
    for number in range(start, end + 1):
        candidate = lines[number - 1].strip()
        if candidate:
            return _clip(candidate)
    return ""


def _source_language(rel: str) -> str | None:
    return SOURCE_LANGUAGE_SUFFIXES.get(Path(rel).suffix.lower())


def _source_language_counts(
    file_list: Sequence[tuple[str, Path]],
) -> dict[str, int]:
    counts: dict[str, int] = {}
    for rel, _path in file_list:
        language = _source_language(rel)
        if language is None:
            continue
        counts[language] = counts.get(language, 0) + 1
    return {language: counts[language] for language in sorted(counts)}


def _kind(rel: str) -> str:
    name = Path(rel).name.lower()
    suffix = Path(rel).suffix.lower()
    if suffix in PYTHON_SUFFIXES:
        return "python"
    if suffix in JS_SUFFIXES:
        return "js"
    if suffix in SHELL_SUFFIXES:
        return "shell"
    if suffix in YAML_SUFFIXES:
        return "yaml"
    if suffix in CONFIG_SUFFIXES:
        return "config"
    if name == "dockerfile" or name.startswith("dockerfile.") or suffix == ".dockerfile":
        return "docker"
    if name == ".env" or name.startswith(".env."):
        return "env"
    return "other"


def _is_excluded(rel: str, patterns: Sequence[str]) -> bool:
    posix = rel.replace(os.sep, "/")
    name = posix.rsplit("/", 1)[-1]
    for pattern in patterns:
        normalized = pattern.replace(os.sep, "/")
        if fnmatch.fnmatchcase(posix, normalized) or fnmatch.fnmatchcase(name, normalized):
            return True
        if normalized.endswith("/") and posix.startswith(normalized):
            return True
    return False


def _is_binary(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            chunk = handle.read(8192)
    except OSError:
        return True
    return b"\x00" in chunk


def _read_lines(path: Path) -> list[str] | None:
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if b"\x00" in data[:8192]:
        return None
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("utf-8", errors="replace")
    return text.splitlines()


def _iter_files(target: Path, excludes: Sequence[str]) -> Iterator[tuple[str, Path]]:
    for root, dirs, files in os.walk(target):
        root_path = Path(root)
        kept_dirs = []
        for directory in sorted(dirs):
            full = root_path / directory
            try:
                rel = full.relative_to(target).as_posix()
            except ValueError:
                continue
            if directory in SKIP_DIRS or directory.endswith(".egg-info"):
                continue
            if _is_excluded(rel, excludes):
                continue
            kept_dirs.append(directory)
        dirs[:] = kept_dirs
        for name in sorted(files):
            path = root_path / name
            try:
                rel = path.relative_to(target).as_posix()
            except ValueError:
                continue
            if _is_excluded(rel, excludes):
                continue
            if not path.is_file() or _is_binary(path):
                continue
            yield rel, path


def _resolve_external_path(raw: str, target: Path) -> str | None:
    target = target.resolve()
    path = Path(raw)
    candidates: list[Path] = []
    if path.is_absolute():
        candidates.append(path)
    else:
        candidates.extend((target / path, Path.cwd() / path, target.parent / path))
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
            relative = resolved.relative_to(target)
        except (OSError, ValueError):
            continue
        if resolved.is_file():
            return relative.as_posix()
    return None


ROUTE_METHODS = {
    "route",
    "get",
    "post",
    "put",
    "patch",
    "delete",
    "options",
    "head",
}
WEBSOCKET_NAMES = {"websocket", "websocket_route", "ws"}
TOOL_NAMES = {
    "Tool",
    "StructuredTool",
    "BaseTool",
    "FunctionTool",
    "ToolSpec",
}
LLM_MARKERS = (
    "openai",
    "litellm",
    "langchain",
    "anthropic",
    "ollama",
    "cohere",
    "mistral",
    "gemini",
    "vertexai",
    "bedrock",
    "huggingface",
    "transformers",
    "vllm",
    "groq",
)
LLM_CLIENT_NAMES = {
    "ChatLiteLLM",
    "LiteLLM",
    "ChatOpenAI",
    "OpenAI",
    "AzureOpenAI",
    "AzureChatOpenAI",
    "ChatAnthropic",
    "Anthropic",
    "ChatOllama",
    "Ollama",
    "ChatCohere",
    "ChatMistralAI",
    "ChatGoogleGenerativeAI",
    "ChatHuggingFace",
    "HuggingFaceEndpoint",
    "HuggingFaceHub",
}
AGENT_NAMES = {
    "AgentExecutor",
    "create_react_agent",
    "create_openai_tools_agent",
    "create_tool_calling_agent",
    "create_structured_chat_agent",
    "create_json_chat_agent",
    "create_csv_agent",
    "create_pandas_dataframe_agent",
    "create_sql_agent",
    "create_python_agent",
    "initialize_agent",
    "StateGraph",
    "CompiledGraph",
    "CompiledStateGraph",
}
MEMORY_NAMES = {
    "ConversationBufferMemory",
    "ConversationSummaryMemory",
    "ConversationSummaryBufferMemory",
    "ConversationKGMemory",
    "ConversationEntityMemory",
    "ConversationTokenBufferMemory",
    "EntityMemory",
    "BufferMemory",
}
VECTOR_STORE_NAMES = {
    "FAISS",
    "Chroma",
    "Pinecone",
    "Qdrant",
    "Weaviate",
    "Milvus",
    "PGVector",
    "RedisVectorStore",
    "AzureSearch",
    "ElasticVectorSearch",
    "DocArrayInMemorySearch",
    "DeepLake",
    "Annoy",
    "ScaNN",
}
UI_WIDGET_NAMES = {
    "chat_input",
    "text_input",
    "text_area",
    "file_uploader",
}
GRADIO_WIDGET_NAMES = {
    "Interface",
    "Blocks",
    "Textbox",
    "TextArea",
    "File",
    "Files",
    "Image",
    "Audio",
    "Video",
    "Chatbot",
    "UploadButton",
}
SECRET_NAME_RE = re.compile(
    r"(?:password|passwd|pwd|secret|api[_-]?key|apikey|access[_-]?key|"
    r"private[_-]?key|auth[_-]?token|token|credential)",
    re.IGNORECASE,
)
SQL_WORD_RE = re.compile(r"\b(?:select|insert|update|delete|replace|merge|with)\b", re.IGNORECASE)
PLACEHOLDER_VALUES = {
    "",
    "-",
    "...",
    "***",
    "changeme",
    "change_me",
    "example",
    "false",
    "nil",
    "none",
    "null",
    "password",
    "secret",
    "todo",
    "true",
    "undefined",
}


def _dotted(node: ast.AST | None) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _dotted(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    if isinstance(node, ast.Call):
        return _dotted(node.func)
    return ""


def _build_aliases(tree: ast.AST) -> dict[str, str]:
    aliases: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    aliases[alias.asname] = alias.name
                else:
                    top = alias.name.split(".", 1)[0]
                    aliases[top] = top
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            for alias in node.names:
                target = f"{module}.{alias.name}" if module else alias.name
                aliases[alias.asname or alias.name] = target
    return aliases


def _name(node: ast.AST | None, aliases: dict[str, str]) -> str:
    raw = _dotted(node)
    if not raw:
        return ""
    head, dot, rest = raw.partition(".")
    if head in aliases:
        raw = aliases[head] + (dot + rest if dot else "")
    return raw


def _is_literal_path(node: ast.AST | None) -> bool:
    return isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes))


def _contains_sql(text: str) -> bool:
    return bool(SQL_WORD_RE.search(text))


def _constant_text(node: ast.AST | None) -> str:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(
            value.value
            for value in node.values
            if isinstance(value, ast.Constant) and isinstance(value.value, str)
        )
    return ""


def _dynamic_query(node: ast.AST | None) -> bool:
    if isinstance(node, ast.JoinedStr):
        return _contains_sql(_constant_text(node))
    if isinstance(node, ast.BinOp):
        if isinstance(node.op, (ast.Add, ast.Mod)):
            return _contains_sql(_constant_text(node.left))
        return False
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        if node.func.attr == "format":
            return _contains_sql(_constant_text(node.func.value))
    return False


def _safe_deserialization(node: ast.Call, name: str) -> bool:
    if name in {"yaml.safe_load", "yaml.safe_load_all"}:
        return True
    if name not in {"yaml.load", "yaml.load_all"}:
        return False
    for keyword in node.keywords:
        if keyword.arg == "Loader" and _dotted(keyword.value).endswith("SafeLoader"):
            return True
    if len(node.args) > 1 and _dotted(node.args[1]).endswith("SafeLoader"):
        return True
    return False


def _llm_category(name: str, last: str) -> str | None:
    lower = name.lower()
    last_lower = last.lower()
    receiver = name.rsplit(".", 1)[0].lower() if "." in name else ""

    if any(token in last_lower for token in ("callback", "handler", "helper")):
        return None
    if last in MEMORY_NAMES or last_lower.endswith(
        ("memory", "chatmessagehistory", "vectorestore", "vectorstore")
    ):
        return "memory_store"
    if (
        last in VECTOR_STORE_NAMES
        or receiver.rsplit(".", 1)[-1] in {value.lower() for value in VECTOR_STORE_NAMES}
    ):
        return "memory_store"
    if last in AGENT_NAMES or last_lower.endswith(("agent", "agentexecutor")):
        return "agent_executor"
    if last_lower in {"run", "invoke", "ainvoke", "arun", "stream", "astream"}:
        if any(token in receiver for token in ("agent", "executor", "chain", "graph")):
            return "agent_executor"
    if last_lower in {"executor", "agent", "agent_executor"}:
        return "agent_executor"
    if last in LLM_CLIENT_NAMES or last_lower.endswith(("chatlitellm", "chatopenai")):
        return "llm_client"
    if lower.startswith(("litellm.", "ollama.")) and last_lower in {
        "completion",
        "acompletion",
        "chat",
        "generate",
        "embed",
        "embeddings",
    }:
        return "llm_client"
    if last_lower in {
        "create",
        "chat",
        "complete",
        "completion",
        "completions",
        "generate",
        "agenerate",
        "predict",
    } and any(token in receiver for token in ("llm", "model", "client", "chat")):
        return "llm_client"
    if any(marker in lower for marker in LLM_MARKERS):
        if last_lower in {
            "create",
            "chat",
            "complete",
            "completion",
            "completions",
            "invoke",
            "ainvoke",
            "stream",
            "astream",
            "generate",
            "agenerate",
        }:
            if "agent" in receiver or "executor" in receiver or "chain" in receiver:
                return "agent_executor"
            return "llm_client"
    return None


def _ui_input(name: str, last: str) -> bool:
    lower = name.lower()
    if last in UI_WIDGET_NAMES and lower.startswith(("st.", "streamlit.")):
        return True
    if last in GRADIO_WIDGET_NAMES and lower.startswith(("gr.", "gradio.")):
        return True
    if "gradio.inputs." in lower:
        return True
    return False


def _tool_invocation(name: str, last: str, tool_functions: set[str]) -> bool:
    if name in tool_functions or last in tool_functions:
        return True
    receiver = name.rsplit(".", 1)[0].lower() if "." in name else ""
    if last in {"run", "invoke", "ainvoke", "arun", "_run", "_arun"}:
        if "tool" in receiver or receiver in {value.lower() for value in tool_functions}:
            return True
    return last in TOOL_NAMES


def _pinned_dependencies(line: str) -> bool:
    lower = line.lower()
    if "npm" in lower or "yarn" in lower:
        if "npm ci" in lower or "yarn install --frozen-lockfile" in lower:
            return True
        return bool(re.search(r"(?:^|\s)@?[\w.-]+@\d[\w.\-+]*", line))
    if "apt" in lower:
        return bool(re.search(r"(?:^|\s)[\w.+-]+=\S+", line))
    if "pip" in lower or "poetry" in lower:
        return "==" in line or bool(re.search(r"(?:^|\s)[\w.-]+==?[\w.\-+]+", line))
    return False


def _secret_name(name: str) -> bool:
    if not name:
        return False
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()
    tokens = [token for token in re.split(r"[^a-z0-9]+", spaced) if token]
    if any(
        token in {
            "password",
            "passwd",
            "pwd",
            "secret",
            "token",
            "apikey",
            "credential",
            "credentials",
        }
        for token in tokens
    ):
        return True
    return bool(SECRET_NAME_RE.search(name))


def _placeholder(value: str) -> bool:
    stripped = value.strip().strip("'\"")
    lower = stripped.lower()
    if lower in PLACEHOLDER_VALUES or len(stripped) < 4:
        return True
    if stripped.startswith(("<", "${", "{{", "%(", "os.", "process.", "env.")):
        return True
    if re.fullmatch(r"[A-Z][A-Z0-9_]+", stripped):
        return True
    if set(stripped) <= {"x", "X", "*", "."}:
        return True
    return False


def _call_category(node: ast.Call, name: str) -> str | None:
    lower = name.lower()
    last = name.rsplit(".", 1)[-1]
    last_lower = last.lower()

    if (
        lower.startswith("subprocess.")
        or lower.startswith("asyncio.subprocess.")
        or lower.startswith("commands.")
        or lower.startswith("child_process.")
        or name in {"os.system", "os.popen"}
        or (lower.startswith("os.spawn") or lower.startswith("os.exec"))
    ):
        return "subprocess_exec"
    if name in {"eval", "exec", "builtins.eval", "builtins.exec"}:
        return "code_eval"
    if (
        lower.startswith("pickle.")
        or lower.startswith("marshal.")
        or lower.startswith("dill.")
        or lower.startswith("jsonpickle.")
        or lower.startswith("torch.load")
        or lower.startswith("joblib.load")
        or name in {
            "yaml.load",
            "yaml.load_all",
            "yaml.unsafe_load",
            "yaml.safe_load",
            "yaml.safe_load_all",
        }
    ):
        return "deserialization"
    if last in {"execute", "executemany", "executescript", "query", "raw"}:
        if node.args and _dynamic_query(node.args[0]):
            return "sql_query"
    if name in {"importlib.import_module", "importlib.__import__", "__import__"}:
        return "plugin_or_dynamic_import"
    if lower.startswith("importlib.util.") or lower.startswith("runpy.run_path"):
        return "plugin_or_dynamic_import"
    if last_lower in {"bind", "listen"} and (
        lower.startswith("socket.") or "socket" in lower
    ):
        return "port_binding"
    if last in {"run", "run_app", "serve"}:
        kwargs = {keyword.arg for keyword in node.keywords if keyword.arg}
        receiver = name.rsplit(".", 1)[0].lower()
        if kwargs & {"port", "host"}:
            return "port_binding"
        if name in {"uvicorn.run", "waitress.serve", "flask.run"}:
            return "port_binding"
        if receiver in {"app", "application", "server"} or receiver.endswith(".app"):
            return "port_binding"
    if last in {"HTTPServer", "ThreadingHTTPServer", "make_server", "serve_forever"}:
        return "port_binding"
    if name in {"open", "io.open", "builtins.open", "os.open"}:
        if node.args and not _is_literal_path(node.args[0]):
            return "file_open_dynamic"
    if last in {"open", "read_text", "read_bytes"} and isinstance(node.func, ast.Attribute):
        receiver = node.func.value
        if isinstance(receiver, ast.Call):
            inner = _name(receiver.func, {})
            if inner.endswith("Path") and receiver.args and not _is_literal_path(receiver.args[0]):
                return "file_open_dynamic"
    if name in {"os.getenv", "environ.get"} or name.startswith("os.environ."):
        return "env_var_read"
    if last in {"Markup", "mark_safe"} or name in {
        "markupsafe.Markup",
        "flask.Markup",
        "django.utils.safestring.mark_safe",
    }:
        return "html_unsafe_render"
    for keyword in node.keywords:
        if keyword.arg == "unsafe_allow_html" and isinstance(keyword.value, ast.Constant):
            if keyword.value.value is True:
                return "html_unsafe_render"
    if last in TOOL_NAMES or last in {
        "register_tool",
        "register_function",
        "register_tools",
        "register_functions",
        "add_tool",
        "add_tools",
    }:
        return "tool_registration"
    if last == "from_function":
        receiver = name.rsplit(".", 1)[0]
        if receiver.rsplit(".", 1)[-1] in TOOL_NAMES:
            return "tool_registration"
    if last == "append" and name.rsplit(".", 1)[0].lower().endswith("tools"):
        return "tool_registration"
    if last in {"add_url_rule", "add_api_route", "add_route", "route"}:
        return "http_route"
    if last in {"websocket", "websocket_route", "add_websocket_route"} or (
        "websocket" in lower and last in {"route", "add"}
    ):
        return "websocket"
    if _ui_input(name, last):
        return "ui_input"
    if lower.startswith("django.urls.") and last in {"path", "re_path", "url"}:
        return "http_route"
    if last in {"render_template", "render_template_string", "TemplateResponse"}:
        return "template_render"
    if last in {"Template"} or name in {"jinja2.Template", "flask.render_template"}:
        return "template_render"
    if last in {"render", "from_string", "get_template"}:
        receiver = name.rsplit(".", 1)[0].lower()
        if any(token in receiver for token in ("template", "jinja", "tpl")):
            return "template_render"
    if (
        lower.startswith("requests.")
        or lower.startswith("httpx.")
        or lower.startswith("urllib.request.")
        or lower.startswith("urllib3.")
        or lower.startswith("aiohttp.")
        or lower.startswith("http.client.")
        or last == "urlopen"
    ):
        return "outbound_http"
    llm_category = _llm_category(name, last)
    if llm_category:
        return llm_category
    if lower.startswith("argparse.") and last in {"ArgumentParser", "OptionParser"}:
        return "cli_entry"
    if lower.startswith(("click.", "typer.")) and last in {
        "command",
        "group",
        "Typer",
    }:
        return "cli_entry"
    return None


class PythonAnalyzer:
    def __init__(self, rel: str, lines: Sequence[str], tree: ast.AST) -> None:
        self.rel = rel
        self.lines = lines
        self.tree = tree
        self.aliases = _build_aliases(tree)
        self.tool_functions = self._collect_tool_functions()
        self.decorator_calls = self._collect_decorator_calls()
        self.items: list[Item] = []

    def _collect_decorator_calls(self) -> set[int]:
        calls: set[int] = set()
        for node in ast.walk(self.tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                for decorator in node.decorator_list:
                    if isinstance(decorator, ast.Call):
                        calls.add(id(decorator))
        return calls

    def _collect_tool_functions(self) -> set[str]:
        names: set[str] = set()
        for node in ast.walk(self.tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for decorator in node.decorator_list:
                    target = decorator.func if isinstance(decorator, ast.Call) else decorator
                    name = _name(target, self.aliases)
                    last = name.rsplit(".", 1)[-1]
                    if last in {"tool", "register_tool", "function_tool"}:
                        names.add(node.name)
            elif isinstance(node, ast.Call):
                name = _name(node.func, self.aliases)
                last = name.rsplit(".", 1)[-1]
                lower = name.lower()
                is_tool_factory = last in TOOL_NAMES or last in {
                    "register_tool",
                    "register_function",
                    "add_tool",
                }
                if not is_tool_factory and last == "from_function":
                    is_tool_factory = "tool" in lower.rsplit(".", 1)[0].lower()
                if is_tool_factory:
                    for keyword in node.keywords:
                        if keyword.arg in {"func", "function", "callable"}:
                            value = _name(keyword.value, self.aliases)
                            if value:
                                names.add(value)
                                names.add(value.rsplit(".", 1)[-1])
                    if last == "from_function" and node.args:
                        value = _name(node.args[0], self.aliases)
                        if value:
                            names.add(value)
                            names.add(value.rsplit(".", 1)[-1])
        return names

    def add(
        self,
        category: str,
        start: int,
        end: int,
        *,
        pinned: bool | None = None,
        safe_variant: bool | None = None,
    ) -> None:
        snippet = _snippet(self.lines, start, end)
        if snippet:
            self.items.append(
                Item(
                    category,
                    self.rel,
                    start,
                    max(start, end),
                    snippet,
                    "python_ast",
                    pinned=pinned,
                    safe_variant=safe_variant,
                )
            )

    def run(self) -> list[Item]:
        for node in ast.walk(self.tree):
            self._visit(node)
        return self.items

    def _visit(self, node: ast.AST) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            self._decorators(node)
        elif isinstance(node, ast.Call):
            if id(node) in self.decorator_calls:
                return
            name = _name(node.func, self.aliases)
            last = name.rsplit(".", 1)[-1]
            categories: list[str] = []
            category = _call_category(node, name)
            if category:
                categories.append(category)
            if _tool_invocation(name, last, self.tool_functions):
                if "tool_invocation" not in categories:
                    categories.append("tool_invocation")
            if category in {"http_route", "websocket"} and "ui_input" not in categories:
                categories.append("ui_input")
            for item_category in categories:
                safe_variant = None
                if item_category == "deserialization":
                    safe_variant = _safe_deserialization(node, name)
                self.add(
                    item_category,
                    node.lineno,
                    getattr(node, "end_lineno", node.lineno),
                    safe_variant=safe_variant,
                )
        elif isinstance(node, ast.Subscript):
            base = _name(node.value, self.aliases)
            if base in {"os.environ", "environ"}:
                self.add("env_var_read", node.lineno, getattr(node, "end_lineno", node.lineno))
        elif isinstance(node, ast.If):
            self._main_guard(node)
        elif isinstance(node, ast.Assign):
            self._assignment(node, node.value)
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            self._assignment(node, node.value)
        elif isinstance(node, ast.Dict):
            self._secret_dict(node)
        elif isinstance(node, ast.keyword):
            self._secret_keyword(node)

    def _decorators(self, node: ast.AST) -> None:
        for decorator in getattr(node, "decorator_list", []):
            target = decorator.func if isinstance(decorator, ast.Call) else decorator
            name = _name(target, self.aliases)
            lower = name.lower()
            last = name.rsplit(".", 1)[-1]
            receiver = name.rsplit(".", 1)[0].lower() if "." in name else ""
            start = getattr(decorator, "lineno", getattr(node, "lineno", 1))
            end = getattr(node, "end_lineno", getattr(node, "lineno", start))
            if last in ROUTE_METHODS or last in WEBSOCKET_NAMES:
                if (
                    last in WEBSOCKET_NAMES
                    or "websocket" in lower
                    or receiver in {"sock", "ws", "websocket"}
                ):
                    self.add("websocket", start, end)
                else:
                    self.add("http_route", start, end)
                self.add("ui_input", start, end)
            elif last == "on_message" and (
                "chainlit" in lower or receiver in {"cl", "chainlit"}
            ):
                self.add("ui_input", start, end)
            elif last in {"tool", "register_tool", "function_tool"} or "register_tool" in lower:
                self.add("tool_registration", start, end)
            elif last in {"command", "group"} and lower.startswith(("click.", "typer.")):
                self.add("cli_entry", start, end)

    def _main_guard(self, node: ast.If) -> None:
        test = node.test
        if not isinstance(test, ast.Compare) or len(test.comparators) != 1:
            return
        left = test.left
        right = test.comparators[0]
        if (
            isinstance(left, ast.Name)
            and left.id == "__name__"
            and isinstance(right, ast.Constant)
            and right.value == "__main__"
        ):
            self.add("cli_entry", node.lineno, getattr(node, "end_lineno", node.lineno))

    def _assignment(self, node: ast.AST, value: ast.AST | None) -> None:
        if not isinstance(value, ast.Constant) or not isinstance(value.value, (str, bytes)):
            return
        raw = value.value.decode("utf-8", errors="replace") if isinstance(value.value, bytes) else value.value
        if _placeholder(raw):
            return
        names: list[str] = []
        for target in getattr(node, "targets", [getattr(node, "target", None)]):
            if isinstance(target, ast.Name):
                names.append(target.id)
            elif isinstance(target, ast.Attribute):
                names.append(target.attr)
        if any(_secret_name(name) for name in names):
            self.add("secret_candidate", node.lineno, getattr(node, "end_lineno", node.lineno))

    def _secret_dict(self, node: ast.Dict) -> None:
        for key, value in zip(node.keys, node.values):
            if not isinstance(key, ast.Constant) or not isinstance(key.value, str):
                continue
            if not isinstance(value, ast.Constant) or not isinstance(value.value, str):
                continue
            if _secret_name(key.value) and not _placeholder(value.value):
                self.add("secret_candidate", node.lineno, getattr(node, "end_lineno", node.lineno))
                return

    def _secret_keyword(self, node: ast.keyword) -> None:
        if not node.arg or not _secret_name(node.arg):
            return
        if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            if not _placeholder(node.value.value):
                self.add(
                    "secret_candidate",
                    node.value.lineno,
                    getattr(node.value, "end_lineno", node.value.lineno),
                )


REGEX_RULES: tuple[tuple[str, re.Pattern[str], set[str]], ...] = (
    (
        "http_route",
        re.compile(
            r"\b(?:app|router|server|api|fastify|route)\s*\.\s*"
            r"(?:get|post|put|patch|delete|options|head|all|route)\s*\(",
            re.IGNORECASE,
        ),
        {"js"},
    ),
    (
        "http_route",
        re.compile(r"@(?:Get|Post|Put|Patch|Delete|Options|Head|All|Route)\s*\("),
        {"js"},
    ),
    (
        "http_route",
        re.compile(r"^\s*(?:-\s*)?(?:path|route|url)\s*:\s*[\"']?/", re.IGNORECASE),
        {"yaml"},
    ),
    (
        "websocket",
        re.compile(
            r"(?:\b(?:new\s+)?WebSocket(?:Server)?\s*\(|"
            r"\b(?:socket\.io|ws://|wss://|WebSocketRoute|websocket_route)\b|"
            r"\bio\.on\s*\(\s*['\"]connection)",
            re.IGNORECASE,
        ),
        {"js", "yaml", "shell"},
    ),
    (
        "cli_entry",
        re.compile(r"^#!.*\b(?:python|node|bash|sh|zsh)\b", re.IGNORECASE),
        {"js", "shell"},
    ),
    (
        "container_entrypoint",
        re.compile(r"^\s*(?:ENTRYPOINT|CMD)\b", re.IGNORECASE),
        {"docker"},
    ),
    (
        "container_healthcheck",
        re.compile(r"^\s*HEALTHCHECK\b", re.IGNORECASE),
        {"docker"},
    ),
    (
        "tool_registration",
        re.compile(
            r"\b(?:new\s+)?(?:Tool|StructuredTool|DynamicTool|FunctionTool|ToolSpec)"
            r"\s*\(|\b(?:registerTool|registerFunction|addTool|addTools)\s*\("
        ),
        {"js"},
    ),
    (
        "llm_client",
        re.compile(
            r"\b(?:openai|anthropic|litellm|ollama|langchain)\b.*"
            r"\.(?:create|chat|completions?|invoke|generate|stream)\s*\(",
            re.IGNORECASE,
        ),
        {"js"},
    ),
    (
        "llm_client",
        re.compile(
            r"\bnew\s+(?:OpenAI|Anthropic|ChatOpenAI|Ollama|ChatOllama)\s*\(",
            re.IGNORECASE,
        ),
        {"js"},
    ),
    (
        "agent_executor",
        re.compile(
            r"\b(?:AgentExecutor|create_react_agent|initialize_agent|"
            r"create_openai_tools_agent|create_tool_calling_agent|"
            r"StateGraph|CompiledGraph)\b",
            re.IGNORECASE,
        ),
        {"js"},
    ),
    (
        "memory_store",
        re.compile(
            r"\b(?:ConversationBufferMemory|ConversationSummary(?:Buffer)?Memory|"
            r"ConversationKGMemory|EntityMemory|BufferMemory|"
            r"[A-Za-z]*ChatMessageHistory|FAISS|Chroma|Pinecone|Qdrant|"
            r"Weaviate|Milvus|PGVector)\b",
            re.IGNORECASE,
        ),
        {"js"},
    ),
    (
        "ui_input",
        re.compile(
            r"\b(?:st\.(?:chat_input|text_input|text_area|file_uploader)|"
            r"gr\.(?:Interface|Blocks|Textbox|TextArea|File|Files|UploadButton|"
            r"Chatbot)|gradio\.inputs\.\w+)\s*\(",
            re.IGNORECASE,
        ),
        {"js"},
    ),
    (
        "tool_invocation",
        re.compile(
            r"\b[A-Za-z_][A-Za-z0-9_]*\s*(?:\.|\[)?\s*"
            r"(?:run|invoke|ainvoke|arun|_run|_arun)\s*\(",
            re.IGNORECASE,
        ),
        {"js"},
    ),
    (
        "subprocess_exec",
        re.compile(
            r"\b(?:child_process\s*\.\s*\w+|execSync|spawnSync|execFileSync)\s*\("
        ),
        {"js"},
    ),
    (
        "subprocess_exec",
        re.compile(r"\b(?:exec|spawn|execFile)\s*\("),
        {"js"},
    ),
    (
        "code_eval",
        re.compile(r"\beval\s*\(|\bnew\s+Function\s*\(", re.IGNORECASE),
        {"js"},
    ),
    (
        "code_eval",
        re.compile(r"(?:^|[;&|]\s*)eval\b"),
        {"shell"},
    ),
    (
        "deserialization",
        re.compile(
            r"\b(?:pickle|marshal|dill|yaml)\s*\.\s*"
            r"(?:load|loads|unsafe_load|load_all)\s*\(|\bunserialize\s*\(",
            re.IGNORECASE,
        ),
        {"js", "yaml", "shell", "other"},
    ),
    (
        "outbound_http",
        re.compile(
            r"\b(?:requests|httpx|aiohttp)\s*\.\s*"
            r"(?:get|post|put|patch|delete|request|stream|ClientSession|AsyncClient)"
            r"\s*\(",
            re.IGNORECASE,
        ),
        {"js", "yaml", "other"},
    ),
    (
        "outbound_http",
        re.compile(r"\b(?:urllib\.request\.)?urlopen\s*\(", re.IGNORECASE),
        {"js", "yaml", "other"},
    ),
    (
        "outbound_http",
        re.compile(r"\b(?:fetch|axios(?:\.\w+)?)\s*\(", re.IGNORECASE),
        {"js"},
    ),
    (
        "outbound_http",
        re.compile(r"\bhttps?\.(?:request|get)\s*\(", re.IGNORECASE),
        {"js"},
    ),
    (
        "outbound_http",
        re.compile(r"^\s*(?:curl|wget)\s+", re.IGNORECASE),
        {"shell", "docker"},
    ),
    (
        "file_open_dynamic",
        re.compile(r"\b(?:readFile|readFileSync)\s*\(\s*[^'\"\s]", re.IGNORECASE),
        {"js"},
    ),
    (
        "template_render",
        re.compile(
            r"\b(?:render_template|render_template_string|TemplateResponse|"
            r"get_template|from_string)\s*\(",
            re.IGNORECASE,
        ),
        {"js", "yaml", "other"},
    ),
    (
        "template_render",
        re.compile(r"\bres\s*\.\s*render\s*\(", re.IGNORECASE),
        {"js"},
    ),
    (
        "html_unsafe_render",
        re.compile(
            r"\bunsafe_allow_html\s*=\s*True\b|"
            r"\bdangerouslySetInnerHTML\b|"
            r"\.innerHTML\s*=|"
            r"\bdocument\.write\s*\(|"
            r"\|\s*safe\b|"
            r"\bv-html\s*=",
            re.IGNORECASE,
        ),
        {"js", "yaml", "other"},
    ),
    (
        "html_unsafe_render",
        re.compile(r"\b(?:Markup|mark_safe)\s*\(", re.IGNORECASE),
        {"js", "yaml", "other"},
    ),
    (
        "env_var_read",
        re.compile(
            r"\b(?:os\.environ(?:\.get)?|os\.getenv|process\.env|"
            r"import\.meta\.env|Deno\.env)\b",
            re.IGNORECASE,
        ),
        {"js", "yaml", "shell", "docker", "config", "other"},
    ),
    (
        "env_var_read",
        re.compile(r"\$\{?[A-Z_][A-Z0-9_]*\}?"),
        {"yaml", "docker", "shell"},
    ),
    (
        "env_var_read",
        re.compile(r"^\s*(?:ARG|ENV)\s+[A-Z_][A-Z0-9_]*", re.IGNORECASE),
        {"docker"},
    ),
    (
        "plugin_or_dynamic_import",
        re.compile(
            r"\bimport\s*\(\s*[^'\"\s]|\brequire\s*\(\s*[^'\"\s]|"
            r"\b(?:importlib\.import_module|__import__)\s*\(",
            re.IGNORECASE,
        ),
        {"js", "yaml", "other"},
    ),
    (
        "port_binding",
        re.compile(r"^\s*EXPOSE\s+\d+", re.IGNORECASE),
        {"docker"},
    ),
    (
        "port_binding",
        re.compile(r"^\s*-\s*[\"']?\d{2,5}:\d{2,5}"),
        {"yaml"},
    ),
    (
        "port_binding",
        re.compile(r"^\s*(?:port|listen)\s*:\s*[\"']?\d{2,5}", re.IGNORECASE),
        {"yaml", "config"},
    ),
    (
        "port_binding",
        re.compile(r"\.listen\s*\(\s*[\"']?\d{2,5}", re.IGNORECASE),
        {"js"},
    ),
    (
        "port_binding",
        re.compile(r"\bport\s*:\s*[\"']?\d{2,5}", re.IGNORECASE),
        {"js", "yaml"},
    ),
    (
        "port_binding",
        re.compile(r"--port(?:=|\s+)\d{2,5}|\bPORT=\d{2,5}", re.IGNORECASE),
        {"shell", "docker", "config"},
    ),
)

SECRET_LINE_RE = re.compile(
    r"""(?ix)
    (?P<key>[A-Za-z0-9_.-]*(?:password|passwd|pwd|secret|api[_-]?key|apikey|
    access[_-]?key|private[_-]?key|auth[_-]?token|token|credential)[A-Za-z0-9_.-]*)
    \s*[:=]\s*
    (?P<quote>["']?)
    (?P<value>[^\s"'#,;(){}\[\]]{4,})
    (?P=quote)
    """
)

SQL_CALL_RE = re.compile(
    r"\.(?:execute|executemany|executescript|query|raw)\s*\(", re.IGNORECASE
)
SQL_FORMAT_RE = re.compile(r"(?:\$\{|\+\s*[A-Za-z_]|[\"']\s*%\s*(?:\(|[A-Za-z_])|\.format\s*\()")
BUILD_INSTALL_RE = re.compile(
    r"\b(?:pip3?|poetry)\s+(?:install|add)\b|"
    r"\b(?:npm|yarn)\s+(?:install|add|ci)\b|"
    r"\bapt(?:-get)?\s+install\b",
    re.IGNORECASE,
)


def _regex_items(rel: str, lines: Sequence[str], kind: str) -> list[Item]:
    items: list[Item] = []
    seen: set[tuple[str, int]] = set()
    for number, line in enumerate(lines, 1):
        for category, pattern, kinds in REGEX_RULES:
            if kind not in kinds or not pattern.search(line):
                continue
            key = (category, number)
            if key in seen:
                continue
            seen.add(key)
            items.append(Item(category, rel, number, number, _clip(line), "regex"))
        if kind in {"docker", "shell"} and BUILD_INSTALL_RE.search(line):
            if ("build_dependency_install", number) not in seen:
                seen.add(("build_dependency_install", number))
                items.append(
                    Item(
                        "build_dependency_install",
                        rel,
                        number,
                        number,
                        _clip(line),
                        "regex",
                        pinned=_pinned_dependencies(line),
                    )
                )
        if kind in {"js", "yaml", "shell", "docker", "config", "env", "other"}:
            match = SECRET_LINE_RE.search(line)
            if (
                match
                and _secret_name(match.group("key"))
                and not _placeholder(match.group("value"))
                and ("secret_candidate", number) not in seen
            ):
                seen.add(("secret_candidate", number))
                items.append(Item("secret_candidate", rel, number, number, _clip(line), "regex"))
        if (
            SQL_CALL_RE.search(line)
            and SQL_WORD_RE.search(line)
            and SQL_FORMAT_RE.search(line)
            and ("sql_query", number) not in seen
        ):
            seen.add(("sql_query", number))
            items.append(Item("sql_query", rel, number, number, _clip(line), "regex"))
    return items


BANDIT_CATEGORIES = {
    "B102": "code_eval",
    "B104": "port_binding",
    "B105": "secret_candidate",
    "B106": "secret_candidate",
    "B107": "secret_candidate",
    "B301": "deserialization",
    "B302": "deserialization",
    "B307": "code_eval",
    "B308": "html_unsafe_render",
    "B310": "outbound_http",
    "B313": "deserialization",
    "B314": "deserialization",
    "B315": "deserialization",
    "B316": "deserialization",
    "B317": "deserialization",
    "B318": "deserialization",
    "B319": "deserialization",
    "B320": "deserialization",
    "B403": "deserialization",
    "B506": "deserialization",
    "B601": "subprocess_exec",
    "B602": "subprocess_exec",
    "B603": "subprocess_exec",
    "B604": "subprocess_exec",
    "B605": "subprocess_exec",
    "B606": "subprocess_exec",
    "B607": "subprocess_exec",
    "B608": "sql_query",
    "B609": "subprocess_exec",
    "B610": "sql_query",
    "B611": "sql_query",
    "B701": "html_unsafe_render",
    "B702": "template_render",
    "B703": "html_unsafe_render",
}


class MissingToolsError(RuntimeError):
    def __init__(self, missing: Sequence[str]) -> None:
        self.missing = sorted(missing)
        super().__init__(", ".join(self.missing))


class ToolRunError(RuntimeError):
    pass


def _tool_path(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    beside_python = Path(sys.executable).with_name(name)
    if beside_python.is_file() and os.access(beside_python, os.X_OK):
        return str(beside_python)
    repo = Path(__file__).resolve().parent.parent
    if name == "gitleaks":
        bundled = repo / "tools" / "bin" / "gitleaks"
        if bundled.is_file() and os.access(bundled, os.X_OK):
            return str(bundled)
    venv_tool = repo / ".venv" / "bin" / name
    if venv_tool.is_file() and os.access(venv_tool, os.X_OK):
        return str(venv_tool)
    return None


def _tool_version(name: str, executable: str) -> str:
    command = [executable, "version"] if name == "gitleaks" else [executable, "--version"]
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ToolRunError(f"{name}: cannot determine version: {exc}") from exc
    output = (completed.stdout or completed.stderr).strip()
    if completed.returncode != 0 or not output:
        raise ToolRunError(f"{name}: cannot determine version (exit {completed.returncode})")
    version = output.splitlines()[0].strip()
    if name == "bandit" and version.lower().startswith("bandit "):
        version = version[len("bandit "):].strip()
    return version


def _required_tools() -> tuple[dict[str, str], dict[str, str]]:
    paths: dict[str, str] = {}
    missing: list[str] = []
    for name in REQUIRED_TOOLS:
        executable = _tool_path(name)
        if executable:
            paths[name] = executable
        else:
            missing.append(name)
    if missing:
        raise MissingToolsError(missing)
    versions = {name: _tool_version(name, paths[name]) for name in sorted(paths)}
    return paths, versions


def _external_snippet(
    lines_by_rel: dict[str, list[str]],
    rel: str,
    start: int,
    end: int,
    fallback: str,
) -> str:
    snippet = _snippet(lines_by_rel.get(rel, []), start, end)
    return snippet or _clip(fallback)


def _bandit_items(
    payload: object,
    target: Path,
    included: set[str],
    lines_by_rel: dict[str, list[str]],
) -> list[Item]:
    items: list[Item] = []
    if not isinstance(payload, dict):
        return items
    results = payload.get("results")
    if not isinstance(results, list):
        return items
    for result in results:
        if not isinstance(result, dict):
            continue
        category = BANDIT_CATEGORIES.get(str(result.get("test_id", "")))
        if not category:
            continue
        rel = _resolve_external_path(str(result.get("filename", "")), target)
        if rel is None or rel not in included:
            continue
        start = int(result.get("line_number") or 1)
        line_range = result.get("line_range")
        end = start
        if isinstance(line_range, list) and line_range:
            try:
                end = max(start, int(line_range[-1]))
            except (TypeError, ValueError):
                end = start
        snippet = _external_snippet(
            lines_by_rel, rel, start, end, str(result.get("issue_text", ""))
        )
        if snippet:
            items.append(Item(category, rel, start, end, snippet, "bandit"))
    return items


def _semgrep_category(check_id: str, metadata: object) -> str | None:
    if isinstance(metadata, dict):
        category = metadata.get("category")
        if isinstance(category, str) and category in CATEGORIES:
            return category
    lowered = check_id.lower()
    mapping = (
        ("route", "http_route"),
        ("websocket", "websocket"),
        ("tool-invocation", "tool_invocation"),
        ("tool_invocation", "tool_invocation"),
        ("tool", "tool_registration"),
        ("agent", "agent_executor"),
        ("memory", "memory_store"),
        ("llm", "llm_client"),
        ("ui", "ui_input"),
        ("input", "ui_input"),
        ("subprocess", "subprocess_exec"),
        ("eval", "code_eval"),
        ("sql", "sql_query"),
        ("open", "file_open_dynamic"),
        ("http", "outbound_http"),
        ("deserial", "deserialization"),
        ("pickle", "deserialization"),
        ("yaml", "deserialization"),
        ("template", "template_render"),
        ("html", "html_unsafe_render"),
        ("env", "env_var_read"),
        ("secret", "secret_candidate"),
        ("port", "port_binding"),
        ("import", "plugin_or_dynamic_import"),
        ("build", "build_dependency_install"),
        ("entrypoint", "container_entrypoint"),
        ("healthcheck", "container_healthcheck"),
    )
    for token, category in mapping:
        if token in lowered:
            return category
    return None


def _semgrep_items(
    payload: object,
    target: Path,
    included: set[str],
    lines_by_rel: dict[str, list[str]],
) -> list[Item]:
    items: list[Item] = []
    if not isinstance(payload, dict):
        return items
    results = payload.get("results")
    if not isinstance(results, list):
        return items
    for result in results:
        if not isinstance(result, dict):
            continue
        check_id = str(result.get("check_id", result.get("rule_id", "")))
        extra = result.get("extra")
        metadata = extra.get("metadata") if isinstance(extra, dict) else None
        category = _semgrep_category(check_id, metadata)
        if not category:
            continue
        rel = _resolve_external_path(str(result.get("path", "")), target)
        if rel is None or rel not in included:
            continue
        start_data = result.get("start")
        end_data = result.get("end")
        start = int(start_data.get("line", 1)) if isinstance(start_data, dict) else 1
        end = int(end_data.get("line", start)) if isinstance(end_data, dict) else start
        fallback = ""
        if isinstance(extra, dict):
            fallback = str(extra.get("lines") or extra.get("message") or "")
        snippet = _external_snippet(lines_by_rel, rel, start, end, fallback)
        pinned = None
        safe_variant = None
        if isinstance(metadata, dict):
            if isinstance(metadata.get("pinned"), bool):
                pinned = metadata["pinned"]
            if isinstance(metadata.get("safe_variant"), bool):
                safe_variant = metadata["safe_variant"]
        if snippet:
            items.append(
                Item(
                    category,
                    rel,
                    start,
                    end,
                    snippet,
                    "semgrep",
                    pinned=pinned,
                    safe_variant=safe_variant,
                )
            )
    return items


def _gitleaks_items(
    payload: object,
    target: Path,
    included: set[str],
    lines_by_rel: dict[str, list[str]],
) -> list[Item]:
    if isinstance(payload, dict):
        findings = payload.get("findings", payload.get("leaks", []))
    else:
        findings = payload
    if not isinstance(findings, list):
        return []
    items: list[Item] = []
    for finding in findings:
        if not isinstance(finding, dict):
            continue
        rel = _resolve_external_path(
            str(finding.get("File") or finding.get("file") or ""), target
        )
        if rel is None or rel not in included:
            continue
        start = int(finding.get("StartLine") or finding.get("start_line") or 1)
        end = int(finding.get("EndLine") or finding.get("end_line") or start)
        fallback = str(finding.get("Description") or finding.get("RuleID") or "secret")
        snippet = _external_snippet(lines_by_rel, rel, start, end, fallback)
        if snippet:
            items.append(Item("secret_candidate", rel, start, max(start, end), snippet, "gitleaks"))
    return items


def _run_required_tools(
    target: Path,
    included: set[str],
    lines_by_rel: dict[str, list[str]],
    paths: dict[str, str],
) -> list[Item]:
    items: list[Item] = []
    for name in sorted(REQUIRED_TOOLS):
        executable = paths[name]
        try:
            if name == "bandit":
                completed = subprocess.run(
                    [executable, "-r", str(target), "-f", "json", "-q"],
                    capture_output=True,
                    text=True,
                    timeout=180,
                    check=False,
                )
                if completed.returncode not in (0, 1):
                    raise ToolRunError(
                        f"bandit failed with exit {completed.returncode}: "
                        f"{completed.stderr.strip()[:300]}"
                    )
                payload = json.loads(completed.stdout or "{}")
                items.extend(_bandit_items(payload, target, included, lines_by_rel))
            elif name == "semgrep":
                repo = Path(__file__).resolve().parent.parent
                completed = subprocess.run(
                    [
                        executable,
                        "scan",
                        "--json",
                        "--quiet",
                        "--metrics=off",
                        "--disable-version-check",
                        "--config",
                        "semgrep-rules/",
                        str(target),
                    ],
                    cwd=repo,
                    capture_output=True,
                    text=True,
                    timeout=180,
                    check=False,
                )
                if completed.returncode != 0:
                    raise ToolRunError(
                        f"semgrep failed with exit {completed.returncode}: "
                        f"{completed.stderr.strip()[:300]}"
                    )
                payload = json.loads(completed.stdout or "{}")
                items.extend(_semgrep_items(payload, target, included, lines_by_rel))
            else:
                with tempfile.TemporaryDirectory(prefix="surface-gitleaks-") as tempdir:
                    report = Path(tempdir) / "gitleaks.json"
                    completed = subprocess.run(
                        [
                            executable,
                            "detect",
                            "--no-git",
                            "--source",
                            str(target),
                            "--report-format",
                            "json",
                            "--report-path",
                            str(report),
                            "--no-banner",
                        ],
                        capture_output=True,
                        text=True,
                        timeout=180,
                        check=False,
                    )
                    if completed.returncode not in (0, 1):
                        raise ToolRunError(
                            f"gitleaks failed with exit {completed.returncode}: "
                            f"{completed.stderr.strip()[:300]}"
                        )
                    if not report.is_file():
                        raise ToolRunError("gitleaks did not produce a JSON report")
                    payload = json.loads(report.read_text(encoding="utf-8") or "[]")
                    items.extend(_gitleaks_items(payload, target, included, lines_by_rel))
        except json.JSONDecodeError as exc:
            raise ToolRunError(f"{name}: could not parse JSON output: {exc}") from exc
        except (OSError, subprocess.SubprocessError) as exc:
            raise ToolRunError(f"{name} failed: {exc}") from exc
    return items


def _tree_hash(target: Path, rels: Iterable[str]) -> str:
    digest = hashlib.sha256()
    for rel in sorted(rels):
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        try:
            data = (target / rel).read_bytes()
        except OSError:
            continue
        digest.update(str(len(data)).encode("ascii"))
        digest.update(b"\0")
        digest.update(data)
    return f"worktree-sha256:{digest.hexdigest()}"


def _commit_or_hash(target: Path, rels: Iterable[str]) -> str:
    try:
        completed = subprocess.run(
            ["git", "-C", str(target), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        completed = None
    if completed is not None and completed.returncode == 0:
        commit = completed.stdout.strip()
        if commit:
            return commit
    return _tree_hash(target, rels)


def _related_category(first: str, second: str) -> bool:
    if first == second:
        return True
    return any(first in group and second in group for group in RELATED_CATEGORIES)


def _deduplicate(items: Sequence[Item]) -> list[Item]:
    exact: dict[tuple, Item] = {}
    for item in items:
        key = (
            item.file,
            item.start,
            item.end,
            item.category,
            item.tool,
            item.snippet,
        )
        exact[key] = item

    groups: list[dict] = []
    for item in sorted(
        exact.values(),
        key=lambda value: (
            value.file,
            value.start,
            value.end,
            value.category,
            value.tool,
            value.snippet,
        ),
    ):
        target = None
        for group in groups:
            if group["file"] != item.file:
                continue
            if not (item.start <= group["end"] and group["start"] <= item.end):
                continue
            if not _related_category(item.category, group["category"]):
                continue
            if item.tool in group["tools"]:
                continue
            target = group
            break

        if target is None:
            groups.append(
                {
                    "file": item.file,
                    "start": item.start,
                    "end": item.end,
                    "category": item.category,
                    "snippet": item.snippet,
                    "tools": {item.tool},
                    "pinned": item.pinned,
                    "safe_variant": item.safe_variant,
                }
            )
            continue

        target["tools"].add(item.tool)
        target["start"] = min(target["start"], item.start)
        target["end"] = max(target["end"], item.end)
        if target.get("pinned") is None:
            target["pinned"] = item.pinned
        if target.get("safe_variant") is None:
            target["safe_variant"] = item.safe_variant
        current_rank = (
            CATEGORY_SPECIFICITY.get(target["category"], 99),
            min(TOOL_PRIORITY.get(tool, 99) for tool in target["tools"]),
            target["end"] - target["start"],
            target["snippet"],
        )
        candidate_rank = (
            CATEGORY_SPECIFICITY.get(item.category, 99),
            TOOL_PRIORITY.get(item.tool, 99),
            item.end - item.start,
            item.snippet,
        )
        if candidate_rank < current_rank:
            target["category"] = item.category
            target["snippet"] = item.snippet
            if item.pinned is not None:
                target["pinned"] = item.pinned
            if item.safe_variant is not None:
                target["safe_variant"] = item.safe_variant

    merged: list[Item] = []
    for group in groups:
        tools = tuple(
            sorted(
                group["tools"],
                key=lambda tool: (TOOL_PRIORITY.get(tool, 99), tool),
            )
        )
        merged.append(
            Item(
                group["category"],
                group["file"],
                group["start"],
                group["end"],
                group["snippet"],
                tools[0],
                tools,
                group.get("pinned"),
                group.get("safe_variant"),
            )
        )
    return sorted(
        merged,
        key=lambda item: (
            item.file,
            item.start,
            item.end,
            item.category,
            item.tool,
            item.snippet,
        ),
    )


def scan(target: Path, excludes: Sequence[str]) -> dict:
    target = target.resolve()
    tool_paths, tool_versions = _required_tools()
    file_list = list(_iter_files(target, excludes))
    included = {rel for rel, _ in file_list}
    lines_by_rel: dict[str, list[str]] = {}
    items: list[Item] = []

    for rel, path in file_list:
        lines = _read_lines(path)
        if lines is None:
            continue
        lines_by_rel[rel] = lines
        kind = _kind(rel)
        if kind == "python":
            try:
                tree = ast.parse("\n".join(lines), filename=rel)
            except SyntaxError:
                continue
            items.extend(PythonAnalyzer(rel, lines, tree).run())
        else:
            items.extend(_regex_items(rel, lines, kind))

    items.extend(_run_required_tools(target, included, lines_by_rel, tool_paths))

    ordered = _deduplicate(items)

    counts = {category: 0 for category in CATEGORIES}
    output_items = []
    for number, item in enumerate(ordered, 1):
        counts[item.category] = counts.get(item.category, 0) + 1
        output_items.append(item.as_dict(f"SRF-{number:03d}"))

    language_counts = _source_language_counts(file_list)
    return {
        "meta": {
            "target": str(target),
            "commit_or_hash": _commit_or_hash(target, included),
            "tools_run": ["python_ast", "regex"] + sorted(tool_paths),
            "tools_skipped": [],
            "tools": tool_versions,
            "counts_by_category": counts,
            "source_files_by_language": language_counts,
            "counts_by_language": language_counts,
        },
        "items": output_items,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Collect security-relevant surface facts from a source tree."
    )
    parser.add_argument("target_dir", nargs="?", help="directory to scan")
    parser.add_argument("--target", help="directory to scan (alias for positional)")
    parser.add_argument(
        "--workspace",
        type=Path,
        help="workspace directory (default: runs/<target folder name>)",
    )
    parser.add_argument(
        "--out",
        help="output JSON path (default: <workspace>/facts/surface.json)",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="GLOB",
        help="exclude paths matching GLOB (repeatable)",
    )
    args = parser.parse_args(argv)

    if args.target_dir and args.target and args.target_dir != args.target:
        parser.error("target positional argument disagrees with --target")
    target_arg = args.target or args.target_dir
    if not target_arg:
        parser.error("a target directory is required (positional or --target)")

    target = Path(target_arg)
    if not target.is_dir():
        print(f"surface_scan: target directory not found: {target}", file=sys.stderr)
        return 2

    workspace = args.workspace or (
        Path("runs") / (target.name or target.resolve().name)
    )
    output = (
        Path(args.out)
        if args.out is not None
        else workspace / "facts" / "surface.json"
    )

    try:
        document = scan(target, args.exclude)
    except MissingToolsError as exc:
        names = ", ".join(exc.missing)
        print(f"surface_scan: required tool(s) missing: {names}", file=sys.stderr)
        print("Run 'make setup' to install the scanner toolchain.", file=sys.stderr)
        return 2
    except ToolRunError as exc:
        print(f"surface_scan: {exc}", file=sys.stderr)
        return 1

    try:
        if output.parent != Path(""):
            output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        print(f"surface_scan: cannot write {output}: {exc}", file=sys.stderr)
        return 1
    print(f"surface_scan: wrote {len(document['items'])} item(s) to {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
