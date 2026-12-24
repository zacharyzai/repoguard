from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.llm.ollama_client import OllamaClient


def make_client() -> OllamaClient:
    client = OllamaClient.__new__(OllamaClient)
    client.model = "test-model"
    client.client = Mock()
    return client


def test_analyze_code_sends_untrusted_source_and_returns_content():
    client = make_client()
    client.client.chat.return_value = SimpleNamespace(
        message=SimpleNamespace(content="  Potential issue  ")
    )

    result = client.analyze_code("print('hello')", source_name="hello.py")

    assert result == "Potential issue"
    request = client.client.chat.call_args.kwargs
    assert request["model"] == "test-model"
    assert "hello.py" in request["messages"][1]["content"]
    assert "untrusted data" in request["messages"][1]["content"]


def test_analyze_code_rejects_empty_source_without_calling_model():
    client = make_client()

    with pytest.raises(ValueError, match="empty"):
        client.analyze_code("  \n")

    client.client.chat.assert_not_called()


def test_diff_prompt_targets_introduced_bugs():
    client = make_client()
    client.client.chat.return_value = SimpleNamespace(
        message=SimpleNamespace(content="  Suspected regression  ")
    )
    diff = "@@ -1 +1 @@\n-return x / 2\n+return x / 0\n"
    assert client.analyze_diff(diff, "demo.py") == "Suspected regression"
    system, user = client.client.chat.call_args.kwargs["messages"]
    assert "introduced by additions or removals" in system["content"]
    assert "untrusted data" in user["content"]
    assert "demo.py" in user["content"] and diff in user["content"]


def test_analyze_code_rejects_empty_model_response():
    client = make_client()
    client.client.chat.return_value = SimpleNamespace(
        message=SimpleNamespace(content="  ")
    )

    with pytest.raises(RuntimeError, match="empty response"):
        client.analyze_code("x = 1")
