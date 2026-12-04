#!/usr/bin/env python3
"""Deterministic static pre-scanner for ai-project-grill (zero third-party deps).

Produces a compact, sanitized JSON evidence bundle for AI agents so small/fast
models can anchor findings to exact files and line numbers without hallucination.
Never reads .env*, key/cert files, or echoes raw hardcoded secret values.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    ".tox",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "dist",
    "build",
    ".next",
    ".nuxt",
    "coverage",
    ".idea",
    ".vscode",
    ".agents",
    ".claude",
    ".trae",
    ".workbuddy",
    ".dsh",
    "target",
    "vendor",
    "uploads",
    "tmp",
    "temp",
    "site-packages",
    "release",
    "backups",
    "_backups",
}

ENV_TEMPLATE_NAMES = {
    ".env.example",
    ".env.sample",
    ".env.template",
    ".env.dist",
}

SENSITIVE_EXTENSIONS = {
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".jks",
    ".keystore",
    ".crt",
    ".der",
}

SENSITIVE_NAME_TOKENS = (
    "secret",
    "credential",
    "credentials",
    "id_rsa",
    "id_ed25519",
)

CODE_EXTENSIONS = {
    ".py",
    ".js",
    ".ts",
    ".jsx",
    ".tsx",
    ".vue",
    ".go",
    ".java",
    ".rb",
    ".php",
}

CONFIG_SCAN_EXTENSIONS = {
    ".yml",
    ".yaml",
    ".toml",
    ".ini",
    ".cfg",
    ".conf",
    ".json",
    ".sh",
}

MAX_FILE_BYTES = 512 * 1024
MAX_FINDINGS_PER_CATEGORY = 12

# Secret patterns: match only, NEVER store or return matched text.
SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("api_key_literal", re.compile(r"""["'](sk-(?:proj-|ant-)?[A-Za-z0-9_-]{16,})["']""")),
    ("cloud_ak_literal", re.compile(r"""["']((?:LTAI[A-Za-z0-9]{12,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{24,}|github_pat_[A-Za-z0-9_]{24,}))["']""")),
    (
        "db_uri_password",
        re.compile(
            r"""(?:postgres(?:ql)?|mysql|mongodb|redis)(?:\+[A-Za-z0-9_-]+)?://[^:\s"'<>]*:([^@\s"'<>{}$]{4,})@""",
            re.IGNORECASE,
        ),
    ),
    (
        "hardcoded_secret_assign",
        re.compile(
            r"""["']?[A-Za-z0-9_]*(?:api_key|secret_key|access_key|app_secret|db_password|jwt_secret|private_key|auth_token|password)["']?\s*[:=]\s*["']([\x21\x23\x25\x26\x28-\x7a\x7c\x7e]{10,})["']""",
            re.IGNORECASE,
        ),
    ),
]

PLACEHOLDER_SECRET_WORDS = (
    "your-",
    "your_",
    "example",
    "placeholder",
    "changeme",
    "replace-me",
    "dummy",
    "xxxxxx",
    "00000000",
    "test-only",
)

SQL_KEYWORD_RE = re.compile(r"\b(SELECT|INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE)\b", re.IGNORECASE)
STEP_LIMIT_TOKENS = (
    "max_step",
    "max_steps",
    "max_turn",
    "max_turns",
    "max_iter",
    "max_iters",
    "max_retries",
    "recursion_limit",
    "limit",
    "max_loop",
)
STATE_VAR_TOKENS = (
    "memory",
    "session",
    "sessions",
    "history",
    "histories",
    "chat_memory",
    "conversations",
    "user_cache",
)

