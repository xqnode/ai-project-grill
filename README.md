<div align="center">
  <img src="assets/logo.svg" alt="ai-project-grill logo" width="88" height="88" />
  <h1>ai-project-grill</h1>
  <p><strong>AI 应用工程化代码审计与模拟面试拷打 Skill</strong>（触发命令 <code>/project-grill</code>）</p>
  <p>简体中文 | <a href="README.en.md">English</a></p>
  <p>
    <a href="https://github.com/xqnode/ai-project-grill/actions/workflows/ci.yml"><img src="https://github.com/xqnode/ai-project-grill/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT%20%2F%20CC--BY--4.0-22C55E?style=flat-square" alt="License" /></a>
    <a href="#方式-4独立-cli-静态预检与报告渲染"><img src="https://img.shields.io/badge/dependencies-0%20%28stdlib%29-38BDF8?style=flat-square" alt="Dependencies" /></a>
    <a href="#隐私与只读承诺"><img src="https://img.shields.io/badge/mode-read--only-64748B?style=flat-square" alt="Read-Only" /></a>
    <a href="#方式-4独立-cli-静态预检与报告渲染"><img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square" alt="Python 3.10+" /></a>
  </p>
</div>

面向 AI 应用开发工程师的开源 **Agent Skill（`SKILL.md`）+ 0 依赖 Python 静态预检与报告渲染工具**，指向你的本地代码库，5 分钟输出：**8 维 AI 工程化审计 + 基于代码事实的两栏简历改写 + 双难度面试官 3 层连环拷打 + 单文件离线交互式 HTML 复盘报告**。

一句话定位：**提问时像真实技术面试官（不念文件名、不报行号），纠偏时亮出本地源码当「测谎仪」**，适用于社招、校招、实习、技术转岗面试备战，以及 AI 项目上线前的工程短板自检。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/session-dark.png" />
    <img src="assets/session-light.png" alt="ai-project-grill 真实面试与源码测谎仪演示：面试官抛出 RAG 技术点让候选人展开，候选人顺嘴提到未实现的无命中拒答，工具立刻亮出 kb_service.py:L88 戳破并追问补洞方案" width="100%" />
  </picture>
</p>

## 为什么不用普通代码审查或面试 Prompt？

| 维度 | 普通代码审查 Prompt | 纯人工手写简历与背八股 | `ai-project-grill` (`/project-grill`) |
| :--- | :--- | :--- | :--- |
| **工程隐患检出精度** | 大模型容易漏扫文件或编造行号，小模型幻觉明显 | 容易忽略超时、循环上限、SQL 拼接与密钥泄露 | **确定性静态预检 + 8 维标尺**：0 依赖 `prescan.py` 毫秒级扫出精确 `文件:行号`（硬编码密钥自动脱敏），再按需回读核心源码复核 |
| **简历防吹牛边界** | 常把「建议优化方案」直接写进简历，技术面一问就穿 | 容易堆砌功能罗列或凭感觉编造百分比 | **强隔离两栏输出**：严格区分「当前代码真实可写」与「`[暂不可写·需先改代码]`」，严禁编造指标并给出最小补测方法 |
| **模拟面试真实度** | 一轮吐出 10 个问题清单，还带着文件名做代码评审 | 缺少贴合自己真实代码的 L1 → L2 → L3 连续深挖 | **双难度纯净追问 + 源码测谎仪**：一次只抛 1 个问题（不念行号），一旦口述超出源码实现立刻亮出 `文件:行号` 戳破 |
| **复盘与沉淀体验** | 终端翻几屏就找不到重点，考前不知先改哪块 | 零散笔记难以对比整改前后进度 | **单文件离线 HTML 报告**：自动落盘 `~/.project-grill/<项目名>/report.html`（含纯 SVG 8 维雷达图、测谎仪翻车卡、一键复制简历、3 分钟口述稿与 3 天抢救清单） |
| **隐私与仓库安全** | 容易误读 `.env` 并将密钥原文回显在对话里 | 无自动化辅助 | **强制只读与脱敏红线**：绝不读取 `.env*`/私钥，源码硬编码密钥严禁回显原文，绝不污染目标仓库 |

