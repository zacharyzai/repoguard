"""Advisory policy: report F821 symbols absent from the previous file."""

import json
import os
import sys
from pathlib import Path

from app.config import MAX_FILE_SIZE
from app.mcp.changes import git_output, git_records
from app.mcp.repository_tools import python_name, visible_folder
from app.validation import lint


def undefined_names(text: str) -> list[dict]:
    """Use RepoGuard's isolated Ruff adapter. A failed scan cannot count as quiet."""
    record, diagnostics = lint(text)
    if "error" in record:
        raise ValueError("Ruff unavailable or failed")
    if any(d["code"] == "invalid-syntax" for d in diagnostics):
        raise ValueError("Python syntax prevents comparison")
    return [d for d in diagnostics if d["code"] == "F821"]


def introduced_names(before: str, staged: str) -> list[dict]:
    """One example per previously unseen F821 message, even when warned twice."""
    known = {d["message"] for d in undefined_names(before)} if before else set()
    introduced = []
    for diagnostic in undefined_names(staged):
        if diagnostic["message"] not in known:
            introduced.append(diagnostic)
            known.add(diagnostic["message"])
    return introduced


def blob(root: Path, oid: bytes) -> str:
    """Read the pinned object without checkout, smudge filters or text conversion."""
    key = oid.decode("ascii")
    if int(git_output(root, "cat-file", "-s", key)) > MAX_FILE_SIZE:
        raise ValueError("file exceeds size limit")
    data = git_output(root, "cat-file", "blob", key)
    if b"\0" in data:
        raise ValueError("binary file")
    return data.decode("utf-8")


def check(root: Path) -> int:
    """Compare the index Git selected for this commit with HEAD."""
    index = os.getenv("GIT_INDEX_FILE")
    records = iter(
        git_records(
            root,
            "diff",
            "--cached",
            "--raw",
            "--no-abbrev",
            "-z",
            "--no-renames",
            "--no-ext-diff",
            "--no-textconv",
            "--ignore-submodules=all",
            "--diff-filter=AMTU",
            "--",
            "*.py",
            index=Path(index) if index else None,
        )
    )
    status = 0
    for metadata, path in zip(records, records, strict=True):
        label = json.dumps(os.fsdecode(path))
        old_mode, mode, old, new, kind = metadata[1:].split()
        try:
            file = Path(os.fsdecode(path))
            if not python_name(file.name) or not all(
                map(visible_folder, file.parts[:-1])
            ):
                raise ValueError("excluded path")
            if kind not in (b"A", b"M") or not mode.startswith(b"100"):
                raise ValueError("unsupported file type or conflict")
            before = blob(root, old) if old_mode != b"000000" else ""
            hits = introduced_names(before, blob(root, new))
        except UnicodeError:
            print(f"{label} skipped: invalid UTF-8")
            status = 2
            continue
        except ValueError as error:
            print(f"{label} skipped: {error}")
            status = 2
            continue
        for hit in hits:
            row = hit["location"]["row"]
            print(f"{label}:{row} tool-detected F821 {json.dumps(hit['message'])}")
            status = max(status, 1)
    return status


if __name__ == "__main__":
    try:
        sys.exit(check(Path.cwd()))
    except ValueError:
        print("RepoGuard: staged comparison incomplete", file=sys.stderr)
        sys.exit(2)
