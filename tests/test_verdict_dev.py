import json

import pytest

from evaluations.score_verdict import assess
from evaluations.verdict_dev import cases


@pytest.mark.parametrize(
    "verdict,kind,line,usable",
    [
        ("SAFE", None, None, True),
        ("UNKNOWN", None, None, True),
        ("SAFE", "other", None, False),
        ("UNKNOWN", None, 0, False),
        ("REGRESSION", None, 2, False),
        ("REGRESSION", "other", True, False),
        ("REGRESSION", "other", 3, False),
        ("REGRESSION", "other", 1, False),
        ("REGRESSION", "other", 2, True),
        ("REGRESSION", "bad", 2, False),
    ],
)
def test_location_and_verdict_are_separate(verdict, kind, line, usable):
    raw = json.dumps(
        dict(verdict=verdict, category=kind, line=line, explanation="Example")
    )
    result = assess(raw, "explicit", "one\ntwo\n", {2}, ["SAFE", None, None])
    assert result["usable"] == usable
    assert result["exact"] == (usable and verdict == "SAFE")


def test_original_scoring_distinct_from_changed_rows():
    row = assess(
        '{"kind":"other","line":1}',
        "compact",
        "one\ntwo\n",
        {2},
        ["REGRESSION", "other", 2],
    )
    assert row["official"] and not row["usable"]
    assert row["explanation"] is None


def test_frozen_development_labels():
    rows = list(cases())
    assert len({row[0] for row in rows}) == 9
    for _, _, new, changed, (verdict, category, line) in rows:
        raw = json.dumps(
            dict(verdict=verdict, category=category, line=line, explanation="test")
        )
        assert assess(raw, "explicit", new, changed, [verdict, category, line])["exact"]
