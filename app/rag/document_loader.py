"""Read only explicitly approved Markdown locations."""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from app.repository_io import read_bytes

DOCUMENTS = (
    "docs/validation-rules.md",
    "docs/requirements.md",
    "docs/architecture.md",
    "docs/testing.md",
    "docs/coding-guidelines.md",
    "CONTRIBUTING.md",
    "README.md",
)
FILE_LIMIT = 32_768
TOTAL_LIMIT = 131_072


@dataclass(frozen=True)
class Passage:
    path: str
    line: int
    text: str
    end_line: int | None = None

    @property
    def reference(self) -> str:
        start = f"{self.path}:{self.line}"
        return start if self.end_line is None else f"{start}-{self.end_line}"


def passages(path: str, content: str) -> Iterator[Passage]:
    """Group wrapped prose, keeping list items and fenced commands distinct."""
    block = []
    fence = ""
    start = 1
    for line, raw in enumerate(content.split("\n"), 1):
        value = raw.strip()
        marker = value[:3] if value.startswith(("```", "~~~")) else ""
        if marker and (not fence or fence == marker):
            fence = "" if fence else marker
            value = ""
        if value.startswith("#"):
            value = ""
        if block and (
            not value
            or fence
            or len(block) == 4
            or re.match(r"^(?:[-+*]|\d+[.)])\s", value)
            or (block[-1].endswith((".", "!", "?")) and not raw[0].isspace())
        ):
            yield Passage(
                path, start, "\n".join(block), line - 1 if len(block) > 1 else None
            )
            block = []
        if value:
            if not block:
                start = line
            block.append(value)
    if block:
        yield Passage(path, start, "\n".join(block), line if len(block) > 1 else None)


def load_documents(root: Path) -> Iterator[Passage]:
    """Read bounded documents from the approved repository paths."""
    if root.is_symlink() or not (root / ".git").exists():
        raise ValueError("Expected a Git working tree root")
    remaining = TOTAL_LIMIT
    for path in DOCUMENTS:
        if remaining <= 1:
            break
        limit = min(FILE_LIMIT, remaining - 1)
        try:
            data = read_bytes(root, path, limit)
            remaining -= len(data)
            if len(data) > limit or b"\0" in data:
                continue
            content = data.decode("utf-8")
        except (OSError, ValueError):
            continue
        yield from passages(path, content)
