import sys
from unittest.mock import patch

import pytest

from app.llm.ollama_client import OllamaClient
from app.main import main


def test_main_valid_file(monkeypatch, tmp_path):
    """
    Test that the main function processes a valid file correctly.
    """
    # Create a temporary Python file
    test_file = tmp_path / "test_file.py"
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
