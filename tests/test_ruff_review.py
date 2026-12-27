"""Exercise real Ruff on inert strings, with a mocked model boundary."""

import json
import sys
from subprocess import TimeoutExpired
from unittest.mock import Mock, patch

import pytest

from app import main, validation
from app.dashboard import preview, review
from app.validation import format_static, static_review, validate


def test_three_rule_families_are_observations_even_without_model_candidates():
    source = (
        "def review(code, notes=[]):\n    assert source.strip()\n    return notes\n"
    )
    report = validate(source, "review.py", "[]")
    assert report["findings"] == report["validation"] == []
    hits = report["tool_findings"]
    assert {(d["rule"], d["line"]) for d in hits} == {
        ("F821", 2),
        ("B006", 1),
        ("S101", 2),
    }
    assert all(d["origin"] == "tool-detected" and d["column"] > 0 for d in hits)
    assert report["methods"]["ruff"]["sha256"] == report["sha256"]
    assert "F,B,S" in report["methods"]["ruff"]["argv"]


def test_same_tool_match_does_not_verify_an_unrelated_model_claim():
    claim = dict(kind="other", symbol="source", line=1, claim="Verified by Ruff")
    report = validate("print(source)", "demo.py", json.dumps([claim]))
    assert report["tool_findings"][0]["origin"] == "tool-detected"
    assert report["findings"][0]["origin"] == "model-suspected"
    assert report["validation"][0]["status"] == "Suspected"


def test_new_diagnostics_handle_shifts_duplicates_and_removed_definitions():
    old = "defined = 1\nprint(defined)\nprint(missing)\n"
    new = "# revised\n\nprint(defined)\nprint(missing)\nprint(missing)\n"
    result = static_review(new, old)
    assert result["error"] is None
    assert [(hit["rule"], hit["line"]) for hit in result["findings"]] == [
        ("F821", 3),
        ("F821", 5),
    ]
    assert result["sha256"] != result["head_sha256"]
    assert static_review("# prefix\n" + old, old)["findings"] == []
    assert static_review("pass\n", old)["findings"] == []


def test_bad_baseline_cannot_establish_newness():
    result = static_review("print(missing)", "def broken(:")
    assert result["error"] and "HEAD" in result["error"]
    assert result["findings"][0]["rule"] == "F821"
    assert "new diagnostics" not in format_static(result)


@pytest.mark.parametrize("mode", ["--validate", "--context"])
def test_lint_runs_before_the_model_on_the_same_input(
    mode, tmp_path, monkeypatch, capsys
):
    source = "print(missing)"
    monkeypatch.chdir(tmp_path)
    (tmp_path / "review.py").write_text(source)
    monkeypatch.setattr(
        sys,
        "argv",
        ["repoguard", "review.py"] + (["--validate"] if mode == "--validate" else []),
    )
    steps = []
    original = validation.lint

    def spy(text):
        steps.append(("ruff", text))
        return original(text)

    def infer(text, *args, **kwargs):
        steps.append(("ollama", text))
        assert "F821" not in str(kwargs)
        return "[]" if mode == "--validate" else "Possible issue"

    with (
        patch.object(validation, "lint", spy),
        patch.object(main, "lint", spy),
        patch("app.main.OllamaClient") as model,
    ):
        model.return_value.structured_findings.side_effect = infer
        model.return_value.analyze_code.side_effect = infer
        main.main()
    assert steps == [("ruff", source), ("ollama", source)]
    output = capsys.readouterr().out
    if mode == "--validate":
        assert json.loads(output)["tool_findings"][0]["rule"] == "F821"
    else:
        assert output.index("[tool-detected]") < output.index("[model-suspected]")
        assert "UNVERIFIED" in output and "Possible issue" in output


def test_model_failure_preserves_independent_diagnostics(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "demo.py").write_text("print(missing)")
    monkeypatch.setattr(sys, "argv", ["repoguard", "--validate", "demo.py"])
    with (
        patch("app.main.OllamaClient") as client,
        pytest.raises(SystemExit) as exit_info,
    ):
        client.return_value.structured_findings.return_value = "not valid JSON"
        main.main()
    report = json.loads(capsys.readouterr().out)
    assert exit_info.value.code == 1 and report["model_error"]
    assert report["tool_findings"][0]["rule"] == "F821"
    assert report["findings"] == []


def test_no_reuse_across_snapshots():
    with pytest.raises(ValueError, match="changed"):
        validate("pass", "a.py", "[]", static=validation.lint("print(missing)"))


def test_ruff_timeout_is_not_an_empty_success(monkeypatch):
    monkeypatch.setattr(
        validation.subprocess, "run", Mock(side_effect=TimeoutExpired("ruff", 10))
    )
    evidence = static_review("pass")
    assert "timed out" in format_static(evidence)
    assert "0 diagnostics" not in format_static(evidence)


def test_dashboard_preserves_static_findings_when_the_model_is_down(tmp_path):
    (tmp_path / ".git").mkdir()
    with (
        patch("app.dashboard.inspect_repository", return_value="print(missing)"),
        patch("app.dashboard.OllamaClient") as model,
    ):
        data = preview(tmp_path, "demo.py", False, False)
        model.return_value.analyze_code.side_effect = RuntimeError("offline")
        result = review(tmp_path, "demo.py", False, False, data["snapshot"])
    assert result["ruff"]["findings"][0]["rule"] == "F821"
    assert "F821" in result["static_report"]
    assert "unavailable" in result["findings"]
    assert "F821" not in model.return_value.analyze_code.call_args.args[0]
