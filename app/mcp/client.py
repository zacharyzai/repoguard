"""Inspect a repository using the local MCP server."""

import argparse
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import TextContent


async def inspect_repository(root: Path, path: str | None = None) -> str:
    server = StdioServerParameters(
        command=sys.executable, args=["-I", "-B", "-m", "app.mcp.server", str(root)]
    )
    async with stdio_client(server) as streams, ClientSession(*streams) as session:
        await session.initialize()
        if path is None:
            result = await session.call_tool("list_files", {})
        else:
            result = await session.call_tool("read_file", {"path": path})
        output = "\n".join(c.text for c in result.content if isinstance(c, TextContent))
        failed = result.isError
    if failed:
        raise ValueError(output)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("path", nargs="?")
    args = parser.parse_args()
    try:
        print(asyncio.run(inspect_repository(args.root, args.path)))
    except ValueError as error:
        parser.exit(1, f"{error}\n")
