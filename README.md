<div align="center">
  <img src="assets/logo.svg" alt="ai-project-grill logo" width="88" height="88" />
  <h1>ai-project-grill</h1>
  <p><strong>AI 应用工程化代码审计与模拟面试拷打 Skill</strong>（触发命令 <code>/project-grill</code>）</p>
  <p>简体中文 | <a href="README.en.md">English</a></p>
  <p>
    <a href="https://github.com/xqnode/ai-project-grill/actions/workflows/ci.yml"><img src="https://github.com/xqnode/ai-project-grill/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT%20%2F%20CC--BY--4.0-22C55E?style=flat-square" alt="License" /></a>
    <a href="#独立-cli-用法"><img src="https://img.shields.io/badge/dependencies-0%20%28stdlib%29-38BDF8?style=flat-square" alt="Dependencies" /></a>
    <a href="#隐私与只读承诺"><img src="https://img.shields.io/badge/mode-read--only-64748B?style=flat-square" alt="Read-Only" /></a>
    <a href="#快速安装"><img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square" alt="Python 3.10+" /></a>
  </p>
</div>

面向 AI 应用开发工程师的开源 **Agent Skill（`SKILL.md`）+ 0 依赖 Python 静态预检与报告渲染工具**。指向本地项目代码（可选附带简历），完成**简历逐句测谎、8 维工程审计、面试前 3 天抢救清单、防吹牛简历改写、双难度 3 层模拟拷打**，并输出单文件离线 HTML 作战台报告。

一句话定位：**提问时像真实技术面试官（不念文件名、不报行号），纠偏时亮出本地源码当「测谎仪」**，适用于社招、校招、实习、技术转岗面试备战，以及 AI 项目上线前的工程短板自检。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/session-dark.png" />
    <img src="assets/session-light.png" alt="ai-project-grill 真实面试与源码测谎仪演示：面试官抛出 RAG 技术点让候选人展开，候选人顺嘴提到未实现的无命中拒答，工具立刻亮出 kb_service.py:L88 戳破并追问补洞方案" width="100%" />
  </picture>
</p>

## 快速安装

> 前置环境：安装到支持 Agent Skills 的 AI 编程工具即可使用；本机安装 **Python 3.10+**（零第三方依赖）后可自动启用确定性静态预检（`prescan.py`）与弹窗 HTML 作战台报告（`render_report.py`），无 Python 时会自动降级为只读代码审阅。

### 方式 1：让 AI 助手自动安装（推荐）

直接复制下面这段话发给 Claude Code、Cursor、Codex CLI、Antigravity、Trae 或 WorkBuddy：

```text
请帮我安装 Agent Skill：https://github.com/xqnode/ai-project-grill
然后告诉我怎么使用。
```

### 方式 2：一行命令安装

