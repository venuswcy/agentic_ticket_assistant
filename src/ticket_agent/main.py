from __future__ import annotations

import argparse
import json
from typing import Any, Dict

from .llm import get_llm
from .orchestrator import Supervisor


def run_ticket(ticket_text: str, kb_path: str, use_llm: bool) -> Dict[str, Any]:
    llm = get_llm(prefer_real_llm=use_llm)
    sup = Supervisor(kb_path=kb_path, critic_threshold=0.8, max_revise_rounds=2)
    return sup.run(ticket_text=ticket_text, llm=llm)


def cli() -> None:
    parser = argparse.ArgumentParser(description="Agentic Ticket Assistant demo")
    parser.add_argument("--ticket", required=True, help="用户工单内容（中文）")
    parser.add_argument("--kb", default="data/knowledge_base.json", help="知识库 JSON 路径")
    parser.add_argument("--use-llm", action="store_true", help="尝试使用 OpenAI 兼容接口（需环境变量）")
    parser.add_argument("--show-trace", action="store_true", help="输出 trace")
    args = parser.parse_args()

    result = run_ticket(ticket_text=args.ticket, kb_path=args.kb, use_llm=args.use_llm)
    if not args.show_trace:
        result.pop("trace", None)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    cli()

