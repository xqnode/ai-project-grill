# 真实体检与简历改写样例（`qwen3.7-flash` 实测）

> **测试说明**：以下为使用低成本小模型 **`qwen3.7-flash`**，按本仓 `SKILL.md` 对真实全栈 AI 项目「智能实验室预约助手（FastAPI + Vue 3 + MySQL + Chroma + LangGraph）」执行第 1~3 步的真实输出整理，所有文件路径与行号均经源码核对。

---

## 体检概览
- **审阅范围**：已读核心文件（`backend/app/api/ai.py`、`backend/app/services/agent_service.py`、`backend/app/services/agent_tools.py`、`backend/app/services/kb_service.py`、`backend/app/config.py`、`backend/app/database.py`、`frontend/src/api/ai.js`、`backend/requirements.txt`）；未覆盖目录（前端完整组件目录、测试/评测脚本目录、部署配置细节）
- **总体判断**：项目已脱离“API 套壳 Demo”阶段，具备 LangGraph 状态机编排、SSE 流式输出与人工确认闭环等工程化特征，可直接支撑校招/实习岗的技术面展示。最影响面试的两个短板在于：RAG 检索采用整篇文档直接入库且阈值硬编码，以及缺乏可复现的离线评测与 `.env.example` 规范。

## 8 维体检明细

| 维度 | 状态 | 代码实据（文件:行号） | 面试官视角风险 |
| :--- | :---: | :--- | :--- |
| 1. 核心 AI 链路深度 | 通过 | `agent_service.py:L152-L160` 使用 `StateGraph` 搭建 `agent → tools → agent` 有向图，配合 `recursion_limit=10` 控制循环 | 架构清晰，但仓库内同时保留旧版 `ai_service.py` 逻辑，需说明废弃原因或统一入口 |
| 2. 输出解析与工具容错 | 通过 | `agent_service.py:L102-L134` 基于 `astream_events` 拦截 `tool_start/end/token`，全局 `try...except` 兜底并返回标准化事件 | 若模型连续返回非法参数，当前主要依赖框架默认重试，缺少自定义降级策略 |
| 3. 检索与知识落地 | 薄弱 | `kb_service.py:L42-L50` 按文件名读取整篇 Markdown 作为单条 Document 入库；`L88` 硬编码 `score < 0.5` 过滤 | 全文档 Embedding 导致语义粒度粗糙，阈值未经验证；检索为空时未强制触发拒答机制，易引发模型自由发挥 |
| 4. 数据与记忆持久化 | 通过 | `database.py:L6-L17` 标准 SQLAlchemy + MySQL Session 管理；`models/` 含 `Reservation`、`User` 等关系表定义 | 会话历史未做长期清理策略，但当前规范建模足以支撑常规校招/实习技术面 |
| 5. 流式体验与人工确认闭环 | 通过 | `api/ai.py:L25-L42` 正确配置 SSE Headers（含 `X-Accel-Buffering: no`）；`agent_service.py:L26-L27` 强制预约前复述参数并等待用户明确确认 | 交互链路完整，前端 `chatStreamApi` 已处理分块拼接与事件解析 |
| 6. 评测与可观测性 | 未覆盖 | 本次未扫描到 `tests/`、`eval/` 或结构化日志配置目录 | 无法断言缺失，但三面必问“如何证明 Prompt 或检索策略优化后整体指标上升”，需提前准备最小验证方案 |
| 7. 工程规范与安全底线 | 薄弱 | `config.py:L16-L18` 加载 `.env` 但未提供 `.env.example` 模板；`schemas/ai.py` 未见输入长度/频率限制声明 | 交接时易因环境变量缺失启动失败；公网暴露时缺乏输入边界防护存在滥用风险 |
| 8. 业务真实感与场景约束 | 通过 | `agent_tools.py:L72-L106` 工具签名严格映射 `lab_id`、`date`、`start_time` 等业务字段；预约落库前强制审核状态流转 | AI 能力深度嵌入业务审批流，非独立聊天窗口，具备明确的业务不可替代性 |

## 优先补救动作（按面试收益排序）
1. 补充 `.env.example` 模板与 `ChatRequest` 输入长度/频率校验，补齐工程交付规范。
2. 将 RAG 检索改为按标题/段落切分（如 `RecursiveCharacterTextSplitter`），并补齐检索为空时的显式拒答提示。
3. 编写 15~20 条本地评测集（含正常查询、模糊日期、冲突预约、空检索），输出工具调用成功率与平均耗时基线。

## 对应公开补救入口
- 检索与知识落地（RAG）：[RAG 专项题库（公开区登录免费 33 题，其余会员）](https://ai.codenice.cn/interview?module=rag&utm_source=github&utm_medium=report&utm_campaign=ai_project_grill)
- 工程规范与安全底线：[接口与鉴权题库（后端方向）](https://ai.codenice.cn/interview?direction=backend&module=api_auth&utm_source=github&utm_medium=report&utm_campaign=ai_project_grill)
- 评测与可观测性：[AI 评估专项题（公开区登录免费 33 题，其余会员）](https://ai.codenice.cn/interview?module=evaluation&utm_source=github&utm_medium=report&utm_campaign=ai_project_grill)

---

## 简历项目条目改写建议（基于真实代码事实）

### 常见毕设写法（容易被一问就穿）
- 使用大模型 API 开发了一个智能助手，支持对话、知识库问答和工具调用。

### 一、当前代码真实可写条目（仅写现状，严禁写入未实现护栏）
1. **Agent 状态机编排**：基于 LangGraph `StateGraph` 构建多步决策流（`agent_service.py:L152-L160`），实现意图路由与工具自动调度；通过 `recursion_limit=10` 与 SSE 事件流保障长链路可控，当前验证方式为本地手动遍历边界用例 `[待补评测脚本后填入实测值]`。
2. **RAG 检索与阈值过滤**：封装 Chroma 向量检索服务（`kb_service.py:L62-L95`），实现基于距离度量的文档召回与阈值过滤（`score >= 0.5`），结合系统提示词约束模型优先引用资料 `[待补评测脚本后填入实测值]`。
3. **人工确认闭环与业务约束**：在提示词层与业务工具间建立确认护栏（`agent_service.py:L26-L27`），强制 Agent 在调用预约创建工具前复述关键参数并等待明确指令，配合 SQLAlchemy 事务与审批状态流转保障数据一致性。
4. **流式交互与前端解析**：后端采用 SSE 协议推送 Agent 执行轨迹（`api/ai.py:L25-L42`），前端基于 `ReadableStream` 解析 `tool_start/end` 与 `token` 事件实现可观测打字机效果。

### 二、补齐短板后才可写的目标条目（严禁直接照抄，须先改代码）
1. `[暂不可写·需先改代码]` **RAG 检索优化**：在 `kb_service.py` 引入文本切分器并按段落入库、补齐无命中拒答兜底后，方可改写为“按标题层级切分文档并记录来源元数据，结合阈值过滤与无命中兜底降低幻觉”。
2. `[暂不可写·需先改代码]` **自动化评测体系**：补齐本地批量评测脚本后，方可改写为“构建 20 条覆盖空检索与冲突预约的离线评测集，量化跟踪工具调用成功率与平均首字耗时”。

### 补齐实测数据的最小动作
- 针对含 `[待补实测]` 的条目：构造 15 条含边界/非法输入的本地测试样例（覆盖空检索、模糊日期、冲突时间、非法工具参数），统计工具调用成功率与平均耗时后替换占位符。
