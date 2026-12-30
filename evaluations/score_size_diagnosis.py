"""Rescore the eight historical edits per model. Reads saved records only."""

import json
from collections import Counter
from statistics import median

from evaluations.benchmark_changes import changes, summarize
from evaluations.size_diagnosis import ARMS, LOG, records


def metrics(rows, targets):
    if Counter(row["case"] for row in rows) != Counter(targets.keys()):
        raise ValueError("Incomplete or repeated cases")
    stats = summarize([(targets[r["case"]], r) for r in rows])
    answered = [r for r in rows if r["state"] != "error"]
    return stats | dict(
        valid=sum(r["state"] in {"alert", "safe", "unknown"} for r in answered),
        safe_correct=sum(
            r["state"] == "safe" and targets[r["case"]] is None for r in rows
        ),
        reasons=Counter(r["reason"] for r in rows),
        stops=Counter(r["stop"] for r in answered),
        generated=sum(r["output"] for r in answered),
        median_tokens=median(r["output"] for r in answered) if answered else None,
        inference=median((r["decode_ns"] + r["prompt_ns"]) / 1e9 for r in answered)
        if answered
        else None,
    )


def report():
    previous = records()
    rows = [json.loads(line) for line in LOG.read_text().splitlines()]
    labels = {key: target for key, _, _, target in changes()}
    if len(rows) != sum(map(len, previous.values())) * len(ARMS):
        raise ValueError("Unexpected trial count")
    for model, old in previous.items():
        targets = {key: labels[key] for key in old}
        print(model, "historical", metrics(list(old.values()), targets))
        for arm in ARMS:
            group = [r for r in rows if r["model"] == model and r["arm"] == arm]
            print(model, arm, metrics(group, targets))
            print(
                "match pilot",
                sum(
                    all(
                        r[key] == old[r["case"]][key]
                        for key in ("state", "alerts", "reason")
                    )
                    for r in group
                ),
            )


if __name__ == "__main__":
    report()
