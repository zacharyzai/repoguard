"""Rank lines by distinct overlapping terms, with stable ties."""

import re
from collections.abc import Iterable

from app.rag.document_loader import Passage

STOP = set("""
the and for from with this that are should must not before after is if in as to of
def return self str int import true false none raise else python file files
""".split())


def tokens(value: str) -> set[str]:
    words = re.findall(r"[a-z0-9]{2,}", value.casefold())
    return set(words) - STOP


def review_query(source: str, *, diff: bool = False) -> str:
    if not diff:
        return source
    # Include removals: removing a validation guard can itself cause a regression.
    return "\n".join(
        line[1:] for line in source.splitlines()[2:] if line.startswith(("+", "-"))
    )


def retrieve(query: str, passages: Iterable[Passage], k: int = 3) -> list[Passage]:
    terms = tokens(query)
    scored = []
    for passage in passages:
        words = tokens(passage.text)
        overlap = len(terms & words)
        if overlap >= 2:
            scored.append((-overlap, len(words), passage.path, passage.line, passage))
    results = []
    seen = set()
    for *_, passage in sorted(scored, key=lambda item: item[:4]):
        key = " ".join(passage.text.casefold().split())
        if key not in seen and len(results) < k:
            seen.add(key)
            results.append(passage)
    return results
