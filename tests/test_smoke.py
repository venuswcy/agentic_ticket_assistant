import json
from pathlib import Path


def test_smoke_mock_llm():
    root = Path(__file__).resolve().parents[1]
    import sys

    sys.path.insert(0, str(root / "src"))
    from ticket_agent.main import run_ticket

    res = run_ticket(
        ticket_text="我订阅被扣费两次，能不能退回其中一笔？",
        kb_path=str(root / "data" / "knowledge_base.json"),
        use_llm=False,
    )
    assert "reply" in res and isinstance(res["reply"], str) and len(res["reply"]) > 10
    assert "route" in res and res["route"]["category"] in {"billing", "account", "bug", "feature", "general"}
    # ensure JSON serializable
    json.dumps(res, ensure_ascii=False)

