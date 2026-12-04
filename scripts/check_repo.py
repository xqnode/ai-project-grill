#!/usr/bin/env python3
"""Repository quality gate for ai-project-grill.

Checks:
1. No empty/stub Markdown files (< 300 bytes for fixtures, < 500 bytes for core docs).
2. SKILL.md line budget (<= 80 lines).
3. No forbidden sales copy, /vip links, /courses/ paid links, or OPENAI_API_KEY.
4. All ai.codenice.cn URLs carry valid UTM parameters (utm_source=github,
   utm_medium in {readme, report, grill}, utm_campaign=ai_project_grill).
5. All /interview URLs use valid module & direction combinations matching the site.
6. Optional --check-live-links probes public URLs with UTM stripped and dedicated CI UA.
"""

from __future__ import annotations

import argparse
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_PHRASES = [
    "购买源码",
    "立即购买",
    "源码商城",
    "OPENAI_API_KEY",
    "OPENAI_BASE_URL",
    "CHAT_MODEL",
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