通过 [Agent Skills CLI](https://skills.sh) 全局安装（需本机已装 Node.js；去掉 `-g` 则仅对当前项目生效）：

```bash
npx skills add xqnode/ai-project-grill -g
```

> 若当前工具暂不支持 `SKILL.md`（如网页端 AI 或旧版插件），可复制 [prompts/standalone-ide-rule.md](prompts/standalone-ide-rule.md) 粘贴到项目规则或对话开头使用。该降级版为纯文本对话模式（不含静态预检与 HTML 报告）；网页端使用需手动上传或粘贴核心源码文件。

## 装完之后怎么用

### 1. 打开待审项目并触发

1. 用你的 AI 编程工具打开**准备用来面试的本地 AI 项目目录**（全程只读，不会改动你的任何代码）。
2. 在对话窗口输入 `/project-grill` 即可触发；如果你的客户端不支持 `/` 补全，直接发自然语言（例如「用 `project-grill` 审计并拷打当前项目」）同样生效。**只要 AI 回复询问你的目标岗位和起点，就说明已经安装生效。**
3. 如果当前窗口不在目标项目根目录里，在消息中写明本地路径即可（例如 `帮我用 project-grill 审一下 D:\projects\my-rag-app`）；手头暂未准备项目时，也可克隆本仓后指向自带靶场 `fixtures/fake-secret-demo` 先跑一遍体验。

### 2. 直接复制一条开场指令（按场景选）

你只需要发 **1 条消息**，可以把简历里的项目描述直接贴进去，也可以只审代码不贴简历。

**场景 A：带简历做逐句测谎 + 分步体检（推荐，最贴近真实面试）**

```text
/project-grill
目标岗位：AI 应用开发（校招 / 社招 / 转岗）
这是我简历上对当前项目的描述，先对照本地代码逐句测谎并做 8 维体检：
- 基于 LangGraph 搭建多 Agent 编排链路，支持工具调用异常兜底与超时控制
- 构建企业知识库 RAG 检索，无命中时自动拒答，回答准确率显著提升
```

> 简历文字直接粘贴进对话框，或写明本地简历路径（如 `简历在 D:\docs\resume.md`）都可以。

**场景 B：一键生成完整求职通关包 HTML（面试前突击 / 赶时间）**

```text
/project-grill 请基于当前项目和下面这段简历，一键生成完整求职通关包 HTML 报告（目标岗位：AI 应用开发社招）：
<粘贴你的项目简历条目>
```

> 明确要求「一键生成完整通关包 HTML」时，会一轮跑完静态预检、源码核验和完整性自检，直接生成包含 4 个工作区的离线 HTML 作战台并在浏览器弹出。

**场景 C：还没写简历，先给项目做工程体检**

```text
/project-grill 我准备投 AI 应用开发实习，还没写简历，先帮我做 8 维工程体检和面试前 3 天最小抢救清单。
```

**场景 D：跳过体检，直接开模拟面试 3 层拷打**

```text
/project-grill 跳过体检，直接进入模拟面试 3 层拷打，选架构压力面（或常规工程面），盯着这个项目的真实代码问我。
```

### 3. 触发后的真实交互节奏

如果你直接只输入了 `/project-grill`，AI 会先问你 1 轮极简确认（目标岗位、是否附带简历、选哪个起点），随后按以下两种模式之一推进：

| 使用模式 | 什么时候走它 | 你会经历什么 |
| :--- | :--- | :--- |
| **默认分步模式**（边看边改边练） | 未要求一键出全量，或想逐阶段深挖（哪怕首条贴了简历，只要没喊一键全量，仍默认走分步） | **① 阶段 A 体检**：先跑静态预检再回读核心源码，只输出「简历红灯 + 面试前 3 天最小抢救清单 + 8 维简表」并打开初始 HTML，**本轮停住**等你确认下一步。<br>**② 阶段 B 简历改写**：按「当前代码真实可写」与「`[暂不可写·需先改代码]`」两栏对照改写，同步更新 HTML。<br>**③ 阶段 C 模拟拷打**：先选「常规工程面」或「架构压力面」，之后**每次只抛 1 个问题且不念文件名/行号**；一旦你口述超出代码实现，立刻触发源码测谎仪亮出 `文件:行号` 戳破。结束 1 个模块后输出评分复盘 + 3 分钟口述逐字稿并更新报告。 |
| **一键完整通关包模式**（面试前速出材料） | 首条消息明确要求「一键生成完整通关包 HTML」 | 一轮完成静态预检、源码核验与完整性自检，不拉锯对话，直接输出精简结论并弹出完整 4 工作区 HTML 作战台（源码测谎仪、3 天抢救清单、防吹牛简历改写、L1→L3 追问翻转卡与 3 分钟口述稿）。 |

> 模拟面试中如果你想随时喊停、换题或看复盘，直接回复「结束本轮并给复盘」即可。

### 4. 生成的报告与记录在哪里

整个过程**绝不修改你的项目目录**（不碰源码，也不改 `.gitignore`）。所有产物统一落在用户主目录：

```text
~/.project-grill/<你的项目名>/
├── report.html          # 单文件离线交互式作战台报告（生成后自动调用默认浏览器打开）
├── log.md               # 模拟面试复盘与 3 分钟真实口述逐字稿累积记录
├── prescan.json         # 确定性静态预检结果（已脱敏）
└── report_input.json    # 报告结构化数据（后续分步追加时自动合并历史记录）
```

> Windows 下 `~` 等价于 `%USERPROFILE%`（即 `C:\Users\<用户名>\.project-grill\<你的项目名>\`）。改完代码短板后，在项目里重新运行一次 `/project-grill`，报告会按最新源码重新生成，方便核对抢救前后差异。

## 实测效果预览

以下为用低成本小模型 `qwen3.7-flash` 对真实全栈 AI 项目（FastAPI + Vue 3 + MySQL + Chroma + LangGraph）在**无简历纯体检 + 模拟拷打**场景下的完整实测记录：

- [真实 8 维工程审计报告 + 两栏防吹牛简历改写样例](examples/sample-audit-report.md)
- [完整 L1 → L2 → L3 面试官连环拷打与源码测谎对话实录](examples/sample-grill-transcript.md)

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/report-dark.png" />
    <img src="assets/report-light.png" alt="ai-project-grill 交互式 HTML 求职作战台预览：含 4 工作区导航（简历测谎台、3 天止血板、L1→L3 拷打舱、口述稿与底座）、简历初筛 vs 源码深挖评分、左栏简历红波浪虚词标红与右栏 IDE 真实源码取证窗" width="100%" />
  </picture>
</p>

## 为什么不用普通代码审查或面试 Prompt？

| 维度 | 普通代码审查 Prompt | 纯人工手写简历与背八股 | `ai-project-grill` (`/project-grill`) |
| :--- | :--- | :--- | :--- |
| **工程隐患检出精度** | 大模型容易漏扫文件或编造行号，小模型幻觉明显 | 容易忽略超时、循环上限、SQL 拼接与密钥泄露 | **确定性静态预检 + 8 维标尺**：0 依赖 `prescan.py` 毫秒级扫出精确 `文件:行号`（硬编码密钥自动脱敏），再按需回读核心源码复核 |
| **简历防吹牛边界** | 常把「建议优化方案」直接写进简历，技术面一问就穿 | 容易堆砌功能罗列或凭感觉编造百分比 | **简历逐句测谎 + 两栏隔离**：先逐句核对简历和源码差距，再严格区分「当前代码真实可写」与「`[暂不可写·需先改代码]`」，严禁编造指标 |
| **模拟面试真实度** | 一轮吐出 10 个问题清单，还带着文件名做代码评审 | 缺少贴合自己真实代码的 L1 → L2 → L3 连续深挖 | **双难度纯净追问 + 源码测谎仪**：一次只抛 1 个问题（不念行号），一旦口述超出源码实现立刻亮出 `文件:行号` 戳破 |
| **复盘与沉淀体验** | 终端翻几屏就找不到重点，面试前不知先改哪块 | 零散笔记难以对比整改前后进度 | **单文件离线 HTML 作战台**：落盘 `~/.project-grill/<项目名>/report.html`（含纯 SVG 8 维雷达图、测谎仪翻车卡、一键复制简历、3 分钟口述稿与 3 天抢救清单） |
| **隐私与仓库安全** | 容易误读 `.env` 并将密钥原文回显在对话里 | 无自动化辅助 | **强制只读与脱敏红线**：绝不读取 `.env*`/私钥，源码硬编码密钥严禁回显原文，绝不污染目标仓库 |

## 工作原理

```mermaid
flowchart TD
    U["用户触发 /project-grill（项目目录 + 可选简历）"] --> P["静态预检: prescan.py（0 依赖 / 精确行号 / 自动脱敏）"]
    P --> M{"选择运行节奏"}
    M -- "一键完整通关包" --> F["源码核验 + 组装全量 4 工作区 JSON（--strict 自检）"]
    M -- "默认分步模式" --> A["阶段 A: 简历逐句测谎 + 8 维审计 + 面试前 3 天最小抢救"]
    A --> B["阶段 B: 两栏防吹牛简历改写（真实可写 vs 暂不可写）"]
    A --> C["阶段 C: 双难度面试官 L1 → L2 → L3 连环拷打"]
    B --> C
    C --> L{"口述是否超出本地源码?"}
    L -- "是" --> D["触发源码测谎仪: 亮出 文件:行号 现场纠偏"]
    L -- "否" --> E["收口: 评分复盘 + 3 分钟真实口述逐字稿 + 写入 log.md"]
    D --> E
    F --> R["render_report.py（--project 自动抽脱敏代码片段 --open）"]
    A --> R
    B --> R
    E --> R
    R --> O["~/.project-grill/<项目名>/report.html（单文件离线交互作战台）"]
```

## 独立 CLI 用法

如果你希望不经过 AI 对话、单独体验或接入仓内的零依赖 Python 脚本（仅需 Python 3.10+；**macOS / Linux 如无 `python` 命令请改用 `python3`**），请先克隆本仓库并在**本仓库根目录**下执行（如已通过方式 1/2 安装，也可替换为对应 skills 目录下的脚本路径）：

```bash
# 1. 对任意本地项目跑静态预检（输出脱敏 JSON；加 --save 落盘到 ~/.project-grill/<项目名>/prescan.json）
python skills/project-grill/scripts/prescan.py /path/to/your-project --pretty

# 2. 用内置 Demo 数据一键预览单文件离线 HTML 作战台
python skills/project-grill/scripts/render_report.py --demo --open

# 3. 查看 render_report.py 的完整输入 JSON 结构（自定义脚本接入时使用）
python skills/project-grill/scripts/render_report.py --print-schema
```

> 说明：`prescan.py` 输出的是静态风险与结构证据包，由 Agent 结合源码核验后组装成完整 `report_input.json` 再交给 `render_report.py --project <目标项目目录> --input <json> --open` 渲染；两者不是直接管道串联关系。

<details>
<summary>展开查看对自带测试夹具 <code>fixtures/fake-secret-demo</code> 运行 <code>prescan.py</code> 的真实脱敏输出（约 1.3ms）</summary>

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
    "bare_json_loads": { "total": 1, "items": [{ "file": "app.py", "line": 41, "note": "json.loads 未被 try/except 包裹" }] },
    "while_true_no_limit": { "total": 1, "items": [{ "file": "app.py", "line": 34, "note": "while True 未见 max_steps/步数上限护栏" }] },
    "sql_concat": { "total": 1, "items": [{ "file": "app.py", "line": 24, "note": "SQL 字符串动态拼接（存在注入风险）" }] },
    "llm_http_no_timeout": { "total": 1, "items": [{ "file": "app.py", "line": 16, "note": "OpenAI 未显式设置 timeout" }] }
  }
}
```

</details>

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

> 延伸链接指向站内公开工程题库与免费实战对照章节（公开区与试读节登录可读，进阶解析与完整源码按站内规则开放，不强制消费）。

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
