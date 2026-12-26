import json
from unittest.mock import Mock

import pytest

from evaluations.reliability import Experiment, blank_rule, score, summarize

REFS = ["rules.md:3"]


def answer(after="CHAT", **changes):
    fields = dict(
        requirement="STOP",
        before="STOP",
        after=after,
        citation=REFS[0],
        evidence="return model.chat(code)",
    )
    return json.dumps(fields | changes)


def test_wrong_behavior_with_real_citation():
    result = score("E", "versions", answer("STOP"), REFS)
    assert result["citation"] and result["quoted"] and result["complete"]
    assert result["prediction"] == "SAFE" and not result["pair"]
    wrong_rule = score("E", "diff", answer(requirement="CHAT", citation="other"), REFS)
    assert wrong_rule["pair"] and not wrong_rule["requirement"]
    assert not wrong_rule["citation"]


@pytest.mark.parametrize(
    "reply",
    [
        "UNKNOWN",
        "[]",
        answer("YES"),
        answer(before=1),
        answer(requirement="UNKNOWN"),
        answer(evidence=" "),
        answer(extra="yes"),
        answer()[:-1] + ', "after":"STOP"}',
    ],
)
def test_invalid_is_never_a_valid_abstention(reply):
    result = score("D", "diff", reply, REFS)
    assert result["prediction"] == "INVALID" and not result["complete"]


def test_denominators_and_latency():
    rows = []
    for case, reply in zip(
        "ABCDEF",
        [
            answer(),
            answer(),
            answer("STOP"),
            answer("UNKNOWN"),
            answer("UNKNOWN"),
            "{}",
        ],
        strict=True,
    ):
        rows.append(
            dict(
                case=case,
                mode="versions",
                seconds=len(rows) + 1,
                **score(case, "versions", reply, REFS),
            )
        )
    result = summarize(rows)
    assert result == dict(
        detection="1/2",
        false_positive="1/3",
        correct_abstention="1/1",
        inconclusive="2/6",
        invalid="1/6",
        citation="5/6",
        complete="5/6",
        median_seconds=3.5,
        mean_seconds=3.5,
        pair="3/6",
        requirement="5/6",
        quoted="4/6",
    )


def test_baseline_and_separated_inputs():
    client = Experiment()
    client.client = Mock()
    client.client.chat.return_value.message.content = "UNKNOWN"
    context, refs = blank_rule()
    for mode in ("verdict", "diff", "versions"):
        client.sample(mode, "old\n", "new\n", context, 42)
        request = client.client.chat.call_args.kwargs
        system, user = request["messages"]
        assert request["options"]["seed"] == 42
        assert refs[0] in user["content"] and refs[0] not in system["content"]
        assert ("verdict:" in system["content"]) == (mode == "verdict")
        assert ("-old\n+new" in user["content"]) == (mode != "versions")
        assert "REGRESSION" not in user["content"]
