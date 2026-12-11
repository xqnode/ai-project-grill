<div align="center">
  <img src="assets/logo.svg" alt="ai-project-grill logo" width="88" height="88" />
  <h1>ai-project-grill</h1>
  <p><strong>AI Engineering Code Audit &amp; Technical Interview Grill Skill</strong> (command: <code>/project-grill</code>)</p>
  <p><a href="README.md">简体中文</a> | English</p>
  <p>
    <a href="https://github.com/xqnode/ai-project-grill/actions/workflows/ci.yml"><img src="https://github.com/xqnode/ai-project-grill/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT%20%2F%20CC--BY--4.0-22C55E?style=flat-square" alt="License" /></a>
    <a href="#option-4-standalone-cli-prescan--report-renderer"><img src="https://img.shields.io/badge/dependencies-0%20%28stdlib%29-38BDF8?style=flat-square" alt="Dependencies" /></a>
    <a href="#privacy--read-only-guarantees"><img src="https://img.shields.io/badge/mode-read--only-64748B?style=flat-square" alt="Read-Only" /></a>
    <a href="#option-4-standalone-cli-prescan--report-renderer"><img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square" alt="Python 3.10+" /></a>
  </p>
</div>

An open-source **Agent Skill (`SKILL.md`) + zero-dependency Python static prescanner & offline HTML report renderer** for AI application engineering projects. Point it at a local repository to get an **8-dimension engineering audit, evidence-grounded two-column resume rewrite, two-tier 3-level technical interview drill with a source-code lie detector, and a self-contained HTML review report**.

One-line positioning: **asks questions like a real technical interviewer (no file names or line numbers during questioning), then pulls out your actual `file:line` as a lie detector whenever you overclaim an unimplemented mechanism.**

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/session-dark.png" />
    <img src="assets/session-light.png" alt="ai-project-grill technical interview and source-code lie detector demo" width="100%" />
  </picture>
</p>

## Why Not a Generic Review or Interview Prompt?

| Dimension | Generic Review / Interview Prompt | Manual Prep | `ai-project-grill` (`/project-grill`) |
| :--- | :--- | :--- | :--- |
| **Risk Detection Accuracy** | LLMs miss files or hallucinate line numbers | Easy to overlook missing timeouts, unbounded loops, SQL concat, or leaked secrets | **Deterministic prescan + 8-dim rubric**: stdlib-only `prescan.py` flags exact `file:line` in milliseconds with automatic secret redaction |
| **Resume Integrity** | Mixes unimplemented suggestions into resume bullets | Often lists features or invents percentages | **Strict two-column isolation**: separates "verified in current code" from `[not ready - fix code first]` with zero fabricated metrics |
| **Interview Realism** | Dumps 10 questions at once or reads code line-by-line | Hard to simulate deep L1 → L2 → L3 follow-ups on your own codebase | **One question per turn + source-code lie detector**: no file/line spoilers when asking; immediately cites `file:line` when claims diverge from code |
| **Review Artifact** | Buried in terminal scrollback | Scattered notes | **Single-file offline HTML report**: written to `~/.project-grill/<project>/report.html` with SVG 8-dim radar chart, lie-detector cards, one-click resume copy, 3-min pitch script, and 3-day rescue checklist |
| **Repo & Secret Safety** | Risk of reading `.env` or echoing hardcoded keys | N/A | **Strict read-only & redaction**: never reads `.env*` or private keys, never echoes secret literals, never modifies the target repository |

## How It Works

```mermaid
flowchart TD
    U["Trigger /project-grill"] --> P["Stage A: prescan.py deterministic static scan (0 deps, redacted)"]
    P --> A["8-Dimension AI Engineering Audit (file:line evidence + uncovered scope)"]
    A --> B["Stage B: Two-Column Resume Rewrite (Verified vs Fix-Code-First)"]
    A --> C["Stage C: Two-Tier L1 -> L2 -> L3 Technical Interview Drill"]
    B --> C
    C --> L{"Claim exceeds local code?"}
    L -- "Yes" --> D["Source-Code Lie Detector: cite exact file:line & require grounded answer"]
    L -- "No" --> E["Wrap-up: score + grounded 3-min project pitch script"]
    A --> R["render_report.py (--merge --open)"]
    B --> R
    E --> R
    R --> O["~/.project-grill/<project>/report.html (offline self-contained report)"]
```

## Quick Output Preview (`prescan.py`)

Run the zero-dependency prescanner against the bundled synthetic fixture (`fixtures/fake-secret-demo`):

```bash
python skills/project-grill/scripts/prescan.py fixtures/fake-secret-demo --pretty
```

Excerpt of actual output (hardcoded keys and DB URI passwords are automatically redacted):

