"""Read Python files from a fixed local Git working tree on macOS/Linux."""

import os
import stat
from pathlib import Path

from app.config import MAX_FILE_SIZE


class Repository:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve(strict=True)
        if not (self.root / ".git").exists():
            raise ValueError("Expected a Git working tree root")

    def list_files(self) -> list[str]:
        """List visible Python paths, skipping symlinks and nested repositories."""
        files = []
        for directory, folders, names in os.walk(self.root):
            base = Path(directory)
            folders[:] = [
                name for name in folders
                if not name.startswith(".") and name not in {"venv", "__pycache__"}
                and not (base / name).is_symlink()
                and not (base / name / ".git").exists()
            ]
            for name in names:
                path = base / name
                if (name.endswith(".py") and not name.startswith(".")
                        and not path.is_symlink() and path.is_file()):
                    files.append(path.relative_to(self.root).as_posix())
        return sorted(files)

    def read_file(self, path: str) -> str:
        """Read a listed UTF-8 source file without following symlinks."""
        if path not in self.list_files():
            raise ValueError("Path is outside the supported file list")
        # Anchor each lookup to an open directory, even if a path changes.
        parts = Path(path).parts
        flags = os.O_RDONLY | os.O_NOFOLLOW
        directory = os.open(self.root, flags | os.O_DIRECTORY)
        try:
            for part in parts[:-1]:
                child = os.open(part, flags | os.O_DIRECTORY, dir_fd=directory)
                os.close(directory)
                directory = child
            fd = os.open(parts[-1], flags | os.O_NONBLOCK, dir_fd=directory)
        finally:
            os.close(directory)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError("Expected a regular file")
            data = stream.read(MAX_FILE_SIZE + 1)
        if len(data) > MAX_FILE_SIZE:
            raise ValueError("File too large")
        return data.decode("utf-8")
