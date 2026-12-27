"""Only Git and Ruff consume these temporary fixtures. Python never imports them."""

import subprocess

import pytest

from app import staged
from evaluations import evaluate_staged


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.delenv("GIT_INDEX_FILE", raising=False)

    def git(*args):
        subprocess.run(
            [
                "git",
                "-c",
                "core.hooksPath=/dev/null",
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.org",
                "-c",
                "commit.gpgsign=false",
                *args,
            ],
            cwd=tmp_path,
            check=True,
        )

    git("init", "-q")
    return git


def test_partial_stage(tmp_path, repo, capsys):
    file = tmp_path / "my file.py"
    original = "def read(source):\n    return source.strip()\n"
    file.write_text(original)
    repo("add", ".")
    repo("commit", "-qm", "baseline")
    file.write_text(original.replace("return source", "return soruce"))
    repo("add", ".")
    file.write_text(original)
    assert staged.check(tmp_path) == 1
    output = capsys.readouterr().out
    assert "my file.py" in output and ":2 tool-detected F821" in output
    assert "soruce" in output
    file.write_text("# moved\n" + original)
    repo("add", ".")
    file.write_text("print(unstaged)\n")
    assert staged.check(tmp_path) == 0
    assert not capsys.readouterr().out


def test_first_commit_and_temporary_index(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setenv("GIT_INDEX_FILE", str(tmp_path / ".git" / "index.test"))
    (tmp_path / "new.py").write_text("print(missing)  # noqa\nprint(missing)\n")
    repo("add", ".")
    assert staged.check(tmp_path) == 1
    output = capsys.readouterr().out
    assert output.count("missing") == 1
    assert "new.py" in output


def test_shift_and_other_rules():
    assert staged.introduced_names("print(old)", "assert True\nprint(old)") == []


def test_skips(tmp_path, repo, capsys):
    (tmp_path / "link.py").symlink_to("outside")
    (tmp_path / "big.py").write_bytes(b"x" * (staged.MAX_FILE_SIZE + 1))
    (tmp_path / "bad.py").write_bytes(b"\xff")
    (tmp_path / "syntax.py").write_text("if :")
    (tmp_path / "ok.py").write_text("print(typo)")
    repo("add", ".")
    assert staged.check(tmp_path) == 2
    output = capsys.readouterr().out
    for reason in ["unsupported file", "size limit", "invalid UTF-8", "syntax", "typo"]:
        assert reason in output


def test_failed_tool(monkeypatch, tmp_path, repo, capsys):
    (tmp_path / "new.py").write_text("print(typo)")
    repo("add", ".")
    monkeypatch.setattr(staged, "lint", lambda text: ({"error": "failure"}, []))
    assert staged.check(tmp_path) == 2
    assert "Ruff unavailable" in capsys.readouterr().out
    assert not evaluate_staged.screen()["eligible"]


def test_policy_labels():
    assert evaluate_staged.screen()["eligible"]
