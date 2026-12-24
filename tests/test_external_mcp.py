"""Opt-in compatibility check using the independent MCP Inspector CLI."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.skipif(
    os.getenv("REPOGUARD_TEST_INSPECTOR") != "1",
    reason="Requires the optional cached MCP Inspector CLI",
)
def test_external_inspector(tmp_path: Path):
    root = tmp_path / "sample project"
    root.mkdir()

    def git(*args: str):
        subprocess.run(
            [
                "git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args,
            ],
            cwd=root, check=True,
        )

    git("init", "-q")
    source = root / "divide.py"
    source.write_text("def divide(x):\n    return x / 2\n")
    git("add", "divide.py")
    git("commit", "-qm", "baseline")
    edited = "def divide(x):\n    return x / 0\n"
    source.write_text(edited)
    (tmp_path / "outside.py").write_text("private marker")

    def inspector(*args: str, denied: bool = False):
        result = subprocess.run(
            [
                "npx", "--offline", "--yes", "@modelcontextprotocol/inspector@2.13.0",
                "--cli", sys.executable, "-I", "-B", "-m", "app.mcp.server", str(root),
                "--method", *args,
            ],
            cwd=tmp_path, capture_output=True, text=True, timeout=30,
        )
        if denied:
            assert result.returncode != 0
            assert "private marker" not in result.stdout + result.stderr
        else:
            result.check_returncode()
        # Inspector can append a second JSON diagnostic for a failed call.
        response, _ = json.JSONDecoder().raw_decode(result.stdout.lstrip())
        assert response.get("isError", False) == denied
        return response

    tools = inspector("tools/list")["tools"]
    assert {tool["name"] for tool in tools} == {
        "list_files", "get_repository_structure", "read_file", "get_git_diff",
    }

    def call(name: str, *args: str):
        return inspector("tools/call", "--tool-name", name, *args)["structuredContent"][
            "result"
        ]

    assert call("list_files") == ["divide.py"]
    assert call("get_repository_structure") == "divide.py"
    assert call("read_file", "--tool-arg", "path=divide.py") == edited
    diff = call("get_git_diff", "--tool-arg", "path=divide.py")
    assert "-    return x / 2\n+    return x / 0" in diff
    denial = inspector(
        "tools/call", "--tool-name", "read_file", "--tool-arg", "path=../outside.py",
        denied=True,
    )
    assert "outside the supported file list" in denial["content"][0]["text"]