TECH_DEP_SIGNATURES: dict[str, tuple[str, ...]] = {
    "LangGraph": ("langgraph",),
    "LangChain": ("langchain", "langchain-core", "langchain-openai"),
    "LlamaIndex": ("llama-index", "llama_index"),
    "OpenAI SDK": ("openai",),
    "Anthropic SDK": ("anthropic",),
    "Google GenAI": ("google-genai", "@google/genai"),
    "MCP": ("fastmcp", '"mcp"', "mcp=="),
    "Chroma": ("chromadb",),
    "Milvus": ("pymilvus",),
    "Qdrant": ("qdrant-client",),
    "FAISS": ("faiss-cpu", "faiss-gpu"),
    "pgvector": ("pgvector",),
    "FastAPI": ("fastapi",),
    "Flask": ("flask",),
    "Django": ("django",),
    "SQLAlchemy": ("sqlalchemy",),
    "PyMySQL": ("pymysql",),
    "PostgreSQL": ("psycopg", "psycopg2", "asyncpg", "pg", "drizzle-orm"),
    "Prisma": ("prisma", "@prisma/client"),
    "Drizzle": ("drizzle-orm",),
    "Redis": ("redis", "ioredis"),
    "Vue": ('"vue"',),
    "React": ('"react"',),
    "Next.js": ('"next"',),
    "Vercel AI SDK": ('"ai"', "@ai-sdk/"),
}


EVAL_NAME_RE = re.compile(
    r"(?:^|[._/-])(eval|evals|evaluate|evaluation|benchmark|benchmarks)(?:[._/-]|$)"
)
TEST_EVAL_DATA_EXTENSIONS = CODE_EXTENSIONS | {".json", ".jsonl", ".yaml", ".yml", ".csv"}
VECTOR_IMPORT_TOKENS = ("chromadb", "faiss", "milvus", "qdrant", "pinecone", "pgvector", "vectorstore")
VECTOR_OBJ_TOKENS = ("col", "collection", "vector", "chroma", "faiss", "milvus", "qdrant", "pinecone", "store", "index")


def is_sensitive_file(path: Path) -> bool:
    """Return True if file must NEVER be opened or read."""
    name = path.name.lower()
    if name in ENV_TEMPLATE_NAMES or name.endswith((".env.example", ".env.sample", ".env.template")):
        return False
    if name.startswith(".env"):
        return True
    if path.suffix.lower() in SENSITIVE_EXTENSIONS:
        return True
    if any(tok in name for tok in SENSITIVE_NAME_TOKENS):
        return True
    return False


def is_test_or_eval_file(rel_posix: str) -> tuple[bool, bool]:
    """Return (is_test_file, is_eval_file) for code/data files only."""
    lower = rel_posix.lower()
    suffix = Path(lower).suffix
    if suffix not in TEST_EVAL_DATA_EXTENSIONS:
        return False, False
    parts = set(lower.split("/"))
    name = lower.rsplit("/", 1)[-1]
    is_eval = bool(parts & {"eval", "evals", "benchmark", "benchmarks"}) or bool(EVAL_NAME_RE.search(name))
    is_test = (
        bool(parts & {"test", "tests", "__tests__"})
        or name.startswith("test_")
        or name.endswith("_test.py")
        or ".test." in name
        or ".spec." in name
    )
    return is_test, is_eval


def _read_text_safe(path: Path) -> str | None:
    try:
        if path.stat().st_size > MAX_FILE_BYTES:
            return None
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None


