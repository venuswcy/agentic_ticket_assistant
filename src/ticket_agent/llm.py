from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass
from typing import Dict, List, Literal, Optional, TypedDict


Role = Literal["system", "user", "assistant"]


class Message(TypedDict):
    role: Role
    content: str


class LLM:
    """极简 LLM 接口：尽量保持无依赖、可替换。"""

    def chat(self, messages: List[Message]) -> str:
        raise NotImplementedError


@dataclass
class MockLLM(LLM):
    """离线可用的 Mock：并不“聪明”，但能走通流程。"""

    def chat(self, messages: List[Message]) -> str:
        last = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        # 用非常粗糙的启发式返回，保证 demo 可运行
        if "分类" in last or "分诊" in last:
            return json.dumps(
                {
                    "category": "billing",
                    "priority": "high" if ("退款" in last or "扣费" in last) else "medium",
                    "needs_escalation": True if "扣费" in last else False,
                    "suggested_team": "billing-support",
                    "missing_info_questions": ["请提供订单号（不要提供完整银行卡号）"],
                },
                ensure_ascii=False,
            )
        if "起草" in last or "回复" in last:
            return (
                "你好！关于你反馈的订阅扣费问题，我们已经收到。\n\n"
                "为尽快核实并处理：\n"
                "1) 请提供订单号/订阅邮箱（不要提供完整银行卡号或验证码）。\n"
                "2) 说明发生重复扣费的日期与金额。\n\n"
                "在信息齐全后，我们会核对账单记录并按政策处理退款/冲正。"
            )
        if "合规" in last or "审校" in last:
            return json.dumps({"ok": True, "rewrite": None, "issues": []}, ensure_ascii=False)
        if "质检" in last or "打分" in last:
            return json.dumps(
                {"score": 0.78, "issues": ["可补充预计处理时长说明（避免承诺具体结果）"]},
                ensure_ascii=False,
            )
        return "好的。"


@dataclass
class OpenAICompatibleLLM(LLM):
    """OpenAI 兼容 Chat Completions：无需额外依赖。

    环境变量：
      - OPENAI_API_KEY
      - OPENAI_BASE_URL（默认 https://api.openai.com）
      - OPENAI_MODEL（默认 gpt-4.1-mini）
    """

    api_key: str
    base_url: str = "https://api.openai.com"
    model: str = "gpt-4.1-mini"
    timeout_s: int = 45

    def chat(self, messages: List[Message]) -> str:
        url = self.base_url.rstrip("/") + "/v1/chat/completions"
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.2,
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
            raw = resp.read().decode("utf-8")
        obj = json.loads(raw)
        return obj["choices"][0]["message"]["content"]


def get_llm(prefer_real_llm: bool) -> LLM:
    if prefer_real_llm:
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key:
            return OpenAICompatibleLLM(
                api_key=api_key,
                base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com"),
                model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            )
    return MockLLM()

