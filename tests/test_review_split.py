from types import SimpleNamespace

import pytest

from evaluations.review_split import JUDGE, PROMPT, review, score
from evaluations.score_split import summarize


@pytest.mark.parametrize(
    "bad",
    [
        "{}",
        '{"kind":"safe","kind":"safe","line":0,"citation":"x","evidence":"ok"}',
        '{"kind":"safe","line":true,"citation":"x","evidence":"ok"}',
    ],
)
def test_invalid_stage_two(bad):
    assert score(bad, 2, "B")["state"] == "invalid"


def test_shared_inputs():
    requests = []

    def chat(**request):
        requests.append(request)
        return SimpleNamespace(
            message=SimpleNamespace(content='{"kind":"safe","line":0}'),
            prompt_eval_count=None,
            eval_count=None,
            done_reason="stop",
        )

    context = '{"source":"rules:1","text":"Preserve the sum"}'
    for arm in "AB":
        review(SimpleNamespace(chat=chat), "patch", context, 2, arm)
    baseline, analysis, judge = requests
    assert baseline["messages"][0]["content"].startswith(PROMPT)
    assert judge["messages"][0]["content"].startswith(JUDGE)
    assert context not in analysis["messages"][1]["content"]
    assert "Analysis JSON string" in judge["messages"][1]["content"]
    for request in (baseline, judge):
        assert context in request["messages"][1]["content"]
        for key in ("temperature", "num_ctx", "seed"):
            assert request["options"][key] == analysis["options"][key]


def test_incomplete_run():
    with pytest.raises(ValueError, match="Incomplete"):
        summarize([], [["rule", "old", "new", "safe", 0]])