def collect_workspace(root: Path, max_files: int) -> dict[str, Any]:
    """Walk target repository safely, skipping sensitive and generated paths."""
    scannable_files: list[Path] = []
    manifest_files: list[Path] = []
    test_files: list[str] = []
    eval_files: list[str] = []
    lang_counts: Counter[str] = Counter()
    env_dirs: dict[str, dict[str, bool]] = {}
    skipped_sensitive = 0
    total_seen = 0
    truncated = False

    def _walk(current: Path) -> None:
        nonlocal skipped_sensitive, total_seen, truncated
        if truncated:
            return
        try:
            entries = sorted(current.iterdir(), key=lambda p: p.name.lower())
        except OSError:
            return

        for entry in entries:
            if entry.is_symlink() or (hasattr(entry, "is_junction") and entry.is_junction()):
                continue
            if entry.is_dir():
                if entry.name in SKIP_DIRS or entry.name.startswith(".") or (entry / "pyvenv.cfg").exists():
                    continue
                try:
                    entry.resolve().relative_to(root)
                except ValueError:
                    continue
                _walk(entry)
                if truncated:
                    return
                continue

            total_seen += 1
            if len(scannable_files) >= max_files:
                truncated = True
                return

            rel = entry.relative_to(root).as_posix()
            rel_dir = entry.parent.relative_to(root).as_posix()
            name_lower = entry.name.lower()

            # Track .env vs .env.example presence by directory without reading .env
            if name_lower in {".env", ".env.local", ".env.production"}:
                env_dirs.setdefault(rel_dir, {"has_env": False, "has_example": False})
                env_dirs[rel_dir]["has_env"] = True
            elif name_lower in ENV_TEMPLATE_NAMES:
                env_dirs.setdefault(rel_dir, {"has_env": False, "has_example": False})
                env_dirs[rel_dir]["has_example"] = True

            if is_sensitive_file(entry):
                skipped_sensitive += 1
                continue

            if name_lower in {"requirements.txt", "pyproject.toml", "package.json", "go.mod", "cargo.toml", "pom.xml", "docker-compose.yml", "docker-compose.yaml"}:
                manifest_files.append(entry)

            ext = entry.suffix.lower()
            is_test, is_eval = is_test_or_eval_file(rel)
            if is_test:
                test_files.append(rel)
            if is_eval:
                eval_files.append(rel)

            if ext in CODE_EXTENSIONS:
                lang_counts[ext.lstrip(".")] += 1
                scannable_files.append(entry)
            elif ext in CONFIG_SCAN_EXTENSIONS and name_lower not in {"package-lock.json", "pnpm-lock.yaml", "yarn.lock"}:
                scannable_files.append(entry)

    _walk(root)
    return {
        "scannable_files": scannable_files,
        "manifest_files": manifest_files,
        "test_files": sorted(test_files),
        "eval_files": sorted(eval_files),
        "lang_counts": dict(lang_counts),
        "env_dirs": env_dirs,
        "skipped_sensitive": skipped_sensitive,
        "total_seen": total_seen,
        "truncated": truncated,
    }


def detect_tech_stack(manifest_files: list[Path], root: Path) -> list[str]:
    detected: list[str] = []
    corpus_parts: list[str] = []
    for mf in manifest_files:
        text = _read_text_safe(mf)
        if text:
            corpus_parts.append(text.lower())
    corpus = "\n".join(corpus_parts)
    for label, tokens in TECH_DEP_SIGNATURES.items():
        if any(tok.lower() in corpus for tok in tokens):
            detected.append(label)
    if (root / "backend").is_dir() and "Python" not in detected and any(mf.name == "requirements.txt" for mf in manifest_files):
        pass
    return detected


def scan_secrets(text: str, rel_path: str) -> list[dict[str, Any]]:
    """Detect hardcoded secrets in source/config text; NEVER output secret text."""
    hits: list[dict[str, Any]] = []
    seen_lines: set[int] = set()
    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", "//", "/*", "*")):
            continue
        for kind, pattern in SECRET_PATTERNS:
            m = pattern.search(line)
            if not m:
                continue
            captured = m.group(1) if m.lastindex else ""
            lowered = captured.lower()
            if kind == "hardcoded_secret_assign" and any(p in lowered for p in PLACEHOLDER_SECRET_WORDS):
                continue
            if kind == "db_uri_password" and lowered in {"password", "pass", "pwd", "secret", "changeme"}:
                continue
            if lineno not in seen_lines:
                seen_lines.add(lineno)
                hits.append(
                    {
                        "file": rel_path,
                        "line": lineno,
                        "kind": kind,
                        "note": "疑似硬编码密钥（已脱敏，严禁回显原文）",
                    }
                )
            break
    return hits


