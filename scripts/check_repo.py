#!/usr/bin/env python3
"""Repository quality gate for ai-project-grill.

Checks:
1. No empty/stub Markdown files (< 300 bytes for fixtures, < 500 bytes for core docs).
2. SKILL.md line budget (<= 80 lines).
3. No forbidden sales copy, /vip links, /courses/ paid links, stage-direction tags,
   or extra membership/benefit copy.
4. All ai.codenice.cn URLs carry valid UTM parameters (utm_source=github,
   utm_medium in {readme, report, grill}, utm_campaign=ai_project_grill).
5. All /interview URLs use valid module & direction combinations matching the site.
6. Skill Python scripts (prescan.py & render_report.py) use zero third-party deps,
   pass syntax check, accurately scan fixtures/fake-secret-demo with zero secret echo,
   and render self-contained HTML reports with secret scrubbing.
7. Optional --check-live-links probes public URLs with UTM stripped and dedicated CI UA.
"""

from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import re
import shutil
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_PHRASES = [
    "购买源码",
    "立即购买",
    "源码商城",
    "OPENAI_API_KEY",
    "OPENAI_BASE_URL",
    "CHAT_MODEL",
    "三连解锁",
    "VIP 专属",
    "VIP会员",
    "购买会员",
    "开通VIP",
    "【停顿】",
    "【等待回答】",
    "【发出之后再按停】",
    "毕设",
]

FORBIDDEN_URL_PREFIXES = (
    "/vip",
    "/courses/",
)

ALLOWED_UTM_MEDIUMS = {"readme", "report", "grill"}

AI_MODULES = {
    "prompt",
    "rag",
    "tool_calling",
    "agent_arch",
    "memory",
    "langchain",
    "mcp",
    "engineering",
    "evaluation",
    "security",
}

BACKEND_MODULES = {
    "http_network",
    "database",
    "cache",
    "queue_task",
    "concurrency",
    "api_auth",
    "deployment",
}

URL_PATTERN = re.compile(r"https://ai\.codenice\.cn[^\s)`\"'>]+")


def iter_markdown_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*.md"):
        if ".git" in path.parts:
            continue
        files.append(path)
    return sorted(files)


