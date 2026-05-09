# Agentic Ticket Assistant（多 Agent 工单助手）——示例项目

这个项目演示如何用 **多 Agent 协作** 构建一个“客服工单自动分诊 + 知识库检索 + 回复草稿 + 合规审校”的端到端流程，并提供一套**可直接运行的参考代码**（默认使用 MockLLM，可选接入 OpenAI 兼容接口）。

---

## 1) 项目解决的核心痛点

客服/技术支持团队在处理工单时通常会遇到：

1. **分诊耗时**：大量重复问题（发票、订阅、重置密码、常见报错）需要先分类、判定优先级、决定是否升级到人工/二线。
2. **知识分散**：答案在不同文档/FAQ/历史工单里，检索成本高，容易遗漏关键步骤。
3. **回复质量不稳定**：新人/高峰期容易出现措辞不当、承诺过度、遗漏关键信息、或泄露敏感信息。
4. **可追溯性差**：难以复盘每一步为什么这么做（分到哪个队列、依据哪篇知识库、合规如何判定）。

本项目的目标：用 Agent 工作流把这些环节**模块化、可解释、可迭代**地串起来，显著降低平均处理时长（AHT），提升首响/一次解决率（FCR），并降低合规风险。

---

## 2) 核心逻辑流（含长链推理与多 Agent 协作）

### 角色与职责（多 Agent）

- **Supervisor（编排器）**：负责“计划-执行-反思”的整体流程控制、状态管理、以及失败重试。
- **TriageAgent（分诊）**：判定 *类别/优先级/是否需要升级*，输出结构化路由信息。
- **RetrievalAgent（检索）**：从本地知识库（`data/knowledge_base.json`）检索最相关条目，输出证据。
- **DraftAgent（起草）**：基于“工单 + 路由 + 证据”生成回复草稿（可带澄清问题）。
- **ComplianceAgent（合规）**：检查草稿中是否包含敏感/违规表述（如过度承诺、索要敏感信息等），必要时重写/打码。
- **CriticAgent（质检/反思）**：对最终回复打分并给出改进建议；若低于阈值触发一次“重写循环”。

### 典型长链（Reasoning）结构

1. **Plan（长链推理入口）**：Supervisor 先生成一个“要做哪些步骤”的执行计划（本示例默认规则计划；也可由 LLM 生成）。
2. **Execute（多 Agent 串行 + 条件分支）**
   - 分诊后决定：是否升级？是否需要先问澄清问题？
   - 检索后决定：证据是否足够？不足则要求用户补充日志/截图/订单号等（但避免索要敏感信息）。
3. **Reflect（反思/质检回路）**：CriticAgent 评估“是否回答了问题、是否可执行、语气是否合适、是否合规”；若不达标，触发 DraftAgent 再写一版（最多 2 轮）。

整个过程会输出 `trace`，便于审计与调试。

---

## 运行方式

### 方式 A：无需任何 API（默认 MockLLM，可离线跑通）

```bash
cd agentic_ticket_assistant
python run.py --ticket "我订阅扣费了两次，能退回其中一笔吗？"
```

### 方式 B：接入 OpenAI 兼容接口（可选）

设置环境变量（示例）：

```bash
set OPENAI_API_KEY=你的key
set OPENAI_BASE_URL=https://api.openai.com
set OPENAI_MODEL=gpt-4.1-mini
```

然后运行同样命令即可（系统会优先使用真实 LLM）。

---

## 输出示例（摘要）

- `route`: 类别/优先级/是否升级
- `citations`: 命中的知识库条目（标题、id、命中分数）
- `reply`: 最终可发送给用户的回复
- `trace`: 每个 Agent 的输入/输出摘要（便于复盘）

---

## 代码结构

```
agentic_ticket_assistant/
  run.py
  data/knowledge_base.json
  src/ticket_agent/
    __init__.py
    __main__.py
    main.py
    orchestrator.py
    state.py
    llm.py
    agents/
      triage.py
      retrieval.py
      draft.py
      compliance.py
      critic.py
    tools/
      kb_search.py
      text.py
  tests/test_smoke.py
```