## 工作原理

```mermaid
flowchart TD
    U["用户触发 /project-grill"] --> P["阶段 A: prescan.py 确定性静态预检 (0 依赖 / 自动脱敏)"]
    P --> A["8 维 AI 工程化审计 (附精确 文件:行号 与未覆盖声明)"]
    A --> B["阶段 B: 两栏简历改写 (真实可写 vs 暂不可写)"]
    A --> C["阶段 C: 双难度面试官 L1 → L2 → L3 连环拷打"]
    B --> C
    C --> L{"口述是否超出本地源码?"}
    L -- "是" --> D["触发源码测谎仪: 亮出 文件:行号 现场纠偏"]
    L -- "否" --> E["收口: 评分复盘 + 3 分钟真实口述逐字稿"]
    D --> E
    A --> R["render_report.py (--merge --open)"]
    B --> R
    E --> R
    R --> O["~/.project-grill/<项目名>/report.html (单文件离线交互报告)"]
```

## 10 秒看真实输出

### 1. 静态预检 CLI 实跑（`fixtures/fake-secret-demo`）

直接对仓内自带的脱敏与工程隐患验收夹具运行 `prescan.py`（耗时约 1.3ms，零第三方依赖）：

```bash
python skills/project-grill/scripts/prescan.py fixtures/fake-secret-demo --pretty
```

实际输出节选（硬编码 API Key 与数据库连接密码均已脱敏，绝不回显原文）：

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
    "bare_json_loads": { "total": 1, "items": [{ "file": "app.py", "line": 41, "note": "json.loads 未被 try/except 包裹" }] },
    "while_true_no_limit": { "total": 1, "items": [{ "file": "app.py", "line": 34, "note": "while True 未见 max_steps/步数上限护栏" }] },
    "sql_concat": { "total": 1, "items": [{ "file": "app.py", "line": 24, "note": "SQL 字符串动态拼接（存在注入风险）" }] },
    "llm_http_no_timeout": { "total": 1, "items": [{ "file": "app.py", "line": 16, "note": "OpenAI 未显式设置 timeout" }] }
  }
}
```

### 2. 完整实测样例与离线 HTML 复盘报告预览

以下为用低成本小模型 `qwen3.7-flash` 对真实全栈 AI 项目（FastAPI + Vue 3 + MySQL + Chroma + LangGraph）跑出的完整实测产物：

- [真实 8 维工程审计报告 + 两栏防吹牛简历改写样例](examples/sample-audit-report.md)
- [完整 L1 → L2 → L3 面试官连环拷打对话实录](examples/sample-grill-transcript.md)

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/report-dark.png" />
    <img src="assets/report-light.png" alt="ai-project-grill 交互式 HTML 复盘报告预览：含通过率评级、纯 SVG 8 维雷达图、8 维体检明细与红底源码测谎仪翻车实录卡片" width="100%" />
  </picture>
</p>

## 快速安装与使用

### 方式 1：让 AI 助手自动安装（推荐）

直接复制下面这段话发给 Claude Code、Cursor、Codex CLI、Antigravity、Trae 或 WorkBuddy，让 AI 自动匹配当前客户端目录并完成安装：

```text
请帮我安装 Agent Skill：https://github.com/xqnode/ai-project-grill
优先使用 `npx skills add xqnode/ai-project-grill -g`；若无 Node.js 或执行受阻，请将仓库克隆到临时目录，把其中的 `skills/project-grill` 子目录完整复制到你当前客户端对应的 skills 目录（保留 `SKILL.md`、`references/` 和 `scripts/`）并清理临时目录，不要在当前项目内留下无关文件。安装完成后确认 `SKILL.md` 已就位，并告诉我当前工具的触发方式。
```

### 方式 2：一行命令安装为 Agent Skill

通过 [Agent Skills CLI](https://skills.sh) 一键安装：

```bash
npx skills add xqnode/ai-project-grill
```

需要跨所有项目全局生效可追加 `-g`（`npx skills add xqnode/ai-project-grill -g`）。安装后在你的项目目录对话窗口中输入 `/project-grill` 即可触发。

### 方式 3：手动克隆或客户端界面导入

如果偏好离线安装或手动管理目录，先克隆仓库：

```bash
git clone https://github.com/xqnode/ai-project-grill.git
```

| 客户端 | 推荐安装路径 / 界面导入方式 | 触发方式 |
| :--- | :--- | :--- |
| **Claude Code** | 复制 `skills/project-grill` 到 `~/.claude/skills/project-grill` | 输入 `/project-grill` 或直接对话触发 |
| **Codex CLI / Antigravity / DeepSeek Harness** | 复制 `skills/project-grill` 到 `~/.agents/skills/project-grill`（或 `~/.dsh/skills/`） | 输入 `/project-grill` 或 `$project-grill` |
| **Cursor / Trae** | 复制 `skills/project-grill` 到 `.cursor/skills/` 或 `.trae/skills/`；Trae 支持「设置 → 规则和技能 → 技能 → 导入」 | 在对话窗口发送「用 project-grill 审计并拷打当前项目」 |
| **WorkBuddy** | 复制 `skills/project-grill` 到 `~/.workbuddy/skills/`（Windows 为 `%USERPROFILE%\.workbuddy\skills\`）；或在「技能管理 → 导入本地技能包」导入 | 刷新技能后直接对话触发 |

### 方式 4：独立 CLI 静态预检与报告渲染

仅需 Python 3.10+，零第三方依赖，可单独运行或接入本地自检流程：

```bash
# 1. 运行静态预检并输出紧凑 JSON（加 --save 落盘到 ~/.project-grill/<项目名>/）
python skills/project-grill/scripts/prescan.py /path/to/your-project --pretty

