import asyncio
from pathlib import Path

import pytest

from app.mcp.client import inspect_repository
from app.mcp.repository_tools import Repository


def test_repository_boundary(tmp_path: Path, monkeypatch):
    root = tmp_path / "project"
    (root / ".git").mkdir(parents=True)
    (root / "src").mkdir()
    source = root / "src/demo.py"
    source.write_text("raise Exception()", encoding="utf-8")
    outside = tmp_path / "outside.py"
    outside.write_text("private", encoding="utf-8")
    (root / "link.py").symlink_to(outside)
    (root / "linked").symlink_to(tmp_path)
    repo = Repository(root)
    assert repo.list_files() == ["src/demo.py"]
    assert repo.get_repository_structure() == "src/\n  demo.py"
    for path in ("../outside.py", str(outside), "link.py", "linked/outside.py"):
        with pytest.raises(ValueError, match="supported file list"):
            repo.read_file(path)
    monkeypatch.setattr("app.mcp.repository_tools.MAX_FILE_SIZE", 4)
    with pytest.raises(ValueError, match="too large"):
        repo.read_file("src/demo.py")
    source.write_bytes(b"\xff")
    with pytest.raises(UnicodeDecodeError):
        repo.read_file("src/demo.py")


def test_structure(tmp_path: Path):
    (tmp_path / ".git").mkdir()
    repo = Repository(tmp_path)
    assert repo.get_repository_structure() == "No supported Python files."
    for name in ("app/a.py", "app/lib/b.py", "app/lib/c.py", "tests/lib/t.py",
                 "demo.py", ".hidden.py", "venv/a.py", "README.md"):
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.touch()
    assert asyncio.run(inspect_repository(tmp_path, structure=True)) == (
        "app/\n  a.py\n  lib/\n    b.py\n    c.py\ndemo.py\ntests/\n  lib/\n    t.py"
    )


def test_mcp_round_trip(tmp_path: Path):
    root = tmp_path / "repo"
    (root / ".git").mkdir(parents=True)
    (root / "demo.py").write_text("x = 1", encoding="utf-8")
    assert "demo.py" in asyncio.run(inspect_repository(root))
    assert asyncio.run(inspect_repository(root, "demo.py")) == "x = 1"
    with pytest.raises(ValueError, match="supported file list"):
        asyncio.run(inspect_repository(root, "../outside.py"))
