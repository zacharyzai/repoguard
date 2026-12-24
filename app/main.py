"""Review repository source through MCP or a standalone Python file."""

import asyncio
import sys
from pathlib import Path

from app.config import MAX_FILE_SIZE
from app.llm.ollama_client import OllamaClient
from app.mcp.client import inspect_repository


def review_source(path: Path) -> str:
    """Keep the original path components so MCP can reject links and traversal."""
    absolute = path.absolute()
    cwd = Path.cwd()
    for root in (cwd, *cwd.parents, *absolute.parents):
        if (root / ".git").exists():
            if not absolute.is_relative_to(root):
                raise ValueError("File outside the current repository")
            relative = absolute.relative_to(root).as_posix()
            try:
                return asyncio.run(inspect_repository(root, relative))
            except (OSError, ExceptionGroup) as error:
                raise RuntimeError("MCP repository read failed") from error
    return read_python_file(path)


def read_python_file(file_path: Path) -> str:
    """Read a small UTF-8 Python source file after basic safety checks."""
    if not file_path.is_file():
        raise ValueError(f"File not found: {file_path}")
    if file_path.suffix.lower() != ".py":
        raise ValueError("Only Python (.py) files are supported")

    try:
        size = file_path.stat().st_size
    except OSError as error:
        raise ValueError(f"Cannot inspect file: {error}") from error
    if size > MAX_FILE_SIZE:
        raise ValueError(
            f"File is too large ({size} bytes); maximum is {MAX_FILE_SIZE} bytes"
        )

    try:
        return file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("File must be valid UTF-8 text") from error
    except OSError as error:
        raise ValueError(f"Cannot read file: {error}") from error


def main() -> None:
    """Analyze one Python file with the configured local Ollama model."""
    if len(sys.argv) != 2:
        print("Usage: python -m app.main <file_path>")
        sys.exit(1)

    file_path = Path(sys.argv[1])

    try:
        if not file_path.exists():
            raise ValueError(f"File not found: {file_path}")
        code = review_source(file_path)
        if not code.strip():
            raise ValueError("Source file is empty")
        findings = OllamaClient().analyze_code(code, source_name=str(file_path))
        print("AI Code Review Findings:")
        print("Status: UNVERIFIED (AI-generated; no tests or analysis were run)")
        print(findings)
    except (ValueError, RuntimeError) as error:
        print(f"Error: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
