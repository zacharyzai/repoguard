import sys
from unittest.mock import patch

import pytest

from app.llm.ollama_client import OllamaClient
from app.main import main


@pytest.mark.parametrize("denied", [False, True])
def test_diff_stops_before_model(monkeypatch, tmp_path, capsys, denied):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".git").mkdir()
    (tmp_path / "demo.py").write_text("x = 1")
    monkeypatch.setattr(sys, "argv", ["main.py", "--diff", "demo.py"])
    with (
        patch("app.main.inspect_repository", return_value="") as inspect,
        patch("app.main.OllamaClient") as model,
        patch("app.main.read_python_file") as direct,
    ):
        if denied:
            inspect.side_effect = ValueError("Access denied")
            with pytest.raises(SystemExit, match="1"):
                main()
            assert "Access denied" in capsys.readouterr().out
        else:
            main()
            assert "No changes since HEAD" in capsys.readouterr().out
        inspect.assert_awaited_once_with(
            tmp_path.resolve(), "demo.py", diff=True, checks=True
        )
        model.assert_not_called()
        direct.assert_not_called()


def test_diff_requires_repository(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "demo.py").write_text("pass")
    monkeypatch.setattr(sys, "argv", ["main.py", "--diff", "demo.py"])
    with patch("app.main.OllamaClient") as model, pytest.raises(SystemExit, match="1"):
        main()
    model.assert_not_called()


def test_repository_review(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".git").mkdir()
    source = "def divide(x):\n    return x / 0\n"
    (tmp_path / "demo.py").write_text(source)
    monkeypatch.setattr(sys, "argv", ["main.py", "demo.py"])
    with (
        patch("app.main.read_python_file") as direct,
        patch.object(OllamaClient, "analyze_code", return_value="bug") as ai,
    ):
        main()
        direct.assert_not_called()
        ai.assert_called_once_with(source, source_name="demo.py")
    assert "UNVERIFIED" in capsys.readouterr().out


def test_denied_review_stops_before_ollama(monkeypatch, tmp_path, capsys):
    root = tmp_path / "repo"
    (root / ".git").mkdir(parents=True)
    monkeypatch.chdir(root)
    outside = tmp_path / "private.py"
    outside.write_text("private")
    (root / "link.py").symlink_to(outside)
    with (
        patch("app.main.OllamaClient") as model,
        patch("app.main.read_python_file") as read,
    ):
        for path in ("link.py", "../private.py", str(outside)):
            monkeypatch.setattr(sys, "argv", ["main.py", path])
            with pytest.raises(SystemExit, match="1"):
                main()
            assert "Error:" in capsys.readouterr().out
        model.assert_not_called()
        read.assert_not_called()


def test_main_valid_file(monkeypatch, tmp_path):
    """
    Test that the main function processes a valid file correctly.
    """
    # Create a temporary Python file
    test_file = tmp_path / "test_file.py"
    monkeypatch.chdir(tmp_path)
    test_file.write_text("def test_function(): pass")

    # Mock sys.argv to simulate command-line arguments
    monkeypatch.setattr(sys, "argv", ["main.py", str(test_file)])

    # Mock the OllamaClient to return a fake response
    with patch.object(OllamaClient, "analyze_code", return_value="Mocked AI findings"):
        with patch("builtins.print") as mock_print:
            main()
            # Verify that the findings were printed
            mock_print.assert_any_call("AI Code Review Findings:")
            mock_print.assert_any_call("Mocked AI findings")


def test_main_invalid_file(monkeypatch):
    """
    Test that the main function raises an error for an invalid file path.
    """
    # Mock sys.argv to simulate an invalid file path
    monkeypatch.setattr(sys, "argv", ["main.py", "non_existent_file.py"])

    # Mock print to capture output
    with patch("builtins.print") as mock_print:
        with pytest.raises(SystemExit) as excinfo:
            main()
        # Verify the error message
        mock_print.assert_any_call("Error: File not found: non_existent_file.py")
        assert excinfo.value.code == 1


def test_main_ollama_error(monkeypatch, tmp_path):
    """
    Test that the main function handles errors from the OllamaClient.
    """
    # Create a temporary Python file
    test_file = tmp_path / "test_file.py"
    monkeypatch.chdir(tmp_path)
    test_file.write_text("def test_function(): pass")

    # Mock sys.argv to simulate command-line arguments
    monkeypatch.setattr(sys, "argv", ["main.py", str(test_file)])

    # Mock the OllamaClient to raise a RuntimeError
    with patch.object(
        OllamaClient, "analyze_code", side_effect=RuntimeError("Mocked error")
    ):
        with patch("builtins.print") as mock_print:
            with pytest.raises(SystemExit) as excinfo:
                main()
            # Verify the error message
            mock_print.assert_any_call("Error: Mocked error")
            assert excinfo.value.code == 1
