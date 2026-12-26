"""Real temporary Git workspaces and MCP reads. Review inputs stay inert."""

import subprocess
import sys
from unittest.mock import patch

import pytest

from app.main import main
from app.mcp.changes import python_candidates
from app.mcp.repository_tools import Repository


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def git(*args):
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.org",
                "-c",
                "commit.gpgsign=false",
                "-c",
                "core.hooksPath=/dev/null",
                *args,
            ],
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )

    git("init", "-q")
    return tmp_path, git


def run(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["repoguard", "--changed", *args])
    main()


def test_direct_reads_enforce_listing_rules_without_rescanning(workspace):
    root, _ = workspace
    repo = Repository(root)
    for path in (
        "ok.py",
        ".hidden.py",
        "venv/lib.py",
        "__pycache__/tmp.py",
        ".hidden/file.py",
        "sub/module.py",
        "note.md",
    ):
        target = root / path
        target.parent.mkdir(exist_ok=True)
        target.write_text("pass")
    (root / "sub/.git").mkdir()
    assert repo.list_files() == ["ok.py"]
    with patch.object(repo, "list_files", side_effect=AssertionError):
        assert repo.read_file("ok.py") == "pass"
        for name in (
            ".hidden.py",
            "venv/lib.py",
            "__pycache__/tmp.py",
            ".hidden/file.py",
            "sub/module.py",
            "note.md",
            "./ok.py",
        ):
            with pytest.raises(ValueError, match="supported file list"):
                repo.read_file(name)


def test_one_review_per_changed_file(workspace, monkeypatch, capsys):
    root, git = workspace
    (root / "lib").mkdir()
    division = root / "lib" / "a file.py"
    division.write_text("return_value = 10 / 2\n")
    other = root / "b.py"
    other.write_text("ok = True\n")
    (root / ".gitignore").write_text("private.py\n")
    (root / "same.py").write_text("pass\n")
    (root / "notes.md").write_text("text")
    git("add", ".")
    git("commit", "-qm", "base")
    division.write_text("return_value = 10 / 3\n")
    other.write_text("ok = False\n")
    git("add", ".")
    division.write_text("return_value = 10 / 0\n")
    (root / "notes.md").write_text("changed")
    (root / "private.py").write_text("private")
    monkeypatch.chdir(root / "lib")
    with patch("app.main.OllamaClient") as model:
        review = model.return_value.analyze_diff
        review.return_value = "suspected bug"
        run(monkeypatch)
        assert [c.kwargs["source_name"] for c in review.call_args_list] == [
            "b.py",
            "lib/a file.py",
        ]
        first, second = [c.args[0] for c in review.call_args_list]
        assert "+ok = False" in first and "10 /" not in first
        assert "-return_value = 10 / 2" in second and "+return_value = 10 / 0" in second
        assert "10 / 3" not in second
        model.return_value.analyze_code.assert_not_called()
    output = capsys.readouterr().out
    assert output.count("UNVERIFIED") == 2
    assert "Reviewed: 2 | Skipped: 0 | Failed: 0" in output
    assert "private.py" not in output and "same.py" not in output


def test_skips_continue_and_partial_review_exits_nonzero(
    workspace, monkeypatch, capsys
):
    root, git = workspace
    for name in ("removed.py", "gone.py", "ok.py", "link.py", "large.py", "broken.py"):
        (root / name).write_text("pass\n")
    git("add", ".")
    git("commit", "-qm", "base")
    git("rm", "-q", "removed.py")
    (root / "gone.py").unlink()
    (root / "added.py").write_text("private")
    git("add", "added.py")
    (root / "new file.py").write_text("private")
    (root / "link.py").unlink()
    (root / "link.py").symlink_to(root / "added.py")
    (root / "large.py").write_bytes(b"x" * 30000)
    (root / "broken.py").write_bytes(b"\xff")
    (root / "ok.py").write_text("x = 1\n")
    with patch("app.main.OllamaClient") as model, pytest.raises(SystemExit) as exc:
        model.return_value.analyze_diff.return_value = "review"
        run(monkeypatch)
    assert exc.value.code == 1
    calls = model.return_value.analyze_diff.call_args_list
    assert len(calls) == 1 and calls[0].kwargs["source_name"] == "ok.py"
    output = capsys.readouterr().out
    for name, reason in [
        ("added.py", "new"),
        ("new file.py", "new"),
        ("removed.py", "deleted"),
        ("gone.py", "deleted"),
        ("link.py", "supported"),
        ("large.py", "too large"),
        ("broken.py", "utf-8"),
    ]:
        assert any(name in row and reason in row.lower() for row in output.splitlines())
    assert "Reviewed: 1 | Skipped: 7 | Failed: 0" in output
    assert "private" not in output


def test_model_failure_continues_with_separate_context(workspace, monkeypatch, capsys):
    root, git = workspace
    for name in ("a.py", "b.py"):
        (root / name).write_text("pass\n")
    git("add", ".")
    git("commit", "-qm", "base")
    (root / "a.py").write_text("raise ValueError('empty input')\n")
    (root / "b.py").write_text("return_value = 10 / 0\n")
    with (
        patch("app.main.OllamaClient") as model,
        patch(
            "app.main.review_context",
            side_effect=['{"source":"rule:1"}', '{"source":"rule:2"}'],
        ) as lookup,
        pytest.raises(SystemExit) as exit_info,
    ):
        model.return_value.analyze_diff.side_effect = [RuntimeError("offline"), "check"]
        run(monkeypatch, "--context")
    assert exit_info.value.code == 1
    assert [
        c.kwargs["context"] for c in model.return_value.analyze_diff.call_args_list
    ] == [
        '{"source":"rule:1"}',
        '{"source":"rule:2"}',
    ]
    assert [c.args[1] for c in lookup.call_args_list] == ["a.py", "b.py"]
    assert all(c.kwargs["diff"] for c in lookup.call_args_list)
    output = capsys.readouterr().out
    assert 'Failed "a.py": offline' in output
    assert "Reviewed: 1 | Skipped: 0 | Failed: 1" in output


def test_no_head_then_clean_then_preview(workspace, monkeypatch, capsys):
    root, git = workspace
    with pytest.raises(ValueError, match="HEAD"):
        python_candidates(root)
    path = root / "guard.py"
    path.write_text("if not code.strip():\n    raise ValueError('empty')\n")
    git("add", ".")
    git("commit", "-qm", "base")
    (root / "docs").mkdir()
    (root / "docs/validation-rules.md").write_text("Reject empty code.strip")
    with patch("app.main.OllamaClient") as model:
        run(monkeypatch)
        assert "Reviewed: 0" in capsys.readouterr().out
        path.write_text("pass\n")
        run(monkeypatch, "--retrieve")
        assert "docs/validation-rules.md:1" in capsys.readouterr().out
        model.assert_not_called()


@pytest.mark.parametrize(
    "args", [["file.py"], ["--diff"], ["--validate"], ["--pytest-image", "x"]]
)
def test_incompatible_modes(monkeypatch, args):
    with pytest.raises(SystemExit) as error:
        run(monkeypatch, *args)
    assert error.value.code == 2
