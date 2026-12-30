"""Recount saved structured-output diagnostics without a model."""

import json
from collections import Counter
from statistics import median

from app.validation import unique_fields
from evaluations.benchmark_changes import changes, parse_prediction, summarize
from evaluations.cross_review import LABELS
from evaluations.format_probe import BASE, fresh


def historical():
    def read(name):
        return [json.loads(line) for line in (BASE / name).read_text().splitlines()]

    print(
        "original",
        Counter(
            (r["model"]["state"], r["model"].get("stop"))
            for r in read("change_run.jsonl")
            if "case" in r
        ),
    )
    cases = json.loads(LABELS.read_text())
    cross = read("cross_results.jsonl")
    print("transfer", Counter((r["state"], cases[r["index"]]["kind"]) for r in cross))
    for row in cross:
        if row["state"] == "invalid":
            value = json.loads(row["reply"], object_pairs_hook=unique_fields)
            count = len(cases[row["index"]]["after"].splitlines())
            citation = value.pop("citation")
            if (
                not isinstance(citation, str)
                or not (value["line"] == 0 or value["line"] > count)
                or parse_prediction(json.dumps(value | {"line": 1}), count)["state"]
                != "alert"
            ):
                raise ValueError("Unexpected historical failure class")
    print(
        "transfer invalid line values",
        Counter(
            json.loads(r["reply"])["line"] for r in cross if r["state"] == "invalid"
        ),
    )
    print(
        "split invalid",
        [
            (r["arm"], r["calls"][-1]["stop"], r["calls"][-1]["output"])
            for r in read("split_run.jsonl")
            if r["state"] == "invalid"
        ],
    )


def report(rows, examples):
    targets = {case: target for case, _, _, target in examples}
    if Counter(r["case"] for r in rows) != Counter(targets.keys()):
        raise ValueError("Incomplete or repeated case")
    for row in rows:
        if (row["reason"] == "valid") != (row["state"] in ("safe", "unknown", "alert")):
            raise ValueError("Diagnostic disagrees with original parser")
    stats = summarize([(targets[r["case"]], r) for r in rows])
    errors = Counter()
    for row in rows:
        target = targets[row["case"]]
        if row["state"] == "invalid":
            errors[row["reason"]] += 1
        elif row["state"] == "alert" and target:
            kind, line = row["alerts"][0]
            errors[
                "exact"
                if [kind, line] == list(target)
                else "wrong-line"
                if kind == target[0]
                else "wrong-kind"
                if line == target[1]
                else "both-wrong"
            ] += 1
    print(
        stats,
        errors,
        "safe correct",
        sum(r["state"] == "safe" and not targets[r["case"]] for r in rows),
    )
    print("stops", Counter(r.get("stop") for r in rows))
    for field in ("input", "output"):
        values = [r.get(field) for r in rows]
        if None not in values:
            print(field, sum(values), median(values), max(values))


def compare():
    """Check one-to-one coverage before pairing trials."""

    rows = [
        json.loads(line)
        for line in (BASE / "format_run.jsonl").read_text().splitlines()
    ][1:]
    rows.extend(
        json.loads(line)
        for line in (BASE / "format_location.jsonl").read_text().splitlines()
    )
    for group, examples in (("frozen", changes()), ("fresh", fresh())):
        for arm in ("original", "simple", "long", "coupled"):
            if group == "fresh" and arm == "long":
                continue
            sample = [r for r in rows if r["group"] == group and r["arm"] == arm]
            yield group, arm, sample, examples[:4] if arm == "long" else examples


if __name__ == "__main__":
    historical()
    for group, arm, sample, examples in compare():
        print(group, arm)
        report(sample, examples)
