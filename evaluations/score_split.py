"""Score saved predictions independently of generation."""

import json
from statistics import median

from evaluations.review_split import DATA, score


def summarize(rows, cases):
    paired = {}
    for row in rows:
        key = row["case"], row["arm"]
        if key in paired:
            raise ValueError("Duplicate result")
        paired[key] = row
    if set(paired) != {(i, a) for i in range(1, len(cases) + 1) for a in "AB"}:
        raise ValueError("Incomplete comparison")
    for i in range(1, len(cases) + 1):
        if paired[i, "A"]["context"] != paired[i, "B"]["context"]:
            raise ValueError("Different references")
    for arm in "AB":
        durations = []
        counts = dict(
            exact=0,
            false_alarm=0,
            unknown=0,
            invalid=0,
            correct_safe=0,
            correct_unknown=0,
            cited=0,
        )
        for i, (rule, _, new, kind, line) in enumerate(cases, 1):
            row = paired[i, arm]
            calls = row["calls"]
            result = (
                score(calls[-1]["reply"], len(new.splitlines()), arm)
                if len(calls) == (1 if arm == "A" else 2)
                else {"state": "invalid", "alerts": []}
            )
            state = result["state"]
            counts["exact"] += result["alerts"] == [[kind, line]]
            counts["false_alarm"] += kind == "safe" and state == "alert"
            counts["unknown"] += state == "unknown"
            counts["invalid"] += state == "invalid"
            counts["correct_safe"] += kind == state == "safe"
            counts["correct_unknown"] += kind == state == "unknown"
            ref = json.loads(row["context"]) if row["context"] else {}
            counts["cited"] += bool(
                ref and ref["text"] == rule and result.get("citation") == ref["source"]
            )
            durations.append(row["seconds"])
        print(arm, counts, median(durations), sum(durations))
        for field in ("input", "output"):
            values = [
                call[field]
                for (i, a), row in paired.items()
                if a == arm
                for call in row["calls"]
            ]
            print(field, sum(values) if None not in values else "unavailable")


if __name__ == "__main__":
    summarize(
        [
            json.loads(line)
            for line in DATA.with_name("split_run.jsonl").read_text().splitlines()
        ],
        json.loads(DATA.read_text()),
    )
