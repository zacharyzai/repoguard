import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.llm.ollama_client import OllamaClient
from evaluations.compare_reviews import (
    CASES,
    EXTRA,
    compare,
    outcomes,
    patch_for,
    score_outcomes,
    score_verdict,
    single_versions,
)


def test_single_versions_keep_answer_key_and_citation_local(capsys):
    client = OllamaClient()
    client.client = Mock()
    labels = ["STOP", "STOP", "CHAT", "STOP", "UNKNOWN", "CHAT", "STOP"]
    client.client.chat.side_effect = [
        SimpleNamespace(message=SimpleNamespace(content=label), done_reason="stop")
        for label in labels * 2
    ]
    for boundary in (False, True):
        single_versions(client, 1, boundary=boundary)
        output = capsys.readouterr()
        assert "7/7 correct" in output.err and "2/2 expected" in output.err
        rows = [json.loads(line) for line in output.out.splitlines()]
        versions = [CASES["B"][0], *(p[1] for p in (CASES | EXTRA).values())]
        for row, source, call in zip(
            rows, versions, client.client.chat.call_args_list, strict=True
        ):
            system, user = call.kwargs["messages"]
            assert "citation" not in system["content"].lower()
            assert "untrusted" in system["content"]
            assert ("model object exists" in system["content"]) == boundary
            assert source in user["content"] and "<before>" not in user["content"]
            assert row["supplied"] == ["docs/validation-rules.md:3"]
            assert row["supplied"][0] in user["content"]
            assert row["status"] == "UNVERIFIED" and row["match"]
            assert call.kwargs["options"]["seed"] == 42
        client.client.chat.reset_mock()


def test_invalid_single_reply_and_abstention(capsys):
    client = Mock(model="mock", stop_reason="stop")
    client.predict_single.side_effect = ["STOP or CHAT"] + ["UNKNOWN"] * 6
    single_versions(client, 1)
    output = capsys.readouterr()
    assert "6 unknown | 1 invalid" in output.err
    assert "1/7 correct" in output.err


@pytest.mark.parametrize(
    ("before", "after", "comparison"),
    [
        ("STOP", "CHAT", "SUSPECTED_REGRESSION"),
        ("STOP", "STOP", "UNCHANGED"),
        ("CHAT", "CHAT", "UNCHANGED"),
        ("CHAT", "STOP", "NEWLY_BLOCKED"),
        ("UNKNOWN", "CHAT", "INCONCLUSIVE"),
        ("STOP", "UNKNOWN", "INCONCLUSIVE"),
    ],
)
def test_compare_outcomes(before, after, comparison):
    reply = json.dumps({"before": before, "after": after, "citation": "wrong"})
    scores = score_outcomes("B", reply, ["README.md:1"])
    assert scores["complete"] and not scores["citation_match"]
    assert scores["comparison"] == comparison
    assert scores["pair_match"] == (comparison == "SUSPECTED_REGRESSION")


@pytest.mark.parametrize("reply", ["[]", "{", "{}", "null", '{"before":"STOP"}'])
def test_invalid_outcomes_never_report_a_bug(reply):
    assert score_outcomes("A", reply, [])["comparison"] == "INVALID"


def test_outcome_runner(capsys):
    client = OllamaClient()
    client.client = Mock()
    ref = "docs/validation-rules.md:3"
    content = json.dumps({"before": "STOP", "after": "UNKNOWN", "citation": ref})
    client.client.chat.return_value = SimpleNamespace(
        message=SimpleNamespace(content=f"```json\n{content}\n```"), done_reason="stop"
    )
    outcomes(client, 3)
    output = capsys.readouterr()
    assert "18 inconclusive" in output.err and "3 matching pairs" in output.err
    rows = [json.loads(line) for line in output.out.splitlines()]
    assert len(rows) == 18
    for row, call in zip(rows, client.client.chat.call_args_list, strict=True):
        before, after = (CASES | EXTRA)[row["case"]]
        system, user = call.kwargs["messages"]
        assert "three spaces" in system["content"] and "untrusted" in system["content"]
        assert "Summary" not in system["content"]
        assert before in user["content"] and after in user["content"]
        assert ref in user["content"] and row["citation_match"]
        assert row["status"] == "UNVERIFIED" and row["comparison"] == "INCONCLUSIVE"
        assert row["pair_match"] == (row["case"] == "D")
        assert call.kwargs["options"]["seed"] == row["seed"]


def test_outcomes_require_fixed_rule_before_first_call(monkeypatch):
    monkeypatch.setattr("evaluations.compare_reviews.load_documents", lambda root: [])
    client = Mock()
    with pytest.raises(ValueError, match="blank"):
        outcomes(client, 1)
    client.predict_outcomes.assert_not_called()


def test_compact_verdict_with_same_evidence(capsys):
    client = OllamaClient()
    client.client = Mock()
    ref = "docs/validation-rules.md:3"
    content = json.dumps({
        "verdict": "SAFE", "check": "analyze", "citation": ref,
        "evidence": "The backup stops it.",
    })
    client.client.chat.return_value = SimpleNamespace(
        message=SimpleNamespace(content=content), done_reason="length"
    )
    compare(client, verdict_rounds=3)
    rows = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert len(rows) == 9
    for row, call in zip(rows, client.client.chat.call_args_list, strict=True):
        system, user = call.kwargs["messages"]
        assert "JSON object" in system["content"]
        assert "Summary" not in system["content"]
        assert "untrusted" in system["content"]
        assert ref in user["content"] and patch_for(row["case"]) in user["content"]
        assert row["complete"] and row["stop"] == "length"
        assert row["label_match"] == (row["case"] != "B")
        assert row["citation_match"] and row["status"] == "UNVERIFIED"
        assert call.kwargs["options"]["num_predict"] == 192
        assert call.kwargs["options"]["seed"] == 41 + row["round"]


@pytest.mark.parametrize("reply", ["{", "[]", "null", '{"verdict":"SAFE"}'])
def test_incomplete_verdict(reply):
    assert not score_verdict("A", reply, [])["complete"]


def test_verdict_has_separate_citation_and_unknown():
    reply = json.dumps({
        "verdict": "UNKNOWN", "check": "UNKNOWN", "citation": "README.md:30",
        "evidence": "Cannot tell.",
    })
    scores = score_verdict("C", reply, ["README.md:3"])
    assert scores == {"complete": True, "label_match": False, "citation_match": False}


def test_verdict_requires_document():
    client = OllamaClient()
    client.client = Mock()
    with pytest.raises(ValueError, match="references"):
        client.analyze_diff(patch_for("A"), "demo.py", verdict=True)
    client.client.chat.assert_not_called()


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
