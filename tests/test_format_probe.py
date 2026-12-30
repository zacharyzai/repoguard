import json

import pytest

from evaluations.benchmark_changes import parse_prediction
from evaluations.format_probe import coupled, diagnose, fresh
from evaluations.score_format import report


@pytest.mark.parametrize(
    "raw,reason",
    [
        ('{"kind":', "malformed"),
        ('{"kind":"safe"}', "missing"),
        ('{"kind":"safe","line":0,"line":0}', "duplicate-or-depth"),
        ('{"kind":"safe","line":false}', "schema"),
        ('{"kind":"wrong-result","line":0}', "zero-alert"),
        ('{"kind":"guard","line":3}', "outside"),
        ('{"kind":"unknown","line":1}', "nonzero-unknown"),
        ('{"kind":"unknown","line":0}', "valid"),
        ('{"kind":"guard","line":1}', "valid"),
        ("", "empty"),
    ],
)
def test_diagnostics_follow_frozen_parser(raw, reason):
    assert diagnose(raw, 2) == reason
    assert (parse_prediction(raw, 2)["state"] != "invalid") == (reason == "valid")


def test_coupled_locations_preserve_all_allowed_decisions():
    for branch in coupled(3)["oneOf"]:
        fields = branch["properties"]
        for kind in fields["kind"]["enum"]:
            for line in range(5):
                raw = json.dumps(dict(kind=kind, line=line))
                assert (line in fields["line"]["enum"]) == (
                    parse_prediction(raw, 3)["state"] != "invalid"
                )


def test_missing_holdout_trials_are_detected():
    assert len(fresh()) == 8
    with pytest.raises(ValueError, match="Incomplete"):
        report([], fresh())