```json
{
  "project_name": "fake-secret-demo",
  "testing": { "test_file_count": 0, "eval_file_count": 0 },
  "env_check": { "has_env_example": false },
  "risk_findings": {
    "hardcoded_secrets": {
      "total": 2,
      "items": [
        { "file": "app.py", "line": 11, "kind": "api_key_literal", "note": "疑似硬编码密钥（已脱敏，严禁回显原文）" },
        { "file": "app.py", "line": 14, "kind": "db_uri_password", "note": "疑似硬编码密钥（已脱敏，严禁回显原文）" }
      ]
    },
    "bare_json_loads": { "total": 1, "items": [{ "file": "app.py", "line": 41 }] },
    "while_true_no_limit": { "total": 1, "items": [{ "file": "app.py", "line": 34 }] },
    "sql_concat": { "total": 1, "items": [{ "file": "app.py", "line": 24 }] },
    "llm_http_no_timeout": { "total": 1, "items": [{ "file": "app.py", "line": 16 }] }
  }
}
```

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/report-dark.png" />
    <img src="assets/report-light.png" alt="ai-project-grill offline interactive HTML review report preview" width="100%" />
  </picture>
</p>

## Installation & Usage

### Option 1: Let Your AI Coding Agent Install It (Recommended)

Copy and send this prompt to Claude Code, Cursor, Codex CLI, Antigravity, Trae, or WorkBuddy to auto-detect your client's skills directory and install it:

```text
Install the Agent Skill from https://github.com/xqnode/ai-project-grill.
Prefer `npx skills add xqnode/ai-project-grill -g`; if Node.js is unavailable or the command cannot run non-interactively, clone the repo into a temporary directory, copy the `skills/project-grill` folder (keeping `SKILL.md`, `references/`, and `scripts/`) into the skills directory for your current client, and remove the temporary clone so my workspace stays clean. Verify `SKILL.md` is in place and tell me how to trigger `/project-grill`.
```

### Option 2: Install via Agent Skills CLI

```bash
npx skills add xqnode/ai-project-grill
```

Add `-g` for global availability across projects, then invoke `/project-grill` inside any AI application repository.

### Option 3: Manual Clone or Client Import

```bash
git clone https://github.com/xqnode/ai-project-grill.git
```

Copy `skills/project-grill` into your host's skills directory:
- **Claude Code**: `~/.claude/skills/project-grill`
- **Codex CLI / Antigravity / DeepSeek Harness**: `~/.agents/skills/project-grill` (or `~/.dsh/skills/project-grill`)
- **Cursor / Trae / WorkBuddy**: `.cursor/skills/`, `.trae/skills/`, or `~/.workbuddy/skills/`

For clients without `SKILL.md` support, paste [prompts/standalone-ide-rule.md](prompts/standalone-ide-rule.md) into project rules or the start of a chat.

### Option 4: Standalone CLI Prescan & Report Renderer

Requires Python 3.10+ with zero third-party packages:

```bash
# Run deterministic static prescan
python skills/project-grill/scripts/prescan.py /path/to/your-project --pretty

# Preview the offline interactive HTML report with bundled demo data
python skills/project-grill/scripts/render_report.py --demo --open
```

## Privacy & Read-Only Guarantees

- Never reads `.env`, `.env.*` (except `.env.example` templates), `*.pem`, `*.key`, `*secret*`, or `*credential*`.
- Never echoes suspected hardcoded secret values in JSON, chat output, logs, or HTML reports.
- Never modifies target repository files, `.gitignore`, or `.git/info/exclude`; all generated artifacts are written under `~/.project-grill/<project>/`.

## What It Is NOT For

- Not designed for pure algorithm-practice repos, LLM pre-training/fine-tuning frameworks, or static frontend sites with no AI/Agent/RAG workflow.
- Does not auto-edit your project code; it produces read-only `file:line` evidence and prioritized remediation actions.
- Never fabricates quantitative metrics when offline eval scripts or benchmarks are absent.

## Repository Layout

```text
ai-project-grill/
├── skills/project-grill/
│   ├── SKILL.md                         # Main Agent Skill instructions (/project-grill)
│   ├── references/                      # 8-dim audit rubric, resume rules, grill protocol, link map
│   └── scripts/
│       ├── prescan.py                   # Zero-dependency static prescanner (redacted JSON)
│       └── render_report.py             # Zero-dependency offline interactive HTML report renderer
├── prompts/standalone-ide-rule.md       # Single-file fallback rule
├── fixtures/fake-secret-demo/           # Synthetic redaction & prescan regression fixture
├── examples/                            # Real audit report & L1->L3 interview transcript samples
├── scripts/check_repo.py                # Repository quality & security gate
├── assets/                              # Light/dark adaptive preview screenshots
├── llms.txt                             # Machine-readable index for AI retrieval / RAG
├── LICENSE                              # MIT (scripts & fixtures)
└── LICENSE-DOCS                         # CC-BY-4.0 (skills, prompts & examples)
```

## License

- Scripts & fixtures (`scripts/`, `skills/project-grill/scripts/`, `fixtures/`): [MIT](LICENSE)
- Skill docs, prompts & examples (`skills/` docs, `prompts/`, `examples/`): [CC-BY-4.0](LICENSE-DOCS)
