from __future__ import annotations

import re
from typing import Iterable, List


_re_word = re.compile(r"[A-Za-z0-9_]+")
_re_han = re.compile(r"[\u4e00-\u9fff]")


def tokens(text: str) -> List[str]:
    """非常轻量的分词：
    - 英文/数字用 word token
    - 中文按单字 token（demo 足够；生产建议换成熟分词/向量检索）
    """
    ws = _re_word.findall(text.lower())
    hs = _re_han.findall(text)
    return ws + hs


def uniq(seq: Iterable[str]) -> List[str]:
    seen = set()
    out: List[str] = []
    for x in seq:
        if x not in seen:
            out.append(x)
            seen.add(x)
    return out

