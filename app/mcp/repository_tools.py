"""Read Python files from a fixed local Git working tree on macOS/Linux."""

import json
import os
import subprocess
from difflib import unified_diff
from pathlib import Path

from app.config import MAX_FILE_SIZE
from app.repository_io import read_bytes


def visible_folder(name: str) -> bool:
    return not name.startswith(".") and name not in {"venv", "__pycache__"}


def python_name(name: str) -> bool:
    return name.endswith(".py") and not name.startswith(".")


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
                name
                for name in folders
                if visible_folder(name)
                and not (base / name).is_symlink()
                and not (base / name / ".git").exists()
            ]
            for name in names:
                path = base / name
                if python_name(name) and not path.is_symlink() and path.is_file():
                    files.append(path.relative_to(self.root).as_posix())
        return sorted(files)

    def get_repository_structure(self) -> str:
        """Group listed Python files by folder without reading source."""
        lines = []
        previous: list[str] = []
        for path in self.list_files():
            *folders, filename = path.split("/")
            for depth, folder in enumerate(folders):
                if folders[: depth + 1] != previous[: depth + 1]:
                    lines.append("  " * depth + folder + "/")
            lines.append("  " * len(folders) + filename)
            previous = folders
        return "\n".join(lines) or "No supported Python files."

    def read_file(self, path: str) -> str:
        """Read a listed UTF-8 source file without following symlinks."""
        # Apply the same name policy without walking the whole tree per batch
        # item. The descriptor-based reader rejects links and nested Git roots.
        *folders, filename = path.split("/")
        if not python_name(filename) or not all(map(visible_folder, folders)):
            raise ValueError("Path is outside the supported file list")
        try:
            data = read_bytes(self.root, path, MAX_FILE_SIZE)
        except (OSError, ValueError) as error:
            raise ValueError("Path is outside the supported file list") from error
        if len(data) > MAX_FILE_SIZE:
            raise ValueError("File too large")
        return data.decode("utf-8")

    def get_git_diff(self, path: str, checks: bool = False) -> str:
        """Compare a supported working file with HEAD, including staged edits."""
        current = self.read_file(path)
        # Read the raw Git object, avoiding repository diff drivers and filters.
        command = [
            "git",
            "--no-replace-objects",
            "--no-lazy-fetch",
            "--git-dir=.git",
            "cat-file",
        ]
        options = {
            "cwd": self.root,
            "env": {
                "PATH": os.defpath,
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_TERMINAL_PROMPT": "0",
            },
            "stderr": subprocess.DEVNULL,
            "timeout": 10,
        }
        try:
            # Pin the object ID so a concurrent commit cannot change the sized blob.
            metadata = subprocess.check_output(
                [*command, "--batch-check", "-z"],
                input=f"HEAD:{path}\0".encode(),
                **options,
            ).split()
            if len(metadata) != 3 or metadata[1] != b"blob":
                raise ValueError("Expected a commit and a file tracked at HEAD")
            object_id, _, size = metadata
            if int(size) > MAX_FILE_SIZE:
                raise ValueError("Committed file too large")
            original = subprocess.check_output(
                [*command, "blob", object_id.decode("ascii")], **options
            ).decode("utf-8")
        except (OSError, subprocess.SubprocessError) as error:
            raise ValueError("Cannot read Git HEAD") from error

        lines = unified_diff(
            original.splitlines(keepends=True),
            current.splitlines(keepends=True),
            fromfile=f"a/{path}",
            tofile=f"b/{path}",
        )
        diff = "".join(
            line if line.endswith("\n") else line + "\n\\ No newline at end of file\n"
            for line in lines
        )
        if len(diff.encode()) > MAX_FILE_SIZE:
            raise ValueError("Diff too large")
        if checks and diff:
            # Both full texts stay here. Only the patch and diagnostics cross MCP.
            from app.validation import static_review

            return json.dumps({"diff": diff, "ruff": static_review(current, original)})
        return diff