def _load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, str(path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load script module: {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_skill_scripts(errors: list[str]) -> None:
    scripts_dir = ROOT / "skills" / "project-grill" / "scripts"
    prescan_path = scripts_dir / "prescan.py"
    render_path = scripts_dir / "render_report.py"

    for script_path in (prescan_path, render_path):
        rel = script_path.relative_to(ROOT).as_posix()
        if not script_path.exists():
            errors.append(f"Missing required skill script: {rel}")
            return
        src = script_path.read_text(encoding="utf-8")
        for phrase in FORBIDDEN_PHRASES:
            if phrase in src:
                errors.append(f"Forbidden phrase '{phrase}' found in {rel}")
        try:
            compile(src, rel, "exec")
            tree = ast.parse(src, filename=rel)
        except SyntaxError as exc:
            errors.append(f"SyntaxError in {rel}: {exc}")
            return

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top not in sys.stdlib_module_names:
                        errors.append(f"Non-stdlib import '{alias.name}' forbidden in {rel}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                top = node.module.split(".")[0]
                if top != "__future__" and top not in sys.stdlib_module_names:
                    errors.append(f"Non-stdlib import '{node.module}' forbidden in {rel}")

    # Functional & security verification of prescan.py on fixtures/fake-secret-demo
    try:
        prescan_mod = _load_module(prescan_path, "project_grill_prescan")
        fixture_dir = ROOT / "fixtures" / "fake-secret-demo"
        bundle = prescan_mod.build_prescan_bundle(fixture_dir)
        dumped = json.dumps(bundle, ensure_ascii=False)

        for leaked in ("sk-fake-demo", "FAKE_DEMO_PASS_123456", "sk-fake-env-only"):
            if leaked in dumped:
                errors.append(f"prescan.py leaked secret value '{leaked}' in JSON output!")

        risks = bundle.get("risk_findings", {})
        if risks.get("hardcoded_secrets", {}).get("total", 0) < 2:
            errors.append("prescan.py failed to detect >= 2 hardcoded secrets in fake-secret-demo.")
        if risks.get("bare_json_loads", {}).get("total", 0) < 1:
            errors.append("prescan.py failed to detect bare json.loads in fake-secret-demo.")
        if risks.get("while_true_no_limit", {}).get("total", 0) < 1:
            errors.append("prescan.py failed to detect while True without limit in fake-secret-demo.")
        if risks.get("sql_concat", {}).get("total", 0) < 1:
            errors.append("prescan.py failed to detect SQL concatenation in fake-secret-demo.")

        # Verify .env* / secrets.json NEVER opened via read_text + edge cases
        with tempfile.TemporaryDirectory() as tmp:
            tmp_proj = Path(tmp) / "中文测试项目"
            shutil.copytree(fixture_dir, tmp_proj, ignore=shutil.ignore_patterns(".env*"))
            sensitive_paths = {
                tmp_proj / ".env",
                tmp_proj / ".env_backup.json",
                tmp_proj / ".envrc.json",
                tmp_proj / "secrets.json",
                tmp_proj / "private.key",
            }
            (tmp_proj / ".env").write_text("LLM_API_KEY=sk-env-secret-should-never-appear-999999\n", encoding="utf-8")
            (tmp_proj / ".env_backup.json").write_text('{"api_key": "backup-secret-value-999999"}', encoding="utf-8")
            (tmp_proj / ".envrc.json").write_text('{"token": "envrc-secret-value-999999"}', encoding="utf-8")
            (tmp_proj / "secrets.json").write_text('{"jwt_secret": "json-secret-value-999999"}', encoding="utf-8")
            (tmp_proj / "private.key").write_text("-----BEGIN PRIVATE KEY-----\n", encoding="utf-8")

            # Synthetic edge-case Python files
            (tmp_proj / "retrieval_service.py").write_text(
                "import json\n"
                "from pathlib import Path\n"
                "LLM_API_KEY = 'abcd_custom_key_1234567890'\n"
                "JWT_SECRET_KEY = 'jwt_secret_key_1234567890'\n"
                "DB_PASSWORD = 'colon:pass_secret_123456'\n"
                "ASYNC_DB = 'postgresql+asyncpg://u:asyncPass_123@127.0.0.1:5432/app'\n"
                "CFG = {'api_key': 'dict_api_secret_123456'}\n"
                "def safe_parse(raw):\n"
                "    try:\n"
                "        return json.loads(raw)\n"
                "    finally:\n"
                "        pass\n"
                "def retry_forever(client):\n"
                "    import time\n"
                "    while True:\n"
                "        time.sleep(1)\n"
                "        client.post('https://example.com')\n"
                "def sql_a(cur, x):\n"
                "    q = f'SELECT * FROM t WHERE id={x}'\n"
                "    cur.execute(q)\n"
                "def sql_b(cur):\n"
                "    q = 'SELECT 1'\n"
                "    cur.execute(q)\n"
                "def non_rag_add(p: Path):\n"
                "    seen = set()\n"
                "    seen.add(p.read_text(encoding='utf-8'))\n",
                encoding="utf-8",
            )
            (tmp_proj / "tests").mkdir()
            (tmp_proj / "tests" / "README.md").write_text("# tests readme\n", encoding="utf-8")

            orig_read_text = Path.read_text

            def guarded_read_text(self: Path, *args, **kwargs):
                if self.resolve() in {p.resolve() for p in sensitive_paths}:
                    raise AssertionError(f"Forbidden read of sensitive file: {self}")
                return orig_read_text(self, *args, **kwargs)

            with mock.patch.object(Path, "read_text", guarded_read_text):
                env_bundle = prescan_mod.build_prescan_bundle(tmp_proj)

            env_dumped = json.dumps(env_bundle, ensure_ascii=False)
            for secret_val in (
                "sk-env-secret-should-never-appear-999999",
                "backup-secret-value-999999",
                "envrc-secret-value-999999",
                "json-secret-value-999999",
                "abcd_custom_key_1234567890",
                "jwt_secret_key_1234567890",
                "colon:pass_secret_123456",
                "asyncPass_123",
                "dict_api_secret_123456",
            ):
                if secret_val in env_dumped:
                    errors.append(f"prescan.py leaked secret value '{secret_val}'!")

            if env_bundle.get("scan_stats", {}).get("skipped_sensitive_files", 0) < 5:
                errors.append("prescan.py did not skip all 5 sensitive files (.env, .env_backup.json, .envrc.json, secrets.json, private.key).")
            if env_bundle.get("testing", {}).get("eval_file_count", 0) != 0:
                errors.append("prescan.py falsely counted retrieval_service.py as an eval file!")
            if env_bundle.get("testing", {}).get("test_file_count", 0) != 0:
                errors.append("prescan.py falsely counted tests/README.md as a test file!")
            rf = env_bundle.get("risk_findings", {})
            if rf.get("hardcoded_secrets", {}).get("total", 0) < 7:
                errors.append("prescan.py missed LLM_API_KEY / JWT_SECRET_KEY / DB_PASSWORD(colon) / postgresql+asyncpg / JSON api_key.")
            if rf.get("bare_json_loads", {}).get("total", 0) < 2:
                errors.append("prescan.py missed json.loads inside try...finally without except.")
            if rf.get("while_true_no_limit", {}).get("total", 0) < 2:
                errors.append("prescan.py missed unbounded while True retry loop with sleep.")
            if rf.get("sql_concat", {}).get("total", 0) != 2:
                errors.append(f"prescan.py sql_concat scope leak (expected 2, got {rf.get('sql_concat', {}).get('total')}).")
            if rf.get("whole_doc_ingest", {}).get("total", 0) != 0:
                errors.append("prescan.py falsely flagged seen.add(path.read_text()) as whole_doc_ingest.")
            if prescan_mod._safe_project_slug("中文测试项目") != "中文测试项目":
                errors.append("prescan.py _safe_project_slug collapsed Chinese project name.")
            if prescan_mod._safe_project_slug("..") != "project":
                errors.append("prescan.py _safe_project_slug allowed '..' traversal.")
    except Exception as exc:
        errors.append(f"prescan.py self-test failed: {exc}")

    # Functional & security verification of render_report.py
    try:
        render_mod = _load_module(render_path, "project_grill_render")
        demo_payload = render_mod.build_demo_payload()
        demo_payload["summary"] += (
            ' <script>alert("xss")</script> '
            'leak1=sk-synthetic-leak-1234567890abcdef '
            'jwt_secret="my_super_jwt_secret_987654" '
            'postgresql+asyncpg://u:dbPass_987654@127.0.0.1:5432/db'
        )
        html_out = render_mod.render_html(demo_payload)

        for leaked in (
            "sk-synthetic-leak-1234567890abcdef",
            "my_super_jwt_secret_987654",
            "dbPass_987654",
            '<script>alert("xss")</script>',
        ):
            if leaked in html_out:
                errors.append(f"render_report.py failed scrubbing/escaping: {leaked}")
        for marker in ("<svg", "data-theme", "源码测谎仪", "一键复制", "3 分钟真实项目介绍口述逐字稿", "面试前 3 天抢救清单"):
            if marker not in html_out:
                errors.append(f"render_report.py output missing expected section marker: {marker}")
        if re.search(
            r"""(?:<(?:script|link|img|iframe)\b[^>]+\b(?:src|href)=["']https?://|@import\s+(?:url\()?["']?https?://|url\(["']?https?://)""",
            html_out,
            re.IGNORECASE,
        ):
            errors.append("render_report.py HTML contains external resource URL (must be offline self-contained).")

        # Verify alias fields, string scope normalization & colon-password scrubbing
        alias_html = render_mod.render_html(
            {
                "project_name": "测试项目",
                "role": "算法转 AI 应用",
                "conclusion": 'DB_PASSWORD="colon:pass_secret_999" 总体可用',
                "scope": {"read": "app.py"},
                "references": [{"label": "RAG", "text": "题库", "url": "https://ai.codenice.cn/interview"}],
            }
        )
        if "colon:pass_secret_999" in alias_html:
            errors.append("render_report.py leaked colon-containing password in conclusion alias.")
        if "算法转 AI 应用" not in alias_html or ">app.py<" not in alias_html or "题库" not in alias_html:
            errors.append("render_report.py failed alias field normalization (role/scope.read/references.text).")
        if ">45%<" in alias_html or ">60%<" in alias_html:
            errors.append("render_report.py fabricated numeric pass_rate when no dimensions were audited.")
        if render_mod._safe_slug("..") != "project" or render_mod._safe_slug("测试项目") != "测试项目":
            errors.append("render_report.py _safe_slug failed Chinese/traversal check.")

        # Verify --project auto code_snippet extraction + secret scrubbing + .env block
        with tempfile.TemporaryDirectory() as rtmp:
            rproj = Path(rtmp) / "sample"
            rproj.mkdir()
            (rproj / "kb.py").write_text(
                "line1\nAPI_KEY = 'sk-should-be-scrubbed-1234567890abcd'\ndef search():\n    return ''\n",
                encoding="utf-8",
            )
            (rproj / ".env").write_text("SECRET=sk-env-must-never-be-read-999999\n", encoding="utf-8")
            if render_mod.extract_code_snippet(rproj, ".env:L1-L2") != "":
                errors.append("render_report.py extract_code_snippet read sensitive .env file!")
            if render_mod.extract_code_snippet(rproj, "../kb.py:L1-L2") != "":
                errors.append("render_report.py extract_code_snippet allowed path traversal!")
            snip = render_mod.extract_code_snippet(rproj, "kb.py:L2-L4")
            if "sk-should-be-scrubbed-1234567890abcd" in snip or "return ''" not in snip:
                errors.append("render_report.py extract_code_snippet failed scrubbing or line extraction!")
    except Exception as exc:
        errors.append(f"render_report.py self-test failed: {exc}")


def check_repo(check_live_links: bool = False) -> list[str]:
    errors: list[str] = []
    md_files = iter_markdown_files()

    if not md_files:
        return ["No Markdown files found in repository."]

    # 1. SKILL.md line count budget
    skill_md = ROOT / "skills" / "project-grill" / "SKILL.md"
    if not skill_md.exists():
        errors.append("Missing required file: skills/project-grill/SKILL.md")
    else:
        skill_lines = skill_md.read_text(encoding="utf-8").splitlines()
        if len(skill_lines) > 80:
            errors.append(f"skills/project-grill/SKILL.md has {len(skill_lines)} lines (max 80).")

    # 2. Required fixture presence
    fixture_app = ROOT / "fixtures" / "fake-secret-demo" / "app.py"
    if not fixture_app.exists():
        errors.append("Missing required fixture: fixtures/fake-secret-demo/app.py")

    # 3. Markdown quality, forbidden phrases & UTM checks
    discovered_site_urls: set[str] = set()
    for md in md_files:
        rel = md.relative_to(ROOT).as_posix()
        raw = md.read_bytes()
        min_bytes = 300 if rel.startswith("fixtures/") else 500
        if len(raw) < min_bytes:
            errors.append(f"Stub/too-short Markdown ({len(raw)}B < {min_bytes}B): {rel}")

        text = raw.decode("utf-8")

        for phrase in FORBIDDEN_PHRASES:
            if phrase in text:
                errors.append(f"Forbidden phrase '{phrase}' found in {rel}")

        for url in URL_PATTERN.findall(text):
            cleaned = url.rstrip(".,;:!?。，；：")
            discovered_site_urls.add(cleaned)
            parsed = urllib.parse.urlparse(cleaned)
            for forbidden_prefix in FORBIDDEN_URL_PREFIXES:
                if parsed.path.startswith(forbidden_prefix):
                    errors.append(f"Forbidden site path '{parsed.path}' in {rel}: {cleaned}")

            qs = urllib.parse.parse_qs(parsed.query)
            if qs.get("utm_source") != ["github"]:
                errors.append(f"Missing/invalid utm_source=github in {rel}: {cleaned}")
            medium = qs.get("utm_medium", [""])[0]
            if medium not in ALLOWED_UTM_MEDIUMS:
                errors.append(f"Invalid utm_medium='{medium}' in {rel}: {cleaned}")
            if qs.get("utm_campaign") != ["ai_project_grill"]:
                errors.append(f"Missing/invalid utm_campaign=ai_project_grill in {rel}: {cleaned}")

            if parsed.path == "/interview":
                module = qs.get("module", [None])[0]
                direction = qs.get("direction", ["ai"])[0]
                if module is not None:
                    if direction == "ai" and module not in AI_MODULES:
                        errors.append(f"Invalid AI interview module='{module}' in {rel}: {cleaned}")
                    elif direction == "backend" and module not in BACKEND_MODULES:
                        errors.append(f"Invalid backend interview module='{module}' in {rel}: {cleaned}")
                    elif direction not in {"ai", "backend"}:
                        errors.append(f"Invalid interview direction='{direction}' in {rel}: {cleaned}")

    # 4. Validate v0.2 Python scripts (stdlib-only + prescan & render self-tests)
    check_skill_scripts(errors)

    # 5. Live link probe (optional)
    if check_live_links and discovered_site_urls:
        probe_urls: set[str] = set()
        for url in discovered_site_urls:
            parsed = urllib.parse.urlparse(url)
            qs = urllib.parse.parse_qs(parsed.query)
            filtered_qs = {k: v for k, v in qs.items() if not k.startswith("utm_")}
            rebuilt = urllib.parse.urlunparse(
                parsed._replace(query=urllib.parse.urlencode(filtered_qs, doseq=True))
            )
            probe_urls.add(rebuilt)

        for probe in sorted(probe_urls):
            req = urllib.request.Request(
                probe,
                method="HEAD",
                headers={"User-Agent": "ai-project-grill-ci/1.0"},
            )
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    if resp.status >= 400:
                        errors.append(f"Live link check HTTP {resp.status}: {probe}")
            except urllib.error.HTTPError as exc:
                errors.append(f"Live link check HTTP {exc.code}: {probe}")
            except Exception as exc:
                errors.append(f"Live link check failed ({exc}): {probe}")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate ai-project-grill repository rules.")
    parser.add_argument(
        "--check-live-links",
        action="store_true",
        help="Probe ai.codenice.cn links with UTM stripped and CI User-Agent.",
    )
    args = parser.parse_args()

    errors = check_repo(check_live_links=args.check_live_links)
    if errors:
        print("check_repo.py FAILED:")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("check_repo.py PASSED (0 errors).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