def _call_name(node: ast.Call) -> str:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        if isinstance(node.func.value, ast.Name):
            return f"{node.func.value.id}.{node.func.attr}"
        return node.func.attr
    return ""


def _expr_has_sql_concat(expr: ast.AST, tainted_sql_vars: set[str]) -> bool:
    """Check if an AST expression dynamically interpolates or concatenates SQL."""
    if isinstance(expr, ast.Name):
        return expr.id in tainted_sql_vars
    if isinstance(expr, ast.JoinedStr):
        joined = "".join(
            v.value for v in expr.values if isinstance(v, ast.Constant) and isinstance(v.value, str)
        )
        return bool(SQL_KEYWORD_RE.search(joined))
    if isinstance(expr, ast.BinOp) and isinstance(expr.op, (ast.Add, ast.Mod)):
        literals = [
            n.value for n in ast.walk(expr) if isinstance(n, ast.Constant) and isinstance(n.value, str)
        ]
        return any(SQL_KEYWORD_RE.search(lit) for lit in literals)
    if isinstance(expr, ast.Call) and isinstance(expr.func, ast.Attribute) and expr.func.attr == "format":
        if isinstance(expr.func.value, ast.Constant) and isinstance(expr.func.value.value, str):
            return bool(SQL_KEYWORD_RE.search(expr.func.value.value))
    return False


def _is_empty_container(node: ast.AST | None) -> bool:
    if isinstance(node, ast.Dict) and not node.keys:
        return True
    if isinstance(node, (ast.List, ast.Set)) and not node.elts:
        return True
    if isinstance(node, ast.Call) and _call_name(node) in {"defaultdict", "dict"} and not node.args:
        return True
    return False


def _is_main_guard(node: ast.AST) -> bool:
    if not isinstance(node, ast.If):
        return False
    test = node.test
    if isinstance(test, ast.Compare) and isinstance(test.left, ast.Name) and test.left.id == "__name__":
        for comp in test.comparators:
            if isinstance(comp, ast.Constant) and comp.value == "__main__":
                return True
    return False


