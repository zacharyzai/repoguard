"""Comparisons use inert Python text. The expected truth values are hand labeled."""

import pytest

from app.comparison import compare
from evaluations.evaluate_comparisons import evaluate


def test_inclusive_to_exclusive():
    report = compare("age >= 14", "age > 14", integer_names={"age"})
    assert report["origin"] == "integer-comparison"
    assert report["status"] == "Different"
    assert report["before"]["operator"] == ">="
    assert report["after"]["operator"] == ">"
    assert report["after"]["literals"] == [14]
    assert (
        report["boundary"]
        == report["witness"]
        == {"inputs": {"age": 14}, "before": True, "after": False, "differs": True}
    )


@pytest.mark.parametrize(
    "op,reverse",
    [("<", ">"), ("<=", ">="), (">", "<"), (">=", "<="), ("==", "=="), ("!=", "!=")],
)
def test_equivalent_swap(op, reverse):
    report = compare(
        f"points {op} 75", f"75 {reverse} points", integer_names={"points"}
    )
    assert report["status"] == "Equivalent"
    assert report["boundary"]["differs"] is False
    assert report["witness"] is None


def test_endpoint_agreement_alone_is_insufficient():
    row = compare("k < 12", "k > 12", integer_names={"k"})
    assert row["boundary"]["differs"] is False
    assert row["status"] == "Different"
    assert row["witness"]["inputs"] == {"k": 11}


def test_annotation_and_relocated_return():
    evidence = compare(
        "def fits(n: int):\n    return n <= -9",
        "def fits(n: int):\n\n    return -9 > n",
    )
    assert evidence["before"]["line"] == 2
    assert evidence["after"]["line"] == 3
    assert evidence["witness"]["inputs"] == {"n": -9}


@pytest.mark.parametrize(
    "text",
    [
        "a < b < 6",
        "a is b",
        "a in b",
        "a <= 1.0",
        "a == True",
        "a < 2j",
        "a < b()",
        "a < b.value",
        "a < b[0]",
        "a < '2'",
        "a + 1 < b",
        "(a := b) > 4",
        "a > 1 and b > 2",
        "a > 1; b > 2",
        "a <",
        "",
        "def g(a: int) -> side(): return a > 4",
        "def f(a: bool): return a == 1",
        "def f(a: str): return a == 2",
        "def f(a): return a > 8",
        "def f(a: int):\n    a = side()\n    return a < 8",
        "@side()\ndef f(a: int): return a < 8",
    ],
)
def test_unsupported_is_inconclusive(text):
    for pair in [(text, "a < 8"), ("a < 8", text)]:
        result = compare(*pair, integer_names={"a", "b"})
        assert result["status"] == "Inconclusive"
        assert result["reason"]
        assert result["witness"] is None


def test_no_calls_even_when_literal_only(tmp_path):
    marker = tmp_path / "signal"
    snippet = f"open({str(marker)!r}, 'w') == 1"
    assert compare(snippet, "3 == 1")["status"] == "Inconclusive"
    assert not marker.exists()


def test_require_same_typed_names():
    assert compare("x >= 3", "3 <= x")["status"] == "Inconclusive"
    assert (
        compare("x == 5", "y == 5", integer_names={"x", "y"})["status"]
        == "Inconclusive"
    )
    assert (
        compare("x <= y", "y >= x", integer_names={"x", "y"})["status"] == "Equivalent"
    )
    assert (
        compare("x == y", "y != x", integer_names={"x", "y"})["status"] == "Different"
    )


def test_labeled_cases():
    assert evaluate() == {
        "labels": {"Different": 7, "Equivalent": 8, "Inconclusive": 9},
        "failures": [],
    }
