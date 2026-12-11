<div align="center">
  <img src="assets/logo.svg" alt="ai-project-grill logo" width="88" height="88" />
  <h1>ai-project-grill</h1>
  <p><strong>AI Engineering Code Audit &amp; Technical Interview Grill Skill</strong> (command: <code>/project-grill</code>)</p>
  <p><a href="README.md">简体中文</a> | English</p>
  <p>
    <a href="https://github.com/xqnode/ai-project-grill/actions/workflows/ci.yml"><img src="https://github.com/xqnode/ai-project-grill/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT%20%2F%20CC--BY--4.0-22C55E?style=flat-square" alt="License" /></a>
    <a href="#standalone-cli-usage"><img src="https://img.shields.io/badge/dependencies-0%20%28stdlib%29-38BDF8?style=flat-square" alt="Dependencies" /></a>
    <a href="#privacy--read-only-guarantees"><img src="https://img.shields.io/badge/mode-read--only-64748B?style=flat-square" alt="Read-Only" /></a>
    <a href="#quick-install"><img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square" alt="Python 3.10+" /></a>
  </p>
</div>

An open-source **Agent Skill (`SKILL.md`) + zero-dependency Python static prescanner & offline HTML report renderer** for AI application engineering projects. Point it at a local repository (optionally with your resume bullets) for **resume-vs-code claim verification, an 8-dimension engineering audit, a 3-day rescue checklist, two-column resume rewrites, a two-tier L1 → L2 → L3 mock interview, and a self-contained HTML workbench report**.

One-line positioning: **asks questions like a real technical interviewer (no file names or line numbers during questioning), then pulls out your actual `file:line` as a lie detector whenever you overclaim an unimplemented mechanism.**

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/session-dark.png" />
    <img src="assets/session-light.png" alt="ai-project-grill technical interview and source-code lie detector demo" width="100%" />
  </picture>
</p>

## Quick Install

> Prerequisites: Any AI coding agent that supports Agent Skills. Having **Python 3.10+** (zero third-party packages) enables deterministic static prescanning (`prescan.py`) and auto-opened HTML workbench reports (`render_report.py`); without Python, the skill falls back to read-only code review.

### Option 1: Let Your AI Coding Agent Install It (Recommended)

Copy and send this prompt to Claude Code, Cursor, Codex CLI, Antigravity, Trae, or WorkBuddy:

```text
Please install the Agent Skill: https://github.com/xqnode/ai-project-grill
Then tell me how to use it.
```

### Option 2: Install via Agent Skills CLI

