from __future__ import annotations

import json
from dataclasses import asdict
from typing import List, Tuple

from ..llm import LLM
from ..state import TicketState


class CriticAgent:
    name = "CriticAgent"

    def run(self, state: TicketState, llm: LLM) -> Tuple[float, List[str]]:
        reply = (state.final_reply or state.draft_reply or "").strip()
        route = state.route
        assert route is not None

        prompt = (
            "你是客服回复质检员。请对回复从 0~1 打分并输出 JSON：\n"
            '{ "score": 0.0, "issues": ["..."] }\n'
            "评价维度：\n"
            "1) 是否回答了问题/给出下一步；\n"
            "2) 是否清晰可执行；\n"
            "3) 是否避免敏感信息与过度承诺；\n"
            "4) 语气是否专业。\n\n"
            f"分诊：{asdict(route)}\n\n"
            f"回复：\n{reply}\n\n"
            "只输出 JSON："
        )

        raw = llm.chat(
            [
                {"role": "system", "content": "只输出 JSON，不要输出额外解释。"},
                {"role": "user", "content": prompt},
            ]
        )

        score, issues = self._parse_or_fallback(raw, reply)
        state.critic_score = score
        state.add_trace(self.name, input_={"prompt": prompt}, output={"raw_model_output": raw, "score": score, "issues": issues})
        return score, issues

    def _parse_or_fallback(self, raw: str, reply: str) -> Tuple[float, List[str]]:
        try:
            obj = json.loads(raw)
            score = float(obj["score"])
            issues = list(obj.get("issues", []))
            score = max(0.0, min(1.0, score))
            return score, issues
        except Exception:
            # fallback：非常粗糙的启发式
            issues: List[str] = []
            score = 0.7
            if len(reply) < 60:
                score -= 0.2
                issues.append("回复过短，可能缺少可执行步骤")
            if any(k in reply for k in ["密码", "验证码", "CVV", "完整银行卡"]):
                score -= 0.3
                issues.append("包含敏感信息索要/提及")
            if "保证" in reply:
                score -= 0.2
                issues.append("存在过度承诺措辞")
            return max(0.0, min(1.0, score)), issues