# 2. 一键预览内置 Demo 交互式 HTML 复盘报告
python skills/project-grill/scripts/render_report.py --demo --open
```

如果当前工具暂不支持 `SKILL.md` 目录，直接复制 [prompts/standalone-ide-rule.md](prompts/standalone-ide-rule.md) 粘贴到项目规则文件或对话开头即可降级使用。

## 隐私与只读承诺

- **绝不触碰密钥文件**：严格禁止读取 `.env`、`.env.*`（`.env.example` 模板除外）、`*.pem`、`*.key`、`*secret*`、`*credential*`。
- **绝不回显密钥原文**：业务源码中若存在硬编码 API Key 或数据库连接密码，仅报 `文件:行号 疑似硬编码密钥（已脱敏）`。
- **零污染目标仓库**：绝不修改你的项目代码、`.gitignore` 或 `.git/info/exclude`，所有 JSON、`log.md` 与 `report.html` 均写入 `~/.project-grill/<项目名>/`。

## 适用边界（What it is NOT for）

- **不适合**：纯算法刷题仓库、底层模型预训练/微调框架代码、或纯静态前端页面（无大模型/Agent/RAG/工具调用链路）。
- **不会替你改代码**：本工具坚持只读审计与拷打，不直接改动目标仓库源码；发现短板后给出精确 `文件:行号` 与最小补救清单，由你确认后在开发流程中修复。
- **不会编造业务指标**：缺少离线评测集或压测数据时，简历改写严格保留 `[待补评测脚本后填入实测值]`，不虚构任何百分比。

## 8 维工程审计维度与延伸参考（可选）

<details>
<summary>展开查看 8 维审计要点与对应公开延伸参考</summary>

> 延伸链接指向站内公开工程题库与实战对照章节（公开区登录可读，不强制消费）。

| 审计维度 | 常见工程隐患 | 延伸参考 |
| :--- | :--- | :--- |
| 1. 核心 AI 链路深度 | 单个接口裸调一次大模型，缺少编排与状态流转 | [Agent 架构高频题](https://ai.codenice.cn/interview?module=agent_arch&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) |
| 2. 输出解析与工具容错 | 裸 `json.loads`、无 `max_steps` 死循环、无超时控制 | [Tool Calling 专项题](https://ai.codenice.cn/interview?module=tool_calling&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) |
| 3. 检索与知识落地 | 整篇塞 Prompt、无结构切分、无命中时放任幻觉 | [RAG 基础图文](https://ai.codenice.cn/basics/rag-intro?utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) · [RAG 题库](https://ai.codenice.cn/interview?module=rag&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) |
| 4. 数据与记忆持久化 | 多用户系统用内存字典或无迁移裸 SQLite | [记忆与上下文题库](https://ai.codenice.cn/interview?module=memory&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) · [数据库题库](https://ai.codenice.cn/interview?direction=backend&module=database&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) |
| 5. 流式与人工确认 | 长链路白屏干等、高危写操作无确认或权限隔离 | [AI 工程化题库](https://ai.codenice.cn/interview?module=engineering&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) |
| 6. 评测与可观测性 | 全仓 0 测试样例与离线评测、`print` 代替结构化日志 | [AI 评估专项题](https://ai.codenice.cn/interview?module=evaluation&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) |
| 7. 工程规范与安全底线 | 源码硬编码密钥、缺 `.env.example` 与输入边界校验 | [AI 安全题库](https://ai.codenice.cn/interview?module=security&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) · [接口与鉴权](https://ai.codenice.cn/interview?direction=backend&module=api_auth&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) |
| 8. 业务真实感与场景约束 | 传统 CRUD 旁边生硬贴聊天框，缺少真实业务约束 | [AI Agent 全栈工程实战对照](https://ai.codenice.cn/free/campus-course-agent?utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) · [AI 工程图文](https://ai.codenice.cn/tutorials?utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) |

</details>

## 仓库结构

```text
ai-project-grill/
├── skills/project-grill/
│   ├── SKILL.md                         # Agent Skill 主指令（支持 /project-grill）
│   ├── references/
│   │   ├── audit-rubric.md              # 8 维 AI 工程化审计标尺
│   │   ├── resume-rules.md              # 两栏防吹牛简历改写规范
│   │   ├── grill-protocol.md            # 双难度 3 层拷打 + 源码测谎仪 + 3 分钟口述稿协议
│   │   └── link-map.md                  # 延伸参考链接白名单
│   └── scripts/
│       ├── prescan.py                   # 0 依赖静态预检 CLI（脱敏 + 精确行号）
│       └── render_report.py             # 0 依赖单文件离线交互式 HTML 报告渲染器
├── prompts/
│   └── standalone-ide-rule.md           # 不支持 SKILL.md 客户端的单文件降级规则
├── fixtures/
│   └── fake-secret-demo/                # 脱敏红线与静态预检回归验收夹具
├── examples/
│   ├── sample-audit-report.md           # 真实项目 8 维审计与简历改写实测样例
│   └── sample-grill-transcript.md       # 真实 L1 → L2 → L3 拷打与测谎实录
├── scripts/
│   └── check_repo.py                    # 仓库质量门禁（脱敏、脚本自测、链接与规范校验）
├── assets/                              # 亮/暗模式自适应演示截图
├── llms.txt                             # 面向 AI 检索与 RAG 的机器可读索引
├── README.en.md                         # English documentation
├── LICENSE                              # MIT (scripts & fixtures)
└── LICENSE-DOCS                         # CC-BY-4.0 (skills, prompts & examples)
```

## 关于与协议

- **代码与验收夹具**（`scripts/`、`skills/project-grill/scripts/`、`fixtures/`）：[MIT](LICENSE)
- **规则文档、Skill 与示例**（`skills/` 文档、`prompts/`、`examples/`）：[CC-BY-4.0](LICENSE-DOCS)（欢迎传播与二次改编，请保留署名与本仓链接）
- 本项目由青戈维护，更多 AI 应用工程实践见 [ai.codenice.cn](https://ai.codenice.cn/?utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill)。
