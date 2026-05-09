from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Tuple

from .text import tokens, uniq


@dataclass
class KBItem:
    id: str
    title: str
    content: str
    tags: List[str]


def load_kb(path: str) -> List[KBItem]:
    obj = json.loads(Path(path).read_text(encoding="utf-8"))
    items: List[KBItem] = []
    for x in obj:
        items.append(
            KBItem(
                id=str(x["id"]),
                title=str(x["title"]),
                content=str(x["content"]),
                tags=list(x.get("tags", [])),
            )
        )
    return items


def score(query: str, item: KBItem) -> float:
    """简单 token overlap 分数（0~1）。

    生产环境通常应替换为 BM25 / embedding 向量检索。
    """
    q = set(uniq(tokens(query)))
    if not q:
        return 0.0
    d = set(uniq(tokens(item.title + "\n" + item.content + "\n" + " ".join(item.tags))))
    inter = len(q & d)
    return inter / max(6, len(q))


def search_kb(query: str, items: List[KBItem], top_k: int = 3) -> List[Tuple[KBItem, float]]:
    scored = [(it, score(query, it)) for it in items]
    scored.sort(key=lambda x: x[1], reverse=True)
    return [(it, s) for it, s in scored[:top_k] if s > 0]


def snippet(text: str, max_len: int = 120) -> str:
    s = " ".join(text.split())
    return s[: max_len - 1] + "…" if len(s) > max_len else s

