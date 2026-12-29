"""Generate the transfer tables from a complete paired log."""

import json
from statistics import median

from evaluations.cross_review import LABELS, LOG, parse


def summarize(rows, cases):
    keys = {
        (i, d, r)
        for i in range(len(cases))
        for d in (True, False)
        for r in (True, False)
    }
    if (
        len(rows) != len(keys)
        or {(r["index"], r["diff"], r["docs"]) for r in rows} != keys
    ):
        raise ValueError("Incomplete or duplicated comparison")
    for row in rows:
        case = cases[row["index"]]
        if row["state"] != "error":
            row.update(parse(row["reply"], len(case["after"].splitlines())))
        row.update(case)
    print(
        "| Group | Mode | Docs | P@2 | R@2 | Exact | FP | Unknown correct | "
        "Invalid | Errors | Cite | Static | Median s |"
    )
    print("|" + "---|" * 13)
    groups = {"All": rows}
    for key in ("repo", "kind"):
        for value in sorted({r[key] for r in rows}):
            groups[value] = [r for r in rows if r[key] == value]
    for name, group in groups.items():
        for diff in (False, True):
            for docs in (False, True):
                sample = [r for r in group if r["diff"] == diff and r["docs"] == docs]

                def ratio(test, subset=sample):
                    return (
                        f"{sum(bool(test(r)) for r in subset)}/{len(subset)}"
                        if subset
                        else "—"
                    )

                bugs = [r for r in sample if r["line"]]
                safe = [r for r in sample if r["kind"] == "safe"]
                missing = [r for r in sample if r["kind"] == "unknown"]
                for r in sample:
                    r["refs"] = [
                        json.loads(line)["source"] for line in r["context"].splitlines()
                    ]
                hits = sum(r["rule"] in r["refs"] for r in sample)
                print(
                    "|",
                    " | ".join(
                        [
                            name,
                            "diff" if diff else "file",
                            "yes" if docs else "no",
                            f"{hits}/{2 * len(sample)}" if docs else "—",
                            f"{hits}/{len(sample)}" if docs else "—",
                            ratio(
                                lambda r: r["alerts"] == [[r["kind"], r["line"]]], bugs
                            ),
                            ratio(lambda r: r["state"] == "alert", safe),
                            ratio(lambda r: r["state"] == "unknown", missing),
                            ratio(lambda r: r["state"] == "invalid"),
                            ratio(lambda r: r["state"] == "error"),
                            ratio(
                                lambda r: (
                                    r["state"] != "invalid"
                                    and r.get("citation") == r["rule"]
                                    and r["rule"] in r["refs"]
                                )
                            )
                            if docs
                            else "—",
                            ratio(
                                lambda r: (
                                    r["checks"]["error"] is None
                                    and any(
                                        h["rule"] == "F821" and h["line"] == r["line"]
                                        for h in r["checks"]["findings"]
                                    )
                                ),
                                [r for r in bugs if r["kind"] == "undefined-name"],
                            ),
                            f"{median(r['seconds'] for r in sample):.2f}",
                        ]
                    ),
                    "|",
                )


if __name__ == "__main__":
    summarize(
        [json.loads(line) for line in LOG.read_text().splitlines()],
        json.loads(LABELS.read_text()),
    )
