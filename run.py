import argparse
import json
import os
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parent
    src = root / "src"
    sys.path.insert(0, str(src))

    from ticket_agent.main import run_ticket  # noqa: E402

    parser = argparse.ArgumentParser(description="Agentic Ticket Assistant demo")
    parser.add_argument("--ticket", required=True, help="用户工单内容（中文）")
    parser.add_argument("--show-trace", action="store_true", help="打印完整 trace")
    args = parser.parse_args()

    result = run_ticket(
        ticket_text=args.ticket,
        kb_path=str(root / "data" / "knowledge_base.json"),
        use_llm=os.getenv("OPENAI_API_KEY") is not None,
    )

    if not args.show_trace:
        result = {k: v for k, v in result.items() if k != "trace"}

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

