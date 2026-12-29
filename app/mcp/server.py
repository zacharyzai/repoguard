"""Serve a single operator-selected repository over standard input/output."""

import argparse
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from app.mcp.repository_tools import Repository


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--helper")
    args = parser.parse_args()
    repo = Repository(args.root)
    server = FastMCP("RepoGuard")
    if args.helper is None:
        server.tool()(repo.list_files)
        server.tool()(repo.get_repository_structure)
        server.tool()(repo.read_file)
        server.tool()(repo.get_git_diff)
    else:

        @server.tool()
        def read_file(path: str) -> str:
            """Read the single operator-approved helper."""
            if path != args.helper:
                raise ValueError("Outside helper approval")
            return repo.read_file(path)

    server.run(transport="stdio")


if __name__ == "__main__":
    main()
