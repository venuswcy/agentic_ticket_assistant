from __future__ import annotations

import json
import re
from typing import Dict, List, Optional, Tuple

from ..llm import LLM
from ..state import TicketState


class ComplianceAgent:
    name = "ComplianceAgent"

    # demo 级规则：可按业务扩展
    _forbidden_patterns: List[Tuple[str, str]] = [
        (r"保证(退款|退费|成功)", "避免承诺具体结果（将“保证”改为“会尽快核实并按政策处理”）"),
        (r"(密码|验证码|cvv|cvc)", "不要索要密码/验证码/CVV 等敏感信息"),
        (r"(完整|全部).{0,6}(银行卡|卡号)", "不要索要完整银行卡号"),
    ]

    def run(self, state: TicketState, llm: LLM) -> None:
        text = (state.draft_reply or "").strip()
        issues = self._check(text)

        rewrite: Optional[str] = None
        if issues:
            # 有真实 LLM 时让模型做“合规重写”；无 LLM 则做最小替换
            if llm.__class__.__name__ != "MockLLM":
                prompt = (
                    "你是客服合规审校员。请在不改变事实的前提下重写文本，使其合规。\n"
                    "规则：不承诺具体结果；不索要密码/验证码/完整银行卡号；语气专业。\n"
                    f"发现问题：\n- " + "\n- ".join(issues) + "\n\n"
                    f"原文：\n{text}\n\n"
                    "只输出重写后的文本："
                )
                rewrite = llm.chat(
                    [
                        {"role": "system", "content": "只输出重写后的文本，不要输出解释。"},
                        {"role": "user", "content": prompt},
                    ]
                ).strip()
            else:
                rewrite = self._rewrite_minimally(text)

        state.final_reply = rewrite or text
        state.add_trace(
            self.name,
            input_={"draft_reply": text},
            output={"ok": not bool(issues), "issues": issues, "final_reply": state.final_reply},
        )

    def _check(self, text: str) -> List[str]:
        issues: List[str] = []
        for pat, msg in self._forbidden_patterns:
            if re.search(pat, text, flags=re.IGNORECASE):
                issues.append(msg)
        return issues

    def _rewrite_minimally(self, text: str) -> str:
        # 只做非常保守的替换
        text = re.sub(r"保证(退款|退费|成功)", "会尽快核实并按政策处理", text)
        text = re.sub(r"(密码|验证码|cvv|cvc)", "敏感信息", text, flags=re.IGNORECASE)
        text = re.sub(r"(完整|全部).{0,6}(银行卡|卡号)", "敏感卡信息", text)
        return text

