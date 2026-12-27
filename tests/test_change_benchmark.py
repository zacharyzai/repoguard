"""Check the change benchmark with inert text and no live model calls."""

import hashlib
import json
from collections import Counter
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from evaluations import benchmark_changes as bench


def test_pairs_and_hand_labels():
    cases = bench.changes()
    assert len(cases) == len({r[0] for r in cases}) == 32
    assert Counter(t[0] for *_, t in cases if t) == dict.fromkeys(bench.KINDS, 2)
    assert bench.changes() == cases
    for case in json.loads(bench.DATA.read_text()):
        assert case["reason"].strip()
        assert case["bug"] != case["safe"]
        for variant in ("bug", "safe"):
            assert case["before"].splitlines()[case["line"] - 1] != case[variant]
    for _, before, after, target in cases:
        assert before != after
        if target:
            assert 1 <= target[1] <= len(after.splitlines())


@pytest.mark.parametrize(
    "bad",
    [
        "UNKNOWN",
        "null",
        "[]",
        '{"kind":"safe","line":false}',
        '{"kind":"unknown","line":1}',
        '{"kind":"safe","line":0,"extra":true}',
        '{"kind":"safe","kind":"safe","line":0}',
        '{"kind":"boundary","line":3}',
        '{"kind":"boundary","line":0}',
        '{"kind":"bogus","line":1}',
    ],
)
def test_strict_output_contract(bad):
    assert bench.parse_prediction(bad, 2) == {"state": "invalid", "alerts": []}


def test_score_requires_location_and_category_and_counts_safe_files_once():
    quiet = {"state": "quiet", "alerts": [], "seconds": 0.1}
    right = {"state": "alert", "alerts": [["boundary", 3]], "seconds": 0.5}
    wrong = right | {"alerts": [["boundary", 2], ["guard", 3]]}
    target = ("boundary", 3)
    results = [
        (target, right),
        (target, wrong),
        (target, quiet | {"state": "unknown"}),
        (None, wrong),
        (None, quiet | {"state": "invalid"}),
        (None, quiet | {"state": "error"}),
    ]
    summary = bench.summarize(results)
    assert (summary["caught"], summary["bugs"]) == (1, 3)
    assert (summary["false_alarms"], summary["safe"]) == (1, 3)
    assert summary["inconclusive"] == summary["invalid"] == summary["errors"] == 1
    assert summary["total"] == 6
    assert summary["median_seconds"] == 0.3
    assert summary["mean_seconds"] == 0.3


def test_combination_preserves_a_tool_hit_and_does_not_double_count():
    hit = {"state": "alert", "alerts": [["undefined-name", 2]], "seconds": 0.125}
    safe = {"state": "safe", "alerts": [], "seconds": 2}
    both = bench.combined(hit, safe)
    assert both["state"] == "alert" and both["seconds"] == 2.125
    twin = bench.combined(hit, hit)
    assert bench.summarize([(("undefined-name", 2), twin), (None, twin)])["caught"] == 1
    quiet = dict(state="quiet", alerts=[], seconds=0.02)
    for state in ("unknown", "error", "invalid", "safe"):
        assert bench.combined(quiet, safe | {"state": state})["state"] == state
    assert bench.combined(quiet | {"state": "error"}, safe)["state"] == "error"


def test_adapter_receives_only_anonymous_patch():
    reviewer = bench.ChangeReviewer()
    reviewer.client = Mock()
    reviewer.client.chat.return_value = SimpleNamespace(
        message=SimpleNamespace(content='{"kind":"zero-divisor","line":2}'),
        done_reason="stop",
    )
    result = bench.review_model(
        reviewer, "def f(x):\n    return x / 2\n", "def f(x):\n    return x / 0\n"
    )
    assert result["alerts"] == [["zero-divisor", 2]]
    request = reviewer.client.chat.call_args.kwargs
    prompt = request["messages"][1]["content"]
    assert "subject.py" in prompt and "+    return x / 0" in prompt
    assert "-    return x / 2" in prompt
    for secret in ("divisor-bug", "divisor-safe", "F821", "B006", "ruff"):
        assert secret not in prompt
    assert request["options"]["seed"] == bench.SEED
    assert request["format"] == bench.SCHEMA


def test_ruff_offline_run_never_starts_ollama(monkeypatch, capsys):
    model = Mock(side_effect=AssertionError)
    monkeypatch.setattr(bench, "ChangeReviewer", model)
    bench.run()
    model.assert_not_called()
    rows = [json.loads(row) for row in capsys.readouterr().out.splitlines()]
    assert rows[-1]["mode"] == "ruff" and rows[-1]["summary"]["total"] == 32
    assert rows[-1]["summary"]["errors"] == 0
    assert all("model" not in row for row in rows)
    assert all("before" not in row and "after" not in row for row in rows)


def test_service_errors_are_not_safe():
    client = Mock()
    client.classify.side_effect = RuntimeError("unavailable")
    result = bench.review_model(client, "old", "new")
    assert result["state"] == "error"
    assert result["alerts"] == []


def test_saved_run_rescores_without_inference():
    """Fail on incomplete records, changed labels or inconsistent summaries."""
    data = bench.DATA.with_name("change_run.jsonl")
    metadata, *records = [json.loads(line) for line in data.read_text().splitlines()]
    assert (
        metadata["corpus_sha256"] == hashlib.sha256(bench.DATA.read_bytes()).hexdigest()
    )
    cases = bench.changes()
    items = records[: len(cases)]
    assert [r["case"] for r in items] == [name for name, *_ in cases]
    for row in items:
        assert row["combined"] == bench.combined(row["ruff"], row["model"])
    summaries = records[len(cases) :]
    for label, row in zip(("ruff", "model", "combined"), summaries, strict=True):
        scores = [
            (case[3], item[label]) for case, item in zip(cases, items, strict=True)
        ]
        assert row == {"mode": label, "summary": bench.summarize(scores)}
