"""Discover Python paths using Git metadata only, without diff or clean filters."""

import os
import subprocess
from pathlib import Path


def git_output(root: Path, *args: str, index: Path | None = None) -> bytes:
    """Read raw Git data with the same restrictions for paths and blobs."""
    command = [
        "git",
        "--no-replace-objects",
        "--no-lazy-fetch",
        "--git-dir=.git",
        "--work-tree=.",
        "-c",
        "core.fsmonitor=false",
        *args,
    ]
    try:
        data = subprocess.check_output(
            command,
            cwd=root,
            timeout=10,
            stderr=subprocess.DEVNULL,
            env={
                **({"GIT_INDEX_FILE": str(index)} if index else {}),
                "PATH": os.defpath,
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_TERMINAL_PROMPT": "0",
            },
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise ValueError(
            "Cannot inspect Git changes. Check the repository and HEAD commit."
        ) from error
    return data


def git_records(root: Path, *args: str, index: Path | None = None) -> list[bytes]:
    data = git_output(root, *args, index=index)
    return data.split(b"\0")[:-1]


def python_candidates(root: Path) -> dict[str, str]:
    """Map paths to skip reasons. An empty reason requests an MCP comparison."""
    original = {}
    for record in git_records(root, "ls-tree", "-rz", "HEAD"):
        metadata, name = record.split(b"\t", 1)
        if name.endswith(b".py"):
            original[os.fsdecode(name)] = metadata.startswith(b"100")
    current = set()
    deleted = set()
    # Unlike git status, listing names does not run repository clean filters.
    for record in git_records(
        root,
        "ls-files",
        "-zt",
        "--cached",
        "--deleted",
        "--others",
        "--exclude-standard",
        "--",
        "*.py",
    ):
        path = os.fsdecode(record[2:])
        if record.startswith(b"R "):
            deleted.add(path)
        else:
            current.add(path)
    candidates = {}
    for path in sorted(original.keys() | current):
        if path not in original:
            reason = "new (absent from HEAD)"
        elif path not in current or path in deleted:
            reason = "deleted"
        elif not original[path]:
            reason = "not a regular file at HEAD"
        elif not path.isprintable() or "\\" in path:
            reason = "unsupported filename"
        else:
            reason = ""
        candidates[path] = reason
    return candidates
