import json
from unittest.mock import Mock

import pytest

from evaluations.compare_reviews import compare, patch_for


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
