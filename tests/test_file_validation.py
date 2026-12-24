from pathlib import Path

import pytest

from app.main import read_python_file


def test_read_python_file_accepts_utf8_python(tmp_path: Path):
    source = tmp_path / "example.py"
    source.write_text("name = 'λ'\n", encoding="utf-8")

    assert read_python_file(source) == "name = 'λ'\n"


def test_read_python_file_rejects_non_python_file(tmp_path: Path):
    source = tmp_path / "example.txt"
    source.write_text("x = 1", encoding="utf-8")

    with pytest.raises(ValueError, match=r"Python \(.py\)"):
        read_python_file(source)


def test_read_python_file_rejects_oversized_file(tmp_path: Path, monkeypatch):
    source = tmp_path / "large.py"
    source.write_text("x" * 11, encoding="utf-8")
    monkeypatch.setattr("app.main.MAX_FILE_SIZE", 10)

    with pytest.raises(ValueError, match="too large"):
        read_python_file(source)
