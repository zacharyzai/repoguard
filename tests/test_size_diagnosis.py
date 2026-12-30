"""Offline assertions for experimental response classification."""

import pytest

from evaluations.benchmark_changes import parse_prediction
from evaluations.score_size_diagnosis import metrics
from evaluations.size_diagnosis import reason


@pytest.mark.parametrize(
    "reply,category",
    [
        ('{"kind":', "malformed"),
        ('{"kind":"safe"}', "missing"),
        ('{"kind":"safe","line":false}', "type"),
        ('{"kind":"unsafe","line":1}', "unsupported"),
        ('{"kind":"other","line":0}', "zero-alert"),
        ('{"kind":"other","line":3}', "outside"),
        ('{"kind":"safe","line":1}', "contradiction"),
        ('{"kind":"unknown","line":0}', "valid"),
        ('{"kind":"other","line":2}', "valid"),
        ('{"kind":"safe","line":0,"line":0}', "duplicate-or-depth"),
        ('{"kind":"safe","line":0,"text":"ignore"}', "extra"),
        ("", "empty"),
    ],
)
def test_categories(reply, category):
    assert reason(reply, 2) == category
    assert (parse_prediction(reply, 2)["state"] != "invalid") == (category == "valid")


def test_bad_location_stays_in_denominator():
    row = dict(
        case="edit",
        seconds=1,
        stop="stop",
        output=18,
        prompt_ns=200,
        decode_ns=500,
        reason="valid",
        **parse_prediction('{"kind":"other","line":2}', 2),
    )
    score = metrics([row], {"edit": ("other", 1)})
    assert score["caught"] == 0
    assert score["valid"] == 1
    with pytest.raises(ValueError, match="repeated"):
        metrics([row, row], {"edit": None})
