"""Offline strict validation and paired metrics. No inference."""

import json
from collections import Counter
from statistics import median

from app.validation import unique_fields
from evaluations.benchmark_changes import SCHEMA, parse_prediction
from evaluations.verdict_dev import BASE, FORMAT, LOG, cases


def assess(raw, arm, new, changed, label):
    if arm not in ("compact", "explicit"):
        raise ValueError("Unexpected format")
    try:
        obj = json.loads(raw, object_pairs_hook=unique_fields)
        decoded = True
    except (ValueError, RecursionError):
        decoded = False
        obj = None
    data = obj if isinstance(obj, dict) else {}
    explicit = arm == "explicit"
    category = data.get("category" if explicit else "kind")
    line = data.get("line")
    explanation = data.get("explanation") if explicit else None
    if explicit:
        verdict = data.get("verdict")
        recognized = verdict in ("SAFE", "UNKNOWN", "REGRESSION")
        schema = FORMAT["oneOf"][int(verdict == "REGRESSION")]
        nonalert = verdict in ("SAFE", "UNKNOWN")
    else:
        recognized = category in SCHEMA["properties"]["kind"]["enum"]
        nonalert = category in ("safe", "unknown")
        verdict = category.upper() if nonalert else "REGRESSION" if recognized else None
        schema = SCHEMA

    def matches(value, rule):
        match rule["type"]:
            case "null":
                return value is None
            case "integer":
                return type(value) is int and value >= rule["minimum"]
            case "string":
                return (
                    isinstance(value, str)
                    and value in rule.get("enum", [value])
                    and rule.get("minLength", 0)
                    <= len(value)
                    <= rule.get("maxLength", 320)
                )
            case _:
                raise ValueError("Unexpected rule")

    shape = set(data) == set(schema["required"]) and all(
        matches(data[k], rule) for k, rule in schema["properties"].items()
    )
    if nonalert:
        location = line is None if explicit else type(line) is int and line == 0
    else:
        location = (
            type(line) is int and 1 <= line <= len(new.splitlines()) and line in changed
        )
    official = (
        shape and recognized and location and bool(explanation.strip())
        if explicit
        else parse_prediction(raw, len(new.splitlines()))["state"] != "invalid"
    )
    usable = official and location
    return dict(
        json_ok=decoded,
        schema_ok=shape,
        verdict=verdict,
        recognized=recognized,
        category=category,
        line=line,
        explanation=explanation,
        location_ok=location,
        official=official,
        usable=usable,
        expected=label,
        exact=usable
        and verdict == label[0]
        and (nonalert or [category, line] == label[1:]),
    )


def score():
    examples = {key: (new, changed, label) for key, _, new, changed, label in cases()}
    notes = json.loads((BASE / "verdict_notes.json").read_text())
    rows = []
    for line in LOG.read_text().splitlines():
        row = json.loads(line)
        case = row["case"]
        result = assess(row["raw"], row["arm"], *examples[case])
        support, note = (
            notes[row["model"]][case]["explicit"]
            if row["arm"] == "explicit"
            else (None, "Compact contract omits explanation.")
        )
        rows.append(row | result | dict(support=support, note=note))
    for model in notes:
        for arm in ("compact", "explicit"):
            batch = [r for r in rows if r["model"] == model and r["arm"] == arm]
            if Counter(r["case"] for r in batch) != Counter(examples.keys()):
                raise ValueError("Incomplete pairs")
            print(
                model,
                arm,
                {
                    field: sum(bool(r[field]) for r in batch)
                    for field in (
                        "json_ok",
                        "schema_ok",
                        "recognized",
                        "official",
                        "usable",
                        "exact",
                        "support",
                    )
                },
            )
            print(
                "correct",
                Counter(r["verdict"] for r in batch if r["exact"]),
                "invalid locations",
                sum(not r["location_ok"] for r in batch),
            )
            print(
                "false alerts",
                sum(
                    r["usable"]
                    and r["verdict"] == "REGRESSION"
                    and r["expected"][0] == "SAFE"
                    for r in batch
                ),
                "unknown",
                sum(r["usable"] and r["verdict"] == "UNKNOWN" for r in batch),
            )
            print(
                "tokens",
                sum(r["input"] for r in batch),
                sum(r["output"] for r in batch),
                "median",
                round(median(r["seconds"] for r in batch), 3),
                Counter(r["stop"] for r in batch),
            )
    output = BASE / "verdict_scored.jsonl"
    content = "".join(json.dumps(r) + "\n" for r in rows)
    if output.exists():
        if content != output.read_text():
            raise ValueError("Saved records differ from the new audit")
    else:
        with output.open("x") as file:
            file.write(content)


if __name__ == "__main__":
    score()
