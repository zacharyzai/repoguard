"""Check the evaluation independently of model behavior."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from app import review_loop
from app.llm.ollama_client import OllamaClient
from evaluations.helper_score import metrics
from evaluations.helper_selection import CASES, trial


def test_pair_keeps_approvals_and_removes_hint(tmp_path, monkeypatch):
    transport = Mock()
    transport.show.return_value = SimpleNamespace(capabilities=["tools"])
    transport.chat.return_value = SimpleNamespace(
        message=SimpleNamespace(content="Unknown", tool_calls=[])
    )
    client = OllamaClient(host="http://127.0.0.1:11434")
    monkeypatch.setattr(client, "client", transport)
    rules = review_loop.RULES
    for arm in ("neutral", "guided"):
        result = trial(client, tmp_path, "choice", arm)
        assert result["turns"] == ["prose"]
        assert result["reads"] == []
        request = transport.chat.call_args.kwargs
        assert ("call the read_file tool now" in request["messages"][0]["content"]) == (
            arm == "guided"
        )
        assert (
            request["tools"][0]["function"]["parameters"]["properties"]["path"]["enum"]
            == CASES["choice"][1]
        )
        assert review_loop.RULES == rules


@pytest.mark.parametrize("native", [True, False])
def test_trial_tracks_protocol_before_rebuilding_call(tmp_path, monkeypatch, native):
    transport = Mock()
    transport.show.return_value = SimpleNamespace(capabilities=["tools"])
    client = OllamaClient(host="http://127.0.0.1:11434")
    monkeypatch.setattr(client, "client", transport)
    monkeypatch.setattr(
        review_loop, "read_helper", AsyncMock(return_value="pass")
    )
    request = SimpleNamespace(
        content='{"name":"read_file","arguments":{"path":"scale.py"}}', tool_calls=[]
    )
    if native:
        request.tool_calls = [
            SimpleNamespace(
                function=SimpleNamespace(
                    name="read_file", arguments={"path": "scale.py"}
                )
            )
        ]
    transport.chat.side_effect = [
        SimpleNamespace(message=request),
        SimpleNamespace(message=SimpleNamespace(content="Review", tool_calls=[])),
    ]
    result = trial(client, tmp_path, "choice", "neutral")
    assert result["turns"] == ["native" if native else "json", "prose"]
    assert metrics([result])["exact"] == 1
    assert metrics([result])["successful"] == 1