def analyze_python_ast(text: str, rel_path: str, is_test: bool) -> dict[str, list[dict[str, Any]]]:
    findings: dict[str, list[dict[str, Any]]] = {
        "bare_json_loads": [],
        "while_true_no_limit": [],
        "sql_concat": [],
        "print_calls": [],
        "global_memory_state": [],
        "bare_except": [],
        "no_timeout_calls": [],
        "positive_signals": [],
    }
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return findings

    lower_path = rel_path.lower()
    is_script = lower_path.startswith("scripts/") or "/scripts/" in lower_path

    # Top-level mutable global memory state (lowercase stateful variable names)
    for stmt in tree.body:
        target_names: list[str] = []
        value_node: ast.AST | None = None
        if isinstance(stmt, ast.Assign):
            target_names = [t.id for t in stmt.targets if isinstance(t, ast.Name)]
            value_node = stmt.value
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            target_names = [stmt.target.id]
            value_node = stmt.value
        for name in target_names:
            if not name.isupper() and any(tok in name.lower() for tok in STATE_VAR_TOKENS) and _is_empty_container(value_node):
                findings["global_memory_state"].append(
                    {"file": rel_path, "line": stmt.lineno, "note": f"模块级可变状态 `{name}`"}
                )

    has_splitter_import = any(
        tok in text for tok in ("TextSplitter", "split_text", "chunk", "MarkdownHeaderTextSplitter")
    )
    has_vector_lib = any(tok in text.lower() for tok in VECTOR_IMPORT_TOKENS)
    has_whole_read = False
    vector_add_line: int | None = None

    def _visit(node: ast.AST, try_depth: int, in_main: bool, tainted_sql_vars: set[str], has_cancelled_guard: bool) -> None:
        nonlocal has_whole_read, vector_add_line
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            local_tainted: set[str] = set()
            for child in ast.iter_child_nodes(node):
                _visit(child, try_depth, in_main, local_tainted, False)
            return

        if isinstance(node, ast.ImportFrom):
            mod = (node.module or "").lower()
            if "langgraph" in mod:
                findings["positive_signals"].append(
                    {"file": rel_path, "line": node.lineno, "kind": "agent_orchestration", "note": "LangGraph 状态编排"}
                )
            elif "pydantic" in mod:
                findings["positive_signals"].append(
                    {"file": rel_path, "line": node.lineno, "kind": "schema_validation", "note": "Pydantic 结构校验"}
                )
            elif "sqlalchemy" in mod:
                findings["positive_signals"].append(
                    {"file": rel_path, "line": node.lineno, "kind": "db_persistence", "note": "SQLAlchemy 持久化"}
                )

        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            var_name = node.targets[0].id
            if _expr_has_sql_concat(node.value, tainted_sql_vars):
                tainted_sql_vars.add(var_name)
            else:
                tainted_sql_vars.discard(var_name)

        if isinstance(node, ast.ExceptHandler):
            if node.type is None or (isinstance(node.type, ast.Name) and node.type.id == "Exception"):
                if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                    findings["bare_except"].append(
                        {"file": rel_path, "line": node.lineno, "note": "空 except pass 吞掉异常"}
                    )

        if isinstance(node, ast.While):
            is_const_true = isinstance(node.test, ast.Constant) and bool(node.test.value) is True
            if is_const_true:
                names_in_loop = {
                    n.id.lower() for n in ast.walk(node) if isinstance(n, ast.Name)
                }
                call_names_in_loop = {
                    _call_name(n).lower() for n in ast.walk(node) if isinstance(n, ast.Call)
                }
                has_step_guard = any(
                    any(tok in nm for tok in STEP_LIMIT_TOKENS) for nm in names_in_loop
                )
                has_sleep = any(
                    cn in {"asyncio.sleep", "time.sleep", "sleep"} for cn in call_names_in_loop
                )
                is_pure_daemon = has_sleep and (
                    has_cancelled_guard
                    or ("asyncio.to_thread" in call_names_in_loop and not any("create" in c or "post" in c or "get" in c for c in call_names_in_loop))
                )
                if not has_step_guard and not is_pure_daemon:
                    findings["while_true_no_limit"].append(
                        {"file": rel_path, "line": node.lineno, "note": "while True 未见 max_steps/步数上限护栏"}
                    )

        if isinstance(node, ast.Dict):
            for k in node.keys:
                if isinstance(k, ast.Constant) and k.value == "recursion_limit":
                    findings["positive_signals"].append(
                        {"file": rel_path, "line": node.lineno, "kind": "agent_orchestration", "note": "配置 recursion_limit 护栏"}
                    )

        if isinstance(node, ast.Call):
            cname = _call_name(node)
            if cname == "json.loads" and try_depth == 0:
                findings["bare_json_loads"].append(
                    {"file": rel_path, "line": node.lineno, "note": "json.loads 未被 try/except 包裹"}
                )
            if cname == "print" and not is_test and not is_script and not in_main:
                findings["print_calls"].append(
                    {"file": rel_path, "line": node.lineno, "note": "业务代码使用 print 代替 logging"}
                )
            if cname.endswith(".execute") or cname.endswith(".executemany") or cname == "text":
                if node.args and _expr_has_sql_concat(node.args[0], tainted_sql_vars):
                    findings["sql_concat"].append(
                        {"file": rel_path, "line": node.lineno, "note": "SQL 字符串动态拼接（存在注入风险）"}
                    )
            if cname in {"OpenAI", "AsyncOpenAI", "ChatOpenAI", "Anthropic", "requests.get", "requests.post", "httpx.get", "httpx.post", "httpx.Client", "httpx.AsyncClient"}:
                has_kw_timeout = any(kw.arg in {"timeout", "request_timeout"} for kw in node.keywords)
                has_star_kwargs = any(kw.arg is None for kw in node.keywords)
                if not has_kw_timeout and not has_star_kwargs:
                    findings["no_timeout_calls"].append(
                        {"file": rel_path, "line": node.lineno, "note": f"{cname} 未显式设置 timeout"}
                    )
            if cname in {"StateGraph"} or cname.endswith(".bind_tools"):
                findings["positive_signals"].append(
                    {"file": rel_path, "line": node.lineno, "kind": "agent_orchestration", "note": f"使用 {cname}"}
                )
            elif cname in {"StreamingResponse", "EventSourceResponse"} or cname.endswith(".astream_events") or cname.endswith(".astream"):
                findings["positive_signals"].append(
                    {"file": rel_path, "line": node.lineno, "kind": "streaming_sse", "note": f"使用 {cname}"}
                )
            if cname.endswith(".read_text") or cname.endswith(".read"):
                has_whole_read = True
            if has_vector_lib:
                if cname.endswith((".upsert", ".from_documents", ".add_documents")):
                    vector_add_line = node.lineno
                elif cname.endswith(".add"):
                    obj_name = cname.rsplit(".", 1)[0].lower()
                    if any(tok in obj_name for tok in VECTOR_OBJ_TOKENS):
                        vector_add_line = node.lineno

        if isinstance(node, ast.Try):
            has_except = bool(node.handlers)
            handler_names = " ".join(ast.unparse(h.type) for h in node.handlers if h.type is not None) if hasattr(ast, "unparse") else ""
            next_cancelled = has_cancelled_guard or ("CancelledError" in handler_names)
            next_try_depth = try_depth + 1 if has_except else try_depth
            for child in node.body:
                _visit(child, next_try_depth, in_main, tainted_sql_vars, next_cancelled)
            for h in node.handlers:
                _visit(h, try_depth, in_main, tainted_sql_vars, has_cancelled_guard)
            for child in node.orelse:
                _visit(child, try_depth, in_main, tainted_sql_vars, has_cancelled_guard)
            for child in node.finalbody:
                _visit(child, try_depth, in_main, tainted_sql_vars, has_cancelled_guard)
            return

        next_main = in_main or _is_main_guard(node)
        for child in ast.iter_child_nodes(node):
            _visit(child, try_depth, next_main, tainted_sql_vars, has_cancelled_guard)

    _visit(tree, 0, False, set(), False)

    if has_whole_read and vector_add_line is not None and not has_splitter_import:
        findings["positive_signals"].append(
            {"file": rel_path, "line": vector_add_line, "kind": "whole_doc_ingest_warning", "note": "疑似整文档直接入向量库（未见文本切分器）"}
        )
    return findings


