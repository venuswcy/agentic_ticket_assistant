from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any, Dict

from ..llm import LLM
from ..state import Route, TicketState


class TriageAgent:
    name = "TriageAgent"

    def run(self, state: TicketState, llm: LLM) -> None:
        ticket = state.ticket_text

        prompt = (
            "你是客服工单分诊助手。请根据工单内容输出 JSON：\n"
            '{ "category": "...", "priority": "low|medium|high|urgent",'
            ' "needs_escalation": true|false, "suggested_team": "...",'
            ' "missing_info_questions": ["..."] }\n'
            "要求：\n"
            "1) category 取值建议：billing/account/bug/feature/general；\n"
            "2) missing_info_questions 用于补齐信息，但不要索要完整银行卡号/验证码/密码。\n"
            f"\n工单内容：\n{ticket}\n\n现在输出 JSON："
        )

        raw = llm.chat(
            [
                {"role": "system", "content": "只输出 JSON，不要输出额外解释。"},
                {"role": "user", "content": prompt},
            ]
        )

        route = self._parse_or_fallback(ticket, raw)
        state.route = route

        state.add_trace(
            self.name,
            input_={"ticket_text": ticket},
            output={"route": asdict(route), "raw_model_output": raw},
        )

    def _parse_or_fallback(self, ticket: str, raw: str) -> Route:
        try:
            obj = json.loads(raw)
            return Route(
                category=str(obj["category"]),
                priority=str(obj["priority"]),
                needs_escalation=bool(obj["needs_escalation"]),
                suggested_team=str(obj["suggested_team"]),
                missing_info_questions=list(obj.get("missing_info_questions", [])),
            )
        except Exception:
            # 启发式 fallback（保证 demo 可用）
            lower = ticket.lower()
            if any(k in ticket for k in ["退款", "扣费", "发票", "账单", "订阅"]):
                return Route(
                    category="billing",
                    priority="high" if ("重复" in ticket or "扣费" in ticket) else "medium",
                    needs_escalation=True,
                    suggested_team="billing-support",
                    missing_info_questions=["请提供订单号（不要提供完整银行卡号/验证码）"],
                )
            if any(k in lower for k in ["登录", "密码", "验证", "账号", "账户"]):
                return Route(
                    category="account",
                    priority="medium",
                    needs_escalation=False,
                    suggested_team="customer-support",
                    missing_info_questions=["请提供注册邮箱（不要提供密码/验证码）"],
                )
            if any(k in ticket for k in ["报错", "异常", "崩溃", "bug"]):
                return Route(
                    category="bug",
                    priority="high" if any(k in ticket for k in ["崩溃", "无法使用"]) else "medium",
                    needs_escalation=True,
                    suggested_team="tech-support",
                    missing_info_questions=["请提供报错截图/日志片段（注意遮挡隐私信息）", "说明复现步骤与发生时间"],
                )
            return Route(
                category="general",
                priority="low",
                needs_escalation=False,
                suggested_team="customer-support",
                missing_info_questions=[],
            )

