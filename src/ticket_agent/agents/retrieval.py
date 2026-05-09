from __future__ import annotations

from dataclasses import asdict
from typing import Dict, List

from ..llm import LLM
from ..state import Citation, TicketState
from ..tools.kb_search import load_kb, search_kb, snippet


class RetrievalAgent:
    name = "RetrievalAgent"

    def __init__(self, kb_path: str, top_k: int = 3):
        self.kb_path = kb_path
        self.top_k = top_k

    def run(self, state: TicketState, llm: LLM) -> None:  # noqa: ARG002
        items = load_kb(self.kb_path)
        hits = search_kb(state.ticket_text, items, top_k=self.top_k)

        citations: List[Citation] = []
        for it, s in hits:
            citations.append(
                Citation(
                    kb_id=it.id,
                    title=it.title,
                    score=round(float(s), 4),
                    snippet=snippet(it.content),
                )
            )
        state.citations = citations

        state.add_trace(
            self.name,
            input_={"kb_path": self.kb_path, "query": state.ticket_text},
            output={"citations": [asdict(c) for c in citations]},
        )

