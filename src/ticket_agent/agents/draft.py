from __future__ import annotations

from dataclasses import asdict
from typing import List

from ..llm import LLM
from ..state import TicketState


class DraftAgent:
    name = "DraftAgent"

    def run(self, state: TicketState, llm: LLM) -> None:
        route = state.route
        citations = state.citations
        assert route is not None

        cite_text = "\n".join([f"- [{c.kb_id}] {c.title}: {c.snippet}" for c in citations]) or "（无命中）"
        questions = "\n".join([f"- {q}" for q in route.missing_info_questions]) or "（无）"

        prompt = (
            "你是客服助手，请用中文起草一封可直接发送给用户的回复。\n"
            "约束：\n"
            "1) 语气专业友好，步骤清晰；\n"
            "2) 如信息不足，优先提出澄清问题；\n"
            "3) 不要索要密码/验证码/完整银行卡号；\n"
            "4) 不要做过度承诺（例如保证退款成功）。\n\n"
            f"工单：\n{state.ticket_text}\n\n"
            f"分诊结果：{asdict(route)}\n\n"
            f"可用知识库证据：\n{cite_text}\n\n"
            f"需要补充的信息（如有）：\n{questions}\n\n"
            "请输出回复正文："
        )

        reply = llm.chat(
            [
                {"role": "system", "content": "你是严谨的客服写作助手。"},
                {"role": "user", "content": prompt},
            ]
        ).strip()

        state.draft_reply = reply
        state.add_trace(self.name, input_={"prompt": prompt}, output={"draft_reply": reply})

    def revise(self, state: TicketState, llm: LLM, critic_feedback: List[str]) -> None:
        prompt = (
            "请根据质检反馈改写回复，使其更清晰、可执行、且更合规。\n"
            f"质检反馈：\n- " + "\n- ".join(critic_feedback) + "\n\n"
            f"原回复：\n{state.final_reply or state.draft_reply}\n\n"
            "现在输出改写后的新回复："
        )
        reply = llm.chat(
            [
                {"role": "system", "content": "你是严谨的客服写作助手。"},
                {"role": "user", "content": prompt},
            ]
        ).strip()

        state.draft_reply = reply
        state.add_trace(self.name + ".revise", input_={"prompt": prompt}, output={"draft_reply": reply})

