"""Read only explicitly approved Markdown locations."""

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

    @property
    def reference(self) -> str:
        return f"{self.path}:{self.line}"


def load_documents(root: Path) -> Iterator[Passage]:
    """Use one physical line per passage to avoid exposing unrelated sections."""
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
        for line, raw in enumerate(content.split("\n"), 1):
            value = raw.strip()
            if value and not value.startswith(("#", "```")):
                yield Passage(path, line, value)
