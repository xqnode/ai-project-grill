# ai-project-grill

> **你用 AI 写完了项目，但面试官追问三句就露馅？**
> 指向你的本地代码库，5 分钟拿到：**8 维毕设味体检报告 + 基于代码事实的简历改写 + 面试官 3 层连环拷打**。

面向在校生与准初级 AI 应用开发求职者——**提问时像真实面试官（不念文件名、不报行号），纠偏时亮出本地源码当“测谎仪”**，考前帮你把牛皮戳破、把短板补齐。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/session-dark.png" />
    <img src="assets/session-light.png" alt="ai-project-grill 真实面试与源码测谎仪演示：面试官先抛出 RAG 技术点让候选人展开，候选人顺嘴提到未实现的无命中拒答，工具立刻亮出 kb_service.py:L88 戳破并追问补洞方案" width="100%" />
  </picture>
</p>

---

## 一、核心解决什么问题

| 常见困境 | `ai-project-grill` 怎么帮你解决 |
| :--- | :--- |
| 用 AI 糊完项目，看着能跑但一问架构全是坑 | **8 维反毕设味体检**：从工具容错、RAG 无命中兜底、持久化、流式与人工确认、评测、安全底线逐项核查，每条锚定真实 `文件:行号` |
| 简历只会写“接入大模型实现智能问答”，初筛直接被刷 | **基于真实代码的简历改写**：把功能罗列改成工程叙事，**严禁编造百分比**，缺实测数据时明确标注补测动作 |
| 背了八股但不会结合自己项目答二面/三面深挖 | **面试官 3 层连环拷打**：L1 选型 → L2 异常与边界 → L3 评测与成本；先让你答、不提前剧透，卡壳收窄方向，复盘留痕至 `~/.project-grill/` |

---

## 二、快速安装与使用

### 方式 1：一行命令安装（推荐）

```bash
npx skills add xqnode/ai-project-grill
```

需要跨所有项目全局生效可追加 `-g`（`npx skills add xqnode/ai-project-grill -g`）。安装后在你的项目目录对话窗口中输入 `/project-grill` 即可触发。

### 方式 2：手动克隆或客户端界面导入（Trae / WorkBuddy / DeepSeek Harness）

如果没有 Node.js 环境，或偏好按客户端目录手动放置，先克隆仓库：

```bash
git clone https://github.com/xqnode/ai-project-grill.git
```

| 客户端 | 推荐安装路径 / 界面导入方式 | 触发方式 |
| :--- | :--- | :--- |
| **DeepSeek Harness (`dsh`)** | 复制 `skills/project-grill` 到 `~/.dsh/skills/`（或 `~/.agents/skills/`），放入即热加载 | 输入 `/project-grill` 或直接说“用 project-grill 体检当前项目” |
| **Trae** | 复制 `skills/project-grill` 到项目 `.trae/skills/`；或在「设置 → 规则和技能 → 技能 → 导入」选中该文件夹 | 在 AI 对话窗口直接发送“用 project-grill 体检并拷打当前项目” |
| **WorkBuddy** | 复制 `skills/project-grill` 到 `~/.workbuddy/skills/`（Windows 为 `%USERPROFILE%\.workbuddy\skills\`）；或在「技能管理 → 导入本地技能包」导入 | 刷新技能后直接对话触发 |
| **Claude Code / Codex / Cursor / Antigravity** | 复制 `skills/project-grill` 到 `~/.agents/skills/` 或 `~/.claude/skills/` | 输入 `/project-grill` 或直接对话触发 |

### 方式 3：单文件降级规则（不支持 Skill 目录的工具 / 网页端）

如果当前工具暂不支持 `SKILL.md` 目录，直接复制 [prompts/standalone-ide-rule.md](prompts/standalone-ide-rule.md) 粘贴到项目规则文件或对话开头即可使用。

> **隐私与只读承诺**：本技能严格禁止读取 `.env*` 与私钥文件；若源码中存在硬编码密钥，仅报 `文件:行号` 且绝不回显密钥原文；绝不修改你的项目代码或 `.gitignore`，复盘日志仅写入 `~/.project-grill/<项目名>/log.md`。

---

## 三、10 秒预览真实输出（`qwen3.7-flash` 实测）

不想立刻安装？先看用低成本小模型 **`qwen3.7-flash`** 对真实全栈 AI 项目（FastAPI + Vue 3 + MySQL + Chroma + LangGraph）跑出的实测样例：

- [真实 8 维体检报告 + 两栏防吹嘘简历改写样例](examples/sample-audit-report.md)
- [完整 L1 → L2 → L3 面试官连环拷打对话实录](examples/sample-grill-transcript.md)

---

## 四、不想立刻运行？先看 8 大高频短板与工程化对照

如果你正在对照排查自己的 AI 项目，可以直接参考这份工程化满分对照与公开补救表：

- **完整工程化实战对照**：[校园课程智能助手（含鉴权、持久化、SSE、RAG 与多轮澄清）](https://ai.codenice.cn/free/campus-course-agent?utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill)

| 体检维度 | 常见毕设味信号 | 延伸参考 |
| :--- | :--- | :--- |
| 1. 核心 AI 链路深度 | 单个接口裸调一次大模型 | [Agent 架构高频题](https://ai.codenice.cn/interview?module=agent_arch&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) |
| 2. 输出解析与工具容错 | 裸 `json.loads`、无 `max_steps` 死循环 | [Tool Calling 专项题](https://ai.codenice.cn/interview?module=tool_calling&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) |
| 3. 检索与知识落地 | 整篇塞 Prompt、无命中时胡说八道 | [RAG 基础入门图文](https://ai.codenice.cn/basics/rag-intro?utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) · [RAG 题库](https://ai.codenice.cn/interview?module=rag&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) |
| 4. 数据与记忆持久化 | 多用户系统用内存字典或裸 SQLite | [记忆与上下文题库](https://ai.codenice.cn/interview?module=memory&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) · [数据库题库](https://ai.codenice.cn/interview?direction=backend&module=database&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) |
| 5. 流式与人工确认 | 白屏干等 20 秒、高危操作无确认 | [AI 工程化题库](https://ai.codenice.cn/interview?module=engineering&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) |
| 6. 评测与可观测性 | 0 测试样例，全靠手动问两次 | [AI 评估专项题](https://ai.codenice.cn/interview?module=evaluation&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) |
| 7. 工程规范与安全底线 | 源码硬编码密钥、无输入校验 | [AI 安全题库](https://ai.codenice.cn/interview?module=security&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) · [接口与鉴权](https://ai.codenice.cn/interview?direction=backend&module=api_auth&utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) |
| 8. 业务真实感 | 传统 CRUD 旁边生硬贴聊天框 | [AI 工程基础与框架图文](https://ai.codenice.cn/tutorials?utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill) |

---

## 关于与协议

- **开源协议**：
  - 校验脚本与验收夹具（`scripts/`、`fixtures/`）：[MIT](LICENSE)
  - 规则文档、Skill 与示例（`skills/`、`prompts/`、`examples/`）：[CC-BY-4.0](LICENSE-DOCS)（欢迎传播与二次改编，请保留署名与本仓链接）
- 本工具由青戈维护，更多 AI 应用开发实战与工程面试题库见青戈AI小栈（[ai.codenice.cn](https://ai.codenice.cn/?utm_source=github&utm_medium=readme&utm_campaign=ai_project_grill)）。
