import json

import pytest

from evaluations.cross_review import BASE, LABELS, parse, patch
from evaluations.cross_score import summarize


def test_fixture_contracts():
    cases = json.loads(LABELS.read_text())
    for repo in ("api", "finance", "files"):
        root = BASE / "cross" / repo
        old = (root / "subject.py.txt").read_text()
        entries = [case for case in cases if case["repo"] == repo]
        assert len(entries) == 4
        assert (root / "contract.py").is_file()
        for entry in entries:
            assert "+++ b/subject.py" in patch(old, entry["after"])
            if entry["line"]:
                assert (
                    entry["after"]
                    .splitlines()[entry["line"] - 1]
                    .startswith("    return")
                )
            assert entry["rule"] == "docs/requirements.md:1"


def test_cross_protocol():
    assert parse('{"kind":"safe","line":0,"citation":""}', 2)["state"] == "safe"
    assert parse('{"kind":"safe","line":true,"citation":""}', 2)["state"] == "invalid"
    assert (
        parse('{"kind":"safe","line":0,"citation":"","citation":""}', 2)["state"]
        == "invalid"
    )
    with pytest.raises(ValueError, match="Incomplete"):
        summarize([], [{}])
