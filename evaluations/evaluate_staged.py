"""Screen one advisory policy with real local Ruff. All snippets remain text."""

import json
from pathlib import Path
from statistics import median
from time import perf_counter

from app.staged import introduced_names
from evaluations.benchmark_changes import changes

DATA = Path(__file__).with_name("staged_cases.json")


def screen() -> dict:
    pairs = changes()
    groups = {
        "previous controls": [
            (name, before, after)
            for name, before, after, target in pairs
            if target is None
        ],
        **json.loads(DATA.read_text()),
    }
    totals = {
        "previous": 0,
        "fresh": 0,
        "alerts": 0,
        "targets": 0,
        "caught": 0,
        "failures": 0,
    }
    durations = []
    for group, entries in groups.items():
        for name, before, after, *target in entries:
            if target:
                totals["targets"] += 1
            else:
                totals["previous" if group == "previous controls" else "fresh"] += 1
            start = perf_counter()
            try:
                hits = introduced_names(before, after)
            except ValueError:
                totals["failures"] += 1
                print(f"Incomplete: {group} / {name}")
                continue
            durations.append(perf_counter() - start)
            if target:
                symbol, line = target
                if (
                    len(hits) == 1
                    and hits[0]["location"]["row"] == line
                    and (hits[0]["message"] == f"Undefined name `{symbol}`")
                ):
                    totals["caught"] += 1
                else:
                    print(f"Miss or extra warning: {name}")
            elif hits:
                totals["alerts"] += 1
                print(f"False alarm: {group} / {name}")
    if durations:
        totals["median_ms"] = round(1000 * median(durations), 2)
    totals["eligible"] = (
        totals["previous"] == 16
        and totals["fresh"] == 60
        and totals["targets"] == totals["caught"] == 12
        and totals["alerts"] == totals["failures"] == 0
    )
    return totals


if __name__ == "__main__":
    result = screen()
    print(json.dumps(result))
    raise SystemExit(0 if result["eligible"] else 1)
