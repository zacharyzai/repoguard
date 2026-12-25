import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.llm.ollama_client import OllamaClient
from evaluations.compare_reviews import compare, patch_for


def test_trace_pairs_hold_model_inputs_fixed(capsys):
    client = OllamaClient()
    client.client = Mock()
    client.client.chat.return_value = SimpleNamespace(
        message=SimpleNamespace(content="partial [docs/validation-rules.md:3]"),
        done_reason="length",
    )
    compare(client, trace_rounds=3)
    rows = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    calls = client.client.chat.call_args_list
    assert len(rows) == len(calls) == 18
    for i in range(0, 18, 2):
        pair = rows[i:i + 2]
        assert {r["mode"] for r in pair} == {"trace", "context"}
        assert all(r["stop"] == "length" for r in pair)
        assert all(r["cited"] == ["docs/validation-rules.md:3"] for r in pair)
        assert all(r["supplied"] == ["docs/validation-rules.md:3"] for r in pair)
        first, second = [c.kwargs for c in calls[i:i + 2]]
        assert first["messages"][1] == second["messages"][1]
        assert "docs/validation-rules.md:3" in first["messages"][1]["content"]
        assert first["options"] == second["options"]
        assert first["options"]["num_predict"] == 192
        assert first["options"]["seed"] == 42 + (i // 2) % 3
        for request, row in zip((first, second), pair, strict=True):
            prompt = request["messages"][0]["content"]
            assert ('"   "' in prompt) == (row["mode"] == "trace")


def test_pairs_use_same_diff_and_real_references(capsys):
    client = Mock(model="mock")
    client.analyze_diff.return_value = "Mock finding"
    compare(client)
    rows = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert len(rows) == client.analyze_diff.call_count == 6
    for index, case in enumerate("ABC"):
        pair = rows[index * 2:index * 2 + 2]
        assert {row["mode"] for row in pair} == {"plain", "context"}
        for offset, row in enumerate(pair):
            call = client.analyze_diff.call_args_list[index * 2 + offset]
            assert call.args == (patch_for(case), "demo.py")
            assert row["status"] == "UNVERIFIED" and row["seconds"] >= 0
            assert row["cited"] == []
            assert row["case"] == case
            if row["mode"] == "context":
                assert "docs/validation-rules.md:3" in row["supplied"]
                assert "code.strip" in call.kwargs["context"]
            else:
                assert row["supplied"] == [] and call.kwargs["context"] == ""


def test_missing_context_stops_comparison(monkeypatch):
    monkeypatch.setattr("evaluations.compare_reviews.load_documents", lambda root: [])
    client = Mock()
    with pytest.raises(ValueError, match="context"):
        compare(client)
    client.analyze_diff.assert_not_called()
