"""Summarize synthetic fixture observations and separately reviewed answers."""

import json
from statistics import median

from evaluations.helper_selection import CASES, LOG


def metrics(rows):
    exact = unnecessary = requests = successful = 0
    for row in rows:
        expected = set(CASES[row["case"]][2])
        reads = row["reads"]
        attempts = sum(turn in ("native", "json") for turn in row["turns"])
        exact += bool(
            row["answer"]
            and not row["error"]
            and set(reads) == expected
            and attempts == len(expected)
        )
        requests += attempts
        successful += len(reads)
        unnecessary += len(set(reads) - expected)
    return {
        "reviews": len(rows),
        "exact": exact,
        "unnecessary_reads": unnecessary,
        "requests": requests,
        "successful": successful,
        "required_obtained": successful - unnecessary,
        "native": sum(r["turns"].count("native") for r in rows),
        "json_candidates": sum(r["turns"].count("json") for r in rows),
        "median_seconds": round(median(r["seconds"] for r in rows), 2),
    }


if __name__ == "__main__":
    rows = [json.loads(line) for line in LOG.read_text().splitlines()]
    for arm in ("guided", "neutral"):
        group = [r for r in rows if r["arm"] == arm]
        if sorted(r["case"] for r in group) != sorted(CASES):
            raise ValueError("Incomplete trial matrix")
        print(arm, metrics(group))