Install globally via [Agent Skills CLI](https://skills.sh) (requires Node.js; drop `-g` to install only for the current project):

```bash
npx skills add xqnode/ai-project-grill -g
```

> For tools without `SKILL.md` support (such as web chats or legacy extensions), paste [prompts/standalone-ide-rule.md](prompts/standalone-ide-rule.md) into project rules or the start of a chat. This fallback runs in plain-text mode (no static prescan or HTML report); in web chats, upload or paste your core source files manually.

## How to Use After Installing

### 1. Open Your Target AI Repo and Trigger It

1. Open the **local AI project repository** you want to prepare for interviews in your AI coding client (strictly read-only; your repo is never modified).
2. Type `/project-grill` in chat. If your client does not autocomplete slash commands, send a plain prompt such as `"Use project-grill to audit and grill this repository"`. **When the agent asks for your target role and starting point, the skill is active.**
3. If your chat is opened outside the target repo, include its local path explicitly (for example, `Run /project-grill on /path/to/my-rag-app`). If you want a zero-risk dry run first, clone this repo and point it at `fixtures/fake-secret-demo`.

### 2. Copy-Paste Starter Prompts (Pick Your Scenario)

One message is enough. You can paste your resume bullets directly for line-by-line verification, or audit the repository without a resume.

**Scenario A: Resume-vs-Code Lie Detection + Step-by-Step Audit (Recommended)**

```text
/project-grill
Target role: AI Application Engineer (New Grad / Experienced)
Here are the resume bullets for this project. Verify them against the actual codebase and run the 8-dimension audit first:
- Built a multi-agent workflow with LangGraph featuring tool timeout handling and fallback recovery
- Implemented enterprise RAG with automatic refusal on empty retrieval and measurable recall gains
```

**Scenario B: One-Shot Full Interview Workbench HTML (Fast Pre-Interview Prep)**

```text
/project-grill Generate the complete interview prep package HTML report in one pass using this repo and my resume bullets below (target role: AI Application Engineer):
<paste your project resume bullets here>
```

**Scenario C: Code Audit Only (No Resume Yet)**

```text
/project-grill I am applying for an AI Engineering internship and have not written my resume yet. Start with the 8-dimension audit and a 3-day rescue checklist.
```

**Scenario D: Jump Straight Into the 3-Level Mock Interview**

```text
/project-grill Skip the audit and start the L1 -> L2 -> L3 mock interview directly in Architecture Pressure mode (or Standard Engineering mode) based on this codebase.
```

### 3. What Happens Next (Two Modes)

If you send only `/project-grill`, the skill asks one concise question (target role, optional resume, and starting point) and then follows one of two workflows:

| Mode | When It Runs | What You Experience |
| :--- | :--- | :--- |
| **Step-by-Step Mode** (Default) | Default workflow for iterating on fixes and practicing live answers (even if you paste resume bullets, unless you ask for the one-shot package) | **Stage A (Audit)**: runs deterministic prescan + core code verification, outputs resume red flags, 3-day rescue checklist, and 8-dim summary, opens the initial HTML report, and pauses for your choice.<br>**Stage B (Resume Rewrite)**: produces a strict two-column rewrite ("Verified in Code" vs `[not ready - fix code first]`) and merges into the HTML report.<br>**Stage C (Mock Interview)**: lets you choose **Standard Engineering** or **Architecture Pressure** mode, asks **one question per turn without mentioning file names or line numbers**, and triggers the source-code lie detector with exact `file:line` whenever a claim exceeds the codebase. Ends with a score, review, and a grounded 3-minute project pitch script. |
| **One-Shot Workbench Mode** | Triggered when you explicitly ask for the complete HTML prep package in one pass | Completes prescan, code verification, and completeness validation in a single turn, then opens the full 4-workspace offline HTML report (lie detector cards, 3-day rescue list, resume diff, L1→L3 flashcards, and 3-minute pitch). |

> During the mock interview, reply `"stop and review"` at any time to wrap up the current module and generate feedback.

### 4. Where Reports and Logs Are Saved

All outputs live outside your target repository under your home directory:

```text
~/.project-grill/<project-name>/
├── report.html          # Self-contained offline HTML workbench (auto-opened in your default browser)
├── log.md               # Accumulated mock interview reviews and 3-minute pitch scripts
├── prescan.json         # Redacted deterministic static prescan output
└── report_input.json    # Structured report payload (automatically merged across stages)
```

> On Windows, `~` maps to `%USERPROFILE%` (e.g., `C:\Users\<username>\.project-grill\<project-name>\`). After fixing engineering gaps in your code, run `/project-grill` again to regenerate the report against the updated codebase.

## Output Preview

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/report-dark.png" />
    <img src="assets/report-light.png" alt="ai-project-grill offline interactive HTML interview workbench preview: 4-workspace tabs, resume-vs-code split lie detector with wavy red overclaim highlights, and IDE source-code verification pane" width="100%" />
  </picture>
</p>

Real end-to-end sample outputs (Chinese, code-audit-without-resume + mock interview flow) produced against a full-stack AI project (FastAPI + Vue 3 + MySQL + Chroma + LangGraph):

- [8-dimension engineering audit & two-column resume rewrite sample](examples/sample-audit-report.md)
- [L1 → L2 → L3 mock interview & source-code lie-detector transcript](examples/sample-grill-transcript.md)

## Why Not a Generic Review or Interview Prompt?

| Dimension | Generic Review / Interview Prompt | Manual Prep | `ai-project-grill` (`/project-grill`) |
| :--- | :--- | :--- | :--- |
| **Risk Detection Accuracy** | LLMs miss files or hallucinate line numbers | Easy to overlook missing timeouts, unbounded loops, SQL concat, or leaked secrets | **Deterministic prescan + 8-dim rubric**: stdlib-only `prescan.py` flags exact `file:line` in milliseconds with automatic secret redaction |
| **Resume Integrity** | Mixes unimplemented suggestions into resume bullets | Often lists features or invents percentages | **Claim verification + strict two-column isolation**: flags resume-vs-code mismatches and separates "verified in current code" from `[not ready - fix code first]` |
| **Interview Realism** | Dumps 10 questions at once or reads code line-by-line | Hard to simulate deep L1 → L2 → L3 follow-ups on your own codebase | **One question per turn + source-code lie detector**: no file/line spoilers when asking; immediately cites `file:line` when claims diverge from code |
| **Review Artifact** | Buried in terminal scrollback | Scattered notes | **Single-file offline HTML workbench**: written to `~/.project-grill/<project>/report.html` with SVG 8-dim radar chart, lie-detector cards, one-click resume copy, 3-min pitch script, and 3-day rescue checklist |
| **Repo & Secret Safety** | Risk of reading `.env` or echoing hardcoded keys | N/A | **Strict read-only & redaction**: never reads `.env*` or private keys, never echoes secret literals, never modifies the target repository |

## How It Works

```mermaid
flowchart TD
    U["Trigger /project-grill (repo + optional resume)"] --> P["Static Prescan: prescan.py (0 deps, exact lines, redacted)"]
    P --> M{"Select Mode"}
    M -- "One-Shot Package" --> F["Code Verification + Full 4-Workspace JSON (--strict)"]
    M -- "Step-by-Step" --> A["Stage A: Resume Lie Check + 8-Dim Audit + 3-Day Rescue"]
    A --> B["Stage B: Two-Column Resume Rewrite (Verified vs Fix-First)"]
    A --> C["Stage C: Two-Tier L1 -> L2 -> L3 Technical Interview Drill"]
    B --> C
    C --> L{"Claim exceeds local code?"}
    L -- "Yes" --> D["Source-Code Lie Detector: cite exact file:line & require grounded answer"]
    L -- "No" --> E["Wrap-up: score + grounded 3-min pitch script + append log.md"]
    D --> E
    F --> R["render_report.py (--project auto-extracts redacted code snippets --open)"]
    A --> R
    B --> R
    E --> R
    R --> O["~/.project-grill/<project>/report.html (offline self-contained workbench)"]
```

## Standalone CLI Usage

Requires Python 3.10+ with zero third-party packages (**on macOS / Linux, use `python3` if `python` is not available**). Run from the root of a cloned `ai-project-grill` repository (or point to the installed `scripts/` path under your skills folder):

```bash
# 1. Run deterministic static prescan (add --save to write ~/.project-grill/<project>/prescan.json)
python skills/project-grill/scripts/prescan.py /path/to/your-project --pretty

# 2. Preview the offline interactive HTML workbench with bundled demo data
python skills/project-grill/scripts/render_report.py --demo --open

# 3. Inspect the JSON schema expected by render_report.py
python skills/project-grill/scripts/render_report.py --print-schema
```

> Note: `prescan.py` produces the static evidence bundle used by the agent during code verification. `render_report.py` expects the structured review JSON matching `--print-schema` (combined with `--project <repo>` to extract redacted code snippets), rather than raw `prescan.json` directly.

<details>
<summary>View sample redacted output from running <code>prescan.py</code> on <code>fixtures/fake-secret-demo</code></summary>

```bash
python skills/project-grill/scripts/prescan.py fixtures/fake-secret-demo --pretty
```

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

</details>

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
