"""Shared bounded reads for paths approved by each caller's allowlist."""

import os
import stat
from pathlib import Path


def read_bytes(root: Path, path: str, limit: int) -> bytes:
    """Return up to limit + 1 bytes so callers can detect oversized inputs."""
    parts = Path(path).parts
    if not parts or Path(path).is_absolute() or ".." in parts or limit < 0:
        raise ValueError("Invalid repository read")
    flags = os.O_RDONLY | os.O_NOFOLLOW
    directory = os.open(root, flags | os.O_DIRECTORY)
    try:
        for part in parts[:-1]:
            child = os.open(part, flags | os.O_DIRECTORY, dir_fd=directory)
            os.close(directory)
            directory = child
            try:
                os.stat(".git", dir_fd=directory, follow_symlinks=False)
            except FileNotFoundError:
                continue
            raise ValueError("Nested repository")
        fd = os.open(parts[-1], flags | os.O_NONBLOCK, dir_fd=directory)
    finally:
        os.close(directory)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("Expected a regular file")
        return stream.read(limit + 1)
