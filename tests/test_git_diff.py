import asyncio
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from app.main import main
from app.mcp.client import inspect_repository
from app.mcp.repository_tools import Repository


def test_git_diff(tmp_path: Path, monkeypatch, capsys):
    def git(*args: str):
        subprocess.run(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
             "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
            cwd=tmp_path, check=True,
        )

    git("init", "-q")
    repo = Repository(tmp_path)
    source = tmp_path / "demo.py"
    source.write_text("def divide(x):\n    return x / 2\n")
    with pytest.raises(ValueError, match="commit"):
        repo.get_git_diff("demo.py")
    git("add", "demo.py")
    git("commit", "-qm", "baseline")
    assert repo.get_git_diff("demo.py") == ""
    source.write_text("def divide(x):\n    return x / 3\n")
    git("add", "demo.py")
    assert "+    return x / 3" in repo.get_git_diff("demo.py")
    source.write_text("def divide(x):\n    return x / 0\n")
    diff = asyncio.run(inspect_repository(tmp_path, "demo.py", diff=True))
    assert "--- a/demo.py\n+++ b/demo.py\n@@ -1,2 +1,2 @@" in diff
    assert "-    return x / 2\n+    return x / 0" in diff
    assert "x / 3" not in diff
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["main.py", "--diff", "demo.py"])
    with patch("app.main.OllamaClient") as model:
        model.return_value.analyze_diff.return_value = "Division by zero"
        main()
        model.return_value.analyze_diff.assert_called_once_with(
            diff, source_name="demo.py"
        )
        model.return_value.analyze_code.assert_not_called()
    output = capsys.readouterr().out
    assert "UNVERIFIED" in output and "Division by zero" in output
    with pytest.raises(ValueError, match="supported file list"):
        repo.get_git_diff("../demo.py")
    (tmp_path / "new.py").write_text("pass")
    with pytest.raises(ValueError, match="tracked"):
        repo.get_git_diff("new.py")
    # Removing a binding changes the meaning of an unchanged use outside the hunk.
    # The evidence-enabled call must compare complete files but return only the patch.
    tail = "\n" * 8 + "print(limit)\nprint(previous_issue)\n"
    source.write_text("limit = 1\n" + tail)
    git("add", "demo.py")
    git("commit", "-qm", "define limit")
    source.write_text("# removed binding\n" + tail)
    payload = asyncio.run(
        inspect_repository(tmp_path, "demo.py", diff=True, checks=True)
    )
    report = json.loads(payload)
    assert "print(limit)" not in report["diff"]
    assert "previous_issue" not in payload
    hits = report["ruff"]["findings"]
    assert [(d["rule"], d["line"]) for d in hits] == [("F821", 10)]
    assert "limit" in hits[0]["message"]
    monkeypatch.setattr("app.mcp.repository_tools.MAX_FILE_SIZE", 5)
    with pytest.raises(ValueError, match="too large"):
        repo.get_git_diff("demo.py")
    source.write_text("pass")
    with pytest.raises(ValueError, match="Committed file too large"):
        repo.get_git_diff("demo.py")
