"""Serve a single operator-selected repository over standard input/output."""

import argparse
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from app.mcp.repository_tools import Repository


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    repo = Repository(parser.parse_args().root)
    server = FastMCP("RepoGuard")
    server.tool()(repo.list_files)
    server.tool()(repo.get_repository_structure)
    server.tool()(repo.read_file)
    server.tool()(repo.get_git_diff)
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
