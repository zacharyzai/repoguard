"""Review repository source through MCP or a standalone Python file."""

import argparse
import asyncio
import json
import sys
from pathlib import Path

from app.config import MAX_FILE_SIZE
from app.llm.ollama_client import OllamaClient
from app.mcp.changes import python_candidates
from app.mcp.client import inspect_repository, repository_session, tool_text
from app.rag.context_builder import build_context, fit_context
from app.rag.document_loader import load_documents
from app.rag.retriever import retrieve, review_query
from app.review_loop import review_with_tools
from app.validation import format_static, lint, static_review, validate


def repository_root(path: Path) -> Path | None:
    """Keep the original path components so MCP can reject links and traversal."""
    absolute = path.absolute()
    cwd = Path.cwd()
    for root in (cwd, *cwd.parents, *absolute.parents):
        if (root / ".git").exists():
            if not absolute.is_relative_to(root):
                raise ValueError("File outside the current repository")
            return root
    return None


def review_source(path: Path, *, diff: bool = False, checks: bool = False) -> str:
    root = repository_root(path)
    if root:
        relative = path.absolute().relative_to(root).as_posix()
        try:
            return asyncio.run(
                inspect_repository(root, relative, diff=diff, checks=checks)
            )
        except (OSError, ExceptionGroup) as error:
            raise RuntimeError("MCP repository read failed") from error
    if diff:
        raise ValueError("--diff requires a Git repository")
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


def review_context(root: Path, name: str, code: str, *, diff: bool) -> str:
    """Select the same bounded reference records for CLI and dashboard reviews."""
    query = review_query(code, diff=diff)
    candidates = build_context(retrieve(query, load_documents(root)))
    return fit_context(code, name, candidates)


def checked_diff(payload: str) -> tuple[str, dict]:
    """Unpack local evidence without forwarding it as model input."""
    report = json.loads(payload)
    return report["diff"], report["ruff"]


def print_review(findings: str, options: dict[str, str]) -> None:
    print("[model-suspected] UNVERIFIED (AI-generated; no tests were run)")
    if "context" in options:
        records = options["context"].splitlines()
        refs = [json.loads(line)["source"] for line in records]
        print("References supplied:", ", ".join(refs) or "none")
    print(findings)


async def review_changes(root: Path, *, context: bool, preview: bool) -> bool:
    """Read one bounded diff at a time. Return false for incomplete coverage."""
    candidates = python_candidates(root)
    if not candidates:
        print("No Python changes since HEAD.")
        return True
    client = None
    reviewed = skipped = failed = 0
    async with repository_session(root) as session:
        for path, reason in candidates.items():
            label = json.dumps(path, ensure_ascii=False)
            if reason:
                print(f"Skipped {label}: {reason}")
                skipped += 1
                continue
            try:
                result = await session.call_tool(
                    "get_git_diff", {"path": path, "checks": not preview}
                )
                payload = tool_text(result)
            except ValueError as error:
                print(f"Skipped {label}: {error}")
                skipped += 1
                continue
            if not payload.strip():
                continue
            if preview:
                diff = payload
            else:
                diff, evidence = checked_diff(payload)
            print(f"\nChanges since HEAD: {label}", flush=True)
            try:
                options = {}
                if context or preview:
                    records = review_context(root, path, diff, diff=True)
                    if preview:
                        print(records or "No matching references within budget.")
                        reviewed += 1
                        continue
                    options["context"] = records
                print(format_static(evidence), flush=True)
                if client is None:
                    client = OllamaClient()
                findings = client.analyze_diff(diff, source_name=path, **options)
                print_review(findings, options)
                reviewed += 1
            except (OSError, ValueError, RuntimeError) as error:
                print(f"Failed {label}: {error}")
                failed += 1
    action = "Previewed" if preview else "Reviewed"
    print(f"{action}: {reviewed} | Skipped: {skipped} | Failed: {failed}")
    return not (skipped or failed)