def analyze_js_ts(text: str, rel_path: str, is_test: bool) -> dict[str, list[dict[str, Any]]]:
    findings: dict[str, list[dict[str, Any]]] = {
        "bare_json_loads": [],
        "while_true_no_limit": [],
        "sql_concat": [],
        "print_calls": [],
        "positive_signals": [],
    }
    lines = text.splitlines()
    for idx, line in enumerate(lines, start=1):
        if "JSON.parse(" in line:
            window = "\n".join(lines[max(0, idx - 6) : idx])
            if "try" not in window:
                findings["bare_json_loads"].append(
                    {"file": rel_path, "line": idx, "note": "JSON.parse 附近未见 try/catch"}
                )
        if re.search(r"\bwhile\s*\(\s*true\s*\)", line):
            block = "\n".join(lines[idx - 1 : min(len(lines), idx + 25)]).lower()
            is_stream_reader = "reader.read(" in block or ("done" in block and "break" in block)
            has_limit = any(tok in block for tok in ("maxstep", "max_step", "maxturn", "limit", "maxretries"))
            if not is_stream_reader and not has_limit:
                findings["while_true_no_limit"].append(
                    {"file": rel_path, "line": idx, "note": "while (true) 未见步数上限护栏"}
                )
        if "ReadableStream" in line or "EventSource" in line or "text/event-stream" in line:
            findings["positive_signals"].append(
                {"file": rel_path, "line": idx, "kind": "streaming_sse", "note": "流式读取/解析"}
            )
        if not is_test and "console.log(" in line:
            findings["print_calls"].append(
                {"file": rel_path, "line": idx, "note": "存在 console.log 调试输出"}
            )
    return findings


