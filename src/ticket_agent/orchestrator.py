from __future__ import annotations

from dataclasses import asdict
from typing import Any, Dict

from .agents.compliance import ComplianceAgent
from .agents.critic import CriticAgent
from .agents.draft import DraftAgent
from .agents.retrieval import RetrievalAgent
from .agents.triage import TriageAgent
from .llm import LLM
from .state import TicketState


class Supervisor:
    """工作流编排器（Supervisor / Orchestrator）。

    这里演示：
    - 计划（plan）阶段：明确要调用哪些 Agent
    - 执行（execute）阶段：顺序调用 + 条件循环
    - 反思（reflect）阶段：Critic 触发重写回路
    """

    def __init__(self, kb_path: str, critic_threshold: float = 0.8, max_revise_rounds: int = 2):
        self.kb_path = kb_path
        self.critic_threshold = critic_threshold
        self.max_revise_rounds = max_revise_rounds

        self.triage = TriageAgent()
        self.retrieval = RetrievalAgent(kb_path=kb_path, top_k=3)
        self.draft = DraftAgent()
        self.compliance = ComplianceAgent()
        self.critic = CriticAgent()

    def run(self, ticket_text: str, llm: LLM) -> Dict[str, Any]:
        state = TicketState(ticket_text=ticket_text)

        plan = [
            "TriageAgent: 分诊并路由",
            "RetrievalAgent: 检索知识库证据",
            "DraftAgent: 生成回复草稿",
            "ComplianceAgent: 合规审校/必要时重写",
            "CriticAgent: 质检打分，触发重写回路",
        ]
        state.add_trace("Supervisor.plan", input_={"ticket_text": ticket_text}, output={"plan": plan})

        # execute
        self.triage.run(state, llm)
        self.retrieval.run(state, llm)
        self.draft.run(state, llm)
        self.compliance.run(state, llm)

        score, issues = self.critic.run(state, llm)

        # reflect loop
        rounds = 0
        while score < self.critic_threshold and rounds < self.max_revise_rounds:
            rounds += 1
            state.add_trace(
                "Supervisor.reflect",
                input_={"round": rounds, "score": score, "issues": issues},
                output={"action": "revise"},
            )
            self.draft.revise(state, llm, critic_feedback=issues)
            self.compliance.run(state, llm)
            score, issues = self.critic.run(state, llm)

        # finalize
        route = asdict(state.route) if state.route else None
        citations = [asdict(c) for c in state.citations]

        return {
            "route": route,
            "citations": citations,
            "reply": state.final_reply,
            "critic_score": state.critic_score,
            "trace": [asdict(s) for s in state.trace],
        }

