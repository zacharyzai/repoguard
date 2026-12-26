import json

import pytest

from app.rag.context_builder import build_context
from app.rag.document_loader import Passage, passages
from app.rag.retriever import retrieve, review_query
from evaluations.evaluate_retrieval import exact, resolve_labels, scores


def test_evidence_moves_with_wrapped_rule():
    path = "docs/requirements.md"
    rule = ["- Block release when the archive", "  lacks a signed manifest."]
    labels = [{"path": path, "text": "lacks a signed manifest."}]
    for prefix in ([], ["# Shipping", "", "Introduction", ""]):
        lines = prefix + rule
        sources = {path: lines, "README.md": rule}
        expected = resolve_labels(labels, sources)
        assert expected == {f"{path}:{len(prefix) + 2}"}
        hits = retrieve("signed archive manifest", passages(path, "\n".join(lines)))
        assert scores(hits, expected) == (1, 1 / 3, 1, 1)
        assert exact(hits[0], sources)


@pytest.mark.parametrize(
    "lines",
    [
        ["pytest -q"],
        ["unrelated text"],
        ["pytest", "  pytest  "],
        [],
    ],
)
def test_label_requires_one_exact_match_in_its_file(lines):
    label = {"path": "README.md", "text": "pytest"}
    with pytest.raises(ValueError, match="README.md"):
        resolve_labels([label], {"README.md": lines, "docs/testing.md": ["pytest"]})


def test_missing_path_and_blank_label():
    sources = {"README.md": ["", "pytest"]}
    for path, text in [("missing.md", "pytest"), ("README.md", " ")]:
        with pytest.raises(ValueError, match="Invalid"):
            resolve_labels([{"path": path, "text": text}], sources)
    assert resolve_labels([], sources) == set()


def test_fixed_slots_and_reciprocal_rank():
    wrong = Passage("a", 1, "other")
    right = Passage("b", 2, "first\nsecond", 3)
    labels = {"b:2", "b:3", "c:1"}
    assert scores([wrong, right, right], labels) == pytest.approx(
        (0, 1 / 3, 2 / 3, 1 / 2)
    )
    assert scores([right], labels) == pytest.approx((1, 1 / 3, 2 / 3, 1))
    assert scores([wrong] * 3 + [right], labels) == (0, 0, 0, 0)


def test_physical_evidence():
    sources = {"a": ["# Heading", "  A", "B", "C"]}
    assert exact(Passage("a", 2, "A\nB", 3), sources)
    for hit in (
        Passage("a", 0, "A"),
        Passage("a", 2, "A\nB", 4),
        Passage("a", 2, "A\nC", 3),
        Passage("b", 2, "A"),
    ):
        assert not exact(hit, sources)


def test_wrapped_rule_and_boundaries():
    content = "# Rules\r\n- Block releases when\r\n  signatures fail.\r\n- Retry twice."
    docs = list(passages("README.md", content))
    assert [p.reference for p in docs] == ["README.md:2-3", "README.md:4"]
    hits = retrieve("signatures releases releases", docs)
    assert json.loads(build_context(hits)) == {
        "source": "README.md:2-3",
        "text": "- Block releases when\nsignatures fail.",
    }
    assert not retrieve("retry signatures", docs)
    assert not retrieve("return self.get_input(output)", docs)
    assert len(list(passages("a", "one\ntwo\nthree\nfour\nfive"))) == 2


def test_changed_lines_only():
    diff = (
        "diff --git a/pytest.py b/pytest.py\n--- a/pytest.py\n+++ b/pytest.py\n"
        "@@ -1 +1 @@\n-code.strip()\n+pass\n@@ -7 +7 @@\n+++counter\n"
        "diff --git a/b b/b\n--- a/b\n+++ b/b\n@@ -1 +1 @@\n+ok"
    )
    assert review_query(diff, diff=True) == "code.strip()\npass\n++counter\nok"


def test_short_and_alternative_terms():
    docs = list(passages("a", "Require UTF-8.\nReject empty input.\nSkip symlinks."))
    assert retrieve("UTF8", docs) == docs[:1]
    assert retrieve("blank input guard", docs) == docs[1:2]
    assert retrieve("symbolic links", docs) == docs[2:]
    assert not retrieve("empty empty empty", docs)