def _cap(items: list[dict[str, Any]]) -> dict[str, Any]:
    return {"total": len(items), "items": items[:MAX_FINDINGS_PER_CATEGORY]}


def _summarize_positives(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Keep representative positive signals across all categories instead of letting one kind dominate."""
    priority = (
        "agent_orchestration",
        "streaming_sse",
        "schema_validation",
        "db_persistence",
        "structured_logging",
    )
    by_kind: dict[str, list[dict[str, Any]]] = {k: [] for k in priority}
    seen_file_kind: set[tuple[str, str]] = set()
    for item in items:
        k = item.get("kind", "")
        f = item.get("file", "")
        if k not in by_kind or f.startswith("deploy/"):
            continue
        if (f, k) in seen_file_kind:
            continue
        seen_file_kind.add((f, k))
        by_kind[k].append(item)

    selected: list[dict[str, Any]] = []
    for k in priority:
        limit = 4 if k in {"agent_orchestration", "streaming_sse"} else 2
        selected.extend(by_kind[k][:limit])
    return {"total": len(items), "items": selected[:14]}


def build_prescan_bundle(root: Path, max_files: int = 1500) -> dict[str, Any]:
    started = time.perf_counter()
    ws = collect_workspace(root, max_files=max_files)
    tech_stack = detect_tech_stack(ws["manifest_files"], root)

    secrets: list[dict[str, Any]] = []
    bare_json: list[dict[str, Any]] = []
    while_true: list[dict[str, Any]] = []
    sql_concat: list[dict[str, Any]] = []
    print_calls: list[dict[str, Any]] = []
    global_state: list[dict[str, Any]] = []
    bare_except: list[dict[str, Any]] = []
    no_timeout: list[dict[str, Any]] = []
    positives: list[dict[str, Any]] = []
    whole_doc_warnings: list[dict[str, Any]] = []

    has_logging = False
    actual_scanned = 0
    skipped_large = 0
    for path in ws["scannable_files"]:
        rel = path.relative_to(root).as_posix()
        text = _read_text_safe(path)
        if text is None:
            skipped_large += 1
            continue
        actual_scanned += 1

        secrets.extend(scan_secrets(text, rel))
        ext = path.suffix.lower()
        is_test, _ = is_test_or_eval_file(rel)

        if ext == ".py":
            if re.search(r"\bimport\s+logging\b|\bfrom\s+loguru\b|\bstructlog\b", text):
                has_logging = True
            res = analyze_python_ast(text, rel, is_test=is_test)
            bare_json.extend(res["bare_json_loads"])
            while_true.extend(res["while_true_no_limit"])
            sql_concat.extend(res["sql_concat"])
            print_calls.extend(res["print_calls"])
            global_state.extend(res["global_memory_state"])
            bare_except.extend(res["bare_except"])
            no_timeout.extend(res["no_timeout_calls"])
            for p in res["positive_signals"]:
                if p["kind"] == "whole_doc_ingest_warning":
                    whole_doc_warnings.append(p)
                else:
                    positives.append(p)
        elif ext in {".js", ".ts", ".jsx", ".tsx", ".vue"}:
            res = analyze_js_ts(text, rel, is_test=is_test)
            bare_json.extend(res["bare_json_loads"])
            while_true.extend(res["while_true_no_limit"])
            print_calls.extend(res["print_calls"])
            positives.extend(res["positive_signals"])

    env_gaps: list[dict[str, Any]] = []
    has_any_env_example = any(v["has_example"] for v in ws["env_dirs"].values())
    for rel_dir, flags in sorted(ws["env_dirs"].items()):
        if flags["has_env"] and not flags["has_example"]:
            env_gaps.append({"dir": rel_dir, "note": "存在 .env 但缺少 .env.example 模板"})
    if not ws["env_dirs"] and not has_any_env_example:
        env_gaps.append({"dir": ".", "note": "未发现 .env.example 环境变量模板"})

    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
    return {
        "schema_version": "0.2",
        "project_name": root.name,
        "scan_stats": {
            "scanned_files": actual_scanned,
            "skipped_large_files": skipped_large,
            "total_files_seen": ws["total_seen"],
            "truncated": ws["truncated"],
            "skipped_sensitive_files": ws["skipped_sensitive"],
            "elapsed_ms": elapsed_ms,
        },
        "tech_stack": tech_stack,
        "languages": ws["lang_counts"],
        "testing": {
            "test_file_count": len(ws["test_files"]),
            "eval_file_count": len(ws["eval_files"]),
            "test_files": ws["test_files"][:15],
            "eval_files": ws["eval_files"][:15],
        },
        "env_check": {
            "has_env_example": has_any_env_example,
            "missing_env_example": env_gaps,
        },
        "observability": {
            "has_structured_logging": has_logging,
            "print_or_console_calls": _cap(print_calls),
        },
        "risk_findings": {
            "hardcoded_secrets": _cap(secrets),
            "bare_json_loads": _cap(bare_json),
            "while_true_no_limit": _cap(while_true),
            "sql_concat": _cap(sql_concat),
            "global_memory_state": _cap(global_state),
            "bare_except": _cap(bare_except),
            "llm_http_no_timeout": _cap(no_timeout),
            "whole_doc_ingest": _cap(whole_doc_warnings),
        },
        "positive_signals": _summarize_positives(positives),
    }


def _safe_project_slug(project_name: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\s\x00-\x1f]+', "-", project_name.strip()).strip(".-")
    if not cleaned or cleaned in {".", ".."}:
        return "project"
    return cleaned


def _default_save_path(project_name: str) -> Path:
    base = (Path.home() / ".project-grill").resolve()
    out = (base / _safe_project_slug(project_name) / "prescan.json").resolve()
    out.relative_to(base)  # Ensure path stays inside ~/.project-grill
    return out


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Deterministic static pre-scan for ai-project-grill (zero external deps)."
    )
    parser.add_argument("target", nargs="?", default=".", help="Target repository directory (read-only).")
    parser.add_argument("--save", action="store_true", help="Save JSON bundle to ~/.project-grill/<project>/prescan.json.")
    parser.add_argument("--out", help="Explicit output JSON path (never inside target repo).")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON output.")
    parser.add_argument("--max-files", type=int, default=1500, help="Max code/config files to inspect.")
    args = parser.parse_args()

    target = Path(args.target).expanduser().resolve()
    if not target.is_dir():
        print(json.dumps({"error": f"Target directory does not exist: {target}"}, ensure_ascii=False))
        return 1

    bundle = build_prescan_bundle(target, max_files=args.max_files)
    payload = json.dumps(bundle, ensure_ascii=False, indent=2 if args.pretty else None)

    out_path: Path | None = (
        Path(args.out).expanduser().resolve()
        if args.out
        else (_default_save_path(bundle["project_name"]) if args.save else None)
    )
    if out_path is not None:
        # Guard against polluting target repository
        try:
            out_path.relative_to(target)
            print(json.dumps({"error": "Refusing to write prescan output inside target repository."}, ensure_ascii=False))
            return 2
        except ValueError:
            pass
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(payload + "\n", encoding="utf-8")
        bundle["saved_to"] = str(out_path)
        payload = json.dumps(bundle, ensure_ascii=False, indent=2 if args.pretty else None)

    print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
