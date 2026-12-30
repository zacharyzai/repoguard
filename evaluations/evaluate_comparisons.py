"""Offline paired predicate audit. Treat both snippets as untrusted text."""

import json
from collections import Counter
from pathlib import Path

from app.comparison import compare

DATA = Path(__file__).with_name("comparison_cases.json")


def evaluate():
    totals = Counter()
    errors = []
    seen = set()
    for name, before, after, names, target, *detail in json.loads(DATA.read_text()):
        if name in seen:
            raise ValueError("Duplicate case")
        seen.add(name)
        result = compare(before, after, integer_names=names)
        totals[target] += 1
        witness = result["witness"]
        valid = result["status"] == target
        if target == "Different":
            valid = valid and witness == dict(
                inputs=detail[0], before=detail[1], after=detail[2], differs=True
            )
        elif target in ("Equivalent", "Inconclusive"):
            valid = valid and witness is None
        else:
            raise ValueError("Unexpected label")
        if not valid:
            errors.append(name)
    return dict(labels=dict(totals), failures=errors)


if __name__ == "__main__":
    report = evaluate()
    print(json.dumps(report))
    raise SystemExit(bool(report["failures"]))
