"""Rank passages by distinct overlapping terms, with stable ties."""

import re
from collections.abc import Iterable

from app.rag.document_loader import Passage

STOP = set(
    """
the and for from with this that are should must not before after is if in as to of
def return self str int import true false none raise else python file files
source review main app value error print check data function class
""".split()
)

ALIASES = {
    "blank": "empty",
    "whitespace": "empty",
    "rejected": "reject",
    "rejects": "reject",
    "guard": "reject",
    "symlinks": "symlink",
    "uploads": "upload",
    "passwords": "password",
    "changes": "change",
}
SPECIFIC = {"pytest", "ruff", "utf8", "symlink", "encryption"}
GENERIC = {
    "code",
    "input",
    "output",
    "get",
    "set",
    "test",
    "run",
    "name",
    "local",
    "model",
    "ai",
    "use",
    "only",
    "path",
    "list",
    "supported",
    "max",
}


def tokens(value: str) -> set[str]:
    value = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", value).casefold()
    value = re.sub(r"\bsymbolic\s+links?\b", "symlink", value)
    value = re.sub(r"\butf[-_ ]?8\b", "utf8", value)
    value = re.sub(r"(?<=\d),(?=\d{3}\b)", "", value)
    words = set(re.findall(r"[a-z0-9]{2,}", value)) - STOP
    return {ALIASES.get(word, word) for word in words}


def review_query(source: str, *, diff: bool = False) -> str:
    if not diff:
        return source
    # Include removals: removing a validation guard can itself cause a regression.
    changed = []
    in_hunk = False
    for line in source.splitlines():
        if line.startswith("diff --git "):
            in_hunk = False
        elif line.startswith("@@ "):
            in_hunk = True
        elif in_hunk and line.startswith(("+", "-")):
            changed.append(line[1:])
    return "\n".join(changed)


def retrieve(query: str, passages: Iterable[Passage], k: int = 3) -> list[Passage]:
    terms = tokens(query)
    if not terms:
        return []
    scored = []
    for passage in passages:
        words = tokens(passage.text)
        common = terms & words
        if common & SPECIFIC or (len(common) >= 2 and common - GENERIC):
            scored.append(
                (-len(common), len(words), passage.path, passage.line, passage)
            )
    results = []
    seen = set()
    best = max((-item[0] for item in scored), default=0)
    for negative_score, _, _, _, passage in sorted(scored, key=lambda item: item[:4]):
        if -negative_score * 2 < best:
            break
        key = " ".join(passage.text.casefold().split())
        if key not in seen and len(results) < k:
            seen.add(key)
            results.append(passage)
    return results