def main() -> None:
    """Review one Python file or Python edits across the working tree."""
    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("--diff", action="store_true", help="Review changes since HEAD")
    parser.add_argument(
        "--agent",
        action="store_true",
        help="Allow up to two scoped MCP helper reads in three local model turns",
    )
    parser.add_argument(
        "--allow-read",
        action="append",
        default=[],
        metavar="HELPER.py",
        help="Approve a Git-root-relative Python helper for --agent (max two)",
    )
    parser.add_argument(
        "--validate", action="store_true", help="Check structured findings"
    )
    parser.add_argument(
        "--approve-division",
        metavar="SHA256",
        help="Approve isolated buggy_function(10) scenario for this digest",
    )
    parser.add_argument(
        "--pytest-image", help="Trusted local Docker image ID (sha256:...)"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--context", action="store_true", help="Include local references")
    mode.add_argument("--retrieve", action="store_true", help="Preview references")
    parser.add_argument(
        "--changed",
        action="store_true",
        help="Review saved Python changes across the repository since HEAD",
    )
    parser.add_argument("file_path", type=Path, nargs="?")
    args = parser.parse_args()
    file_path = args.file_path
    if args.allow_read and not args.agent:
        parser.error("--allow-read requires --agent")
    if args.agent and (
        args.changed
        or args.validate
        or args.retrieve
        or args.approve_division
        or args.pytest_image
        or not 1 <= len(args.allow_read) <= 2
    ):
        parser.error(
            "--agent needs one or two --allow-read paths and a single review target"
        )
    if args.changed:
        if (
            file_path
            or args.diff
            or args.validate
            or args.approve_division
            or args.pytest_image
        ):
            parser.error("--changed accepts only --context or --retrieve and no path")
    elif file_path is None:
        parser.error("Provide a Python file or use --changed")

    try:
        if args.changed:
            root = repository_root(Path.cwd())
            if root is None:
                raise ValueError("--changed requires a Git repository")
            try:
                complete = asyncio.run(
                    review_changes(root, context=args.context, preview=args.retrieve)
                )
            except (OSError, ExceptionGroup) as error:
                raise RuntimeError("MCP batch review interrupted") from error
            if not complete:
                sys.exit(1)
            return
        if args.validate and (args.diff or args.retrieve):
            raise ValueError("Validation requires a whole file without --retrieve")
        if args.approve_division or args.pytest_image:
            if not (args.validate and args.approve_division and args.pytest_image):
                raise ValueError(
                    "Use --validate, --approve-division and --pytest-image together"
                )
        if not file_path.exists():
            raise ValueError(f"File not found: {file_path}")
        checking_diff = args.diff and not args.retrieve
        if args.agent:
            root = repository_root(file_path)
            if root is None:
                raise ValueError("--agent requires a Git working tree")
        code = review_source(file_path, diff=args.diff, checks=checking_diff)
        if args.diff and not code.strip():
            print("No changes since HEAD. Skipping AI review.")
            return
        if not code.strip():
            raise ValueError("Source file is empty")
        if checking_diff:
            code, evidence = checked_diff(code)
        options = {}
        if args.context or args.retrieve:
            root = repository_root(file_path)
            if root is None:
                raise ValueError("Document retrieval requires a Git repository")
            context = review_context(root, str(file_path), code, diff=args.diff)
            if args.retrieve:
                print(context or "No matching references within budget.")
                return
            options["context"] = context
        if args.validate:
            static = lint(code)
            try:
                reply = OllamaClient().structured_findings(
                    code, str(file_path), **options
                )
                report = validate(
                    code,
                    str(file_path),
                    reply,
                    approval=args.approve_division,
                    image=args.pytest_image,
                    static=static,
                )
            except (RuntimeError, ValueError):
                # Preserve independent diagnostics without accepting partial candidates.
                report = validate(code, str(file_path), "[]", static=static)
                report["model_error"] = "Model unavailable or response invalid"
                print(json.dumps(report, indent=2))
                sys.exit(1)
            print(json.dumps(report, indent=2))
            return
        if not args.diff:
            evidence = static_review(code)
        print(format_static(evidence), flush=True)
        client = OllamaClient()
        if args.agent:
            name = file_path.absolute().relative_to(root).as_posix()
            findings = review_with_tools(
                client, root, name, code, args.allow_read, diff=args.diff, **options
            )
            print_review(findings, options)
            return
        if args.diff:
            findings = client.analyze_diff(code, source_name=str(file_path), **options)
            print("AI Change Review Findings:")
        else:
            findings = client.analyze_code(code, source_name=str(file_path), **options)
            print("AI Code Review Findings:")
        print_review(findings, options)
    except (ValueError, RuntimeError) as error:
        print(f"Error: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
