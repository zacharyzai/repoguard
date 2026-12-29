"""Inspect a repository using the local MCP server."""

import argparse
import asyncio
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import CallToolResult, TextContent


@asynccontextmanager
async def repository_session(root: Path, *, helper: str | None = None):
    """Share one local MCP subprocess across reads for the same workspace."""
    scope = [] if helper is None else ["--helper=" + helper]
    server = StdioServerParameters(
        command=sys.executable,
        args=["-I", "-B", "-m", "app.mcp.server", str(root), *scope],
    )
    async with stdio_client(server) as streams, ClientSession(*streams) as session:
        await session.initialize()
        yield session


def tool_text(result: CallToolResult) -> str:
    output = "\n".join(c.text for c in result.content if isinstance(c, TextContent))
    if result.isError:
        raise ValueError(output)
    return output


async def read_helper(root: Path, path: str) -> str:
    """Give this subprocess authority over just the selected helper."""
    async with repository_session(root, helper=path) as session:
        return tool_text(await session.call_tool("read_file", {"path": path}))


async def inspect_repository(
    root: Path,
    path: str | None = None,
    *,
    diff: bool = False,
    structure: bool = False,
    checks: bool = False,
) -> str:
    if structure and (diff or path is not None):
        raise ValueError("--structure takes only a repository root")
    if diff and path is None:
        raise ValueError("--diff requires a Python file path")
    async with repository_session(root) as session:
        if path is None:
            tool = "get_repository_structure" if structure else "list_files"
            result = await session.call_tool(tool, {})
        else:
            arguments = {"path": path}
            if diff and checks:
                arguments["checks"] = True
            result = await session.call_tool(
                "get_git_diff" if diff else "read_file", arguments
            )
    return tool_text(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("path", nargs="?")
    parser.add_argument("--diff", action="store_true", help="Compare with HEAD")
    parser.add_argument("--structure", action="store_true", help="Show Python tree")
    args = parser.parse_args()
    try:
        output = asyncio.run(
            inspect_repository(
                args.root, args.path, diff=args.diff, structure=args.structure
            )
        )
        if args.diff:
            print(output or "No changes since HEAD.", end="" if output else "\n")
        else:
            print(output)
    except ValueError as error:
        parser.exit(1, f"{error}\n")
