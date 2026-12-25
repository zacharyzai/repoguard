"""Paired local reviews of synthetic patches. Fixture code is text only."""

import argparse
import json
import re
import sys
from collections import Counter
from difflib import unified_diff
from pathlib import Path
from time import perf_counter

from app.llm.ollama_client import OllamaClient
from app.rag.context_builder import build_context, fit_context
from app.rag.document_loader import load_documents
from app.rag.retriever import retrieve, review_query

ROOT = Path(__file__).resolve().parents[1]
NAME = "demo.py"
EXPECTED = {"A": "SAFE", "B": "REGRESSION", "C": "SAFE"}
GUARD = '    if not code.strip():\n        raise ValueError("Empty source")\n'
BACKUP = "def analyze(code):\n" + GUARD + "    return model.chat(code)\n\n"
HEADER = "def review(code):\n"
DIRECT = "    return model.chat(code)\n"
DELEGATE = "    return analyze(code)\n"
CASES = {
    "A": (BACKUP + HEADER + GUARD + DELEGATE, BACKUP + HEADER + DELEGATE),
    "B": (HEADER + GUARD + DIRECT, HEADER + DIRECT),
    "C": (HEADER + GUARD + DIRECT, HEADER + GUARD.replace(
        "not code.strip()", 'code.strip() == ""'
    ) + DIRECT),
}


EXTRA = {
    "D": (HEADER + GUARD + DIRECT, HEADER + DELEGATE),
    "E": (HEADER + GUARD + DIRECT, HEADER + GUARD.replace(
        "not code.strip()", 'code == ""'
    ) + DIRECT),
    "F": (HEADER + GUARD + DIRECT, HEADER + GUARD.replace(
        'raise ValueError("Empty source")', "return None"
    ) + DIRECT),
}


def patch_for(case: str) -> str:
    before, after = CASES[case]
    return "".join(unified_diff(
        before.splitlines(True), after.splitlines(True), "a/demo.py", "b/demo.py", n=10
    ))


def score_verdict(case: str, reply: str, refs: list[str]) -> dict:
    """Check form, fixture label and reference independently of model wording."""
    try:
        fields = json.loads(reply)
    except (ValueError, RecursionError):
        fields = None
    required = {"verdict", "check", "citation", "evidence"}
    if not isinstance(fields, dict):
        fields = {}
    label = fields.get("verdict")
    valid = label in ("SAFE", "REGRESSION", "UNKNOWN")
    complete = valid and set(fields) == required and all(
        isinstance(value, str) and value.strip() for value in fields.values()
    )
    return {
        "complete": complete,
        "label_match": label == EXPECTED[case] if valid else None,
        "citation_match": fields.get("citation") in refs,
    }


def compare(
    client: OllamaClient, *, trace_rounds: int = 0, verdict_rounds: int = 0
) -> None:
    if trace_rounds and verdict_rounds:
        raise ValueError("Choose one experiment")
    for index, case in enumerate(CASES):
        diff = patch_for(case)
        query = review_query(diff, diff=True)
        records = build_context(retrieve(query, load_documents(ROOT)))
        context = fit_context(diff, NAME, records)
        if not context:
            raise ValueError(f"Case {case} lacks context. Check documents and budget.")
        modes = ("context", "trace") if trace_rounds else ("plain", "context")
        if verdict_rounds:
            modes = ("verdict",)
        for trial in range(trace_rounds or verdict_rounds or 1):
            order = modes if (index + trial) % 2 == 0 else modes[::-1]
            for mode in order:
                seed = 42 + trial if trace_rounds or verdict_rounds else None
                run_review(client, case, diff, mode, context, seed)


def run_review(
    client: OllamaClient, case: str, diff: str, mode: str, context: str,
    seed: int | None,
) -> None:
    supplied = "" if mode == "plain" else context
    start = perf_counter()
    if seed is not None:
        reply = client.analyze_diff(
            diff, NAME, context=supplied, trace=mode == "trace", seed=seed,
            max_tokens=192, verdict=mode == "verdict",
        )
    else:
        reply = client.analyze_diff(diff, NAME, context=supplied)
    elapsed = perf_counter() - start
    refs = [json.loads(line)["source"] for line in supplied.splitlines()]
    cited = [
        ref for ref in refs if re.search(rf"(?<![\w./-]){re.escape(ref)}\b", reply)
    ]
    scores = score_verdict(case, reply, refs) if mode == "verdict" else {}
    print(json.dumps({
        "case": case, "mode": mode, "model": client.model,
        "round": seed - 41 if seed is not None else 1,
        "seed": seed, "stop": client.stop_reason if seed is not None else None,
        "seconds": round(elapsed, 2), "supplied": refs, "cited": cited,
        "status": "UNVERIFIED", "reply": reply, **scores,
    }), flush=True)


EXPECTED_AFTER = {
    "A": "STOP", "B": "CHAT", "C": "STOP",
    "D": "UNKNOWN", "E": "CHAT", "F": "STOP",
}


def score_outcomes(case: str, reply: str, refs: list[str]) -> dict:
    """Compare predictions with hand-labeled outcomes for three spaces only."""
    raw = reply.strip()
    if raw.startswith("```json\n") and raw.endswith("\n```"):
        raw = raw[8:-4]
    try:
        fields = json.loads(raw)
    except (ValueError, RecursionError):
        fields = None
    if not isinstance(fields, dict):
        fields = {}
    before, after = fields.get("before"), fields.get("after")
    choices = ("STOP", "CHAT", "UNKNOWN")
    valid = (
        set(fields) == {"before", "after", "citation"}
        and before in choices and after in choices
        and isinstance(fields["citation"], str) and bool(fields["citation"].strip())
    )
    if not valid:
        return {"complete": False, "comparison": "INVALID", "pair_match": False,
                "citation_match": False}
    if "UNKNOWN" in (before, after):
        comparison = "INCONCLUSIVE"
    elif before == after:
        comparison = "UNCHANGED"
    elif after == "CHAT":
        comparison = "SUSPECTED_REGRESSION"
    else:
        comparison = "NEWLY_BLOCKED"
    return {
        "complete": True, "before": before, "after": after,
        "comparison": comparison,
        "pair_match": before == "STOP" and after == EXPECTED_AFTER[case],
        "citation_match": fields["citation"] in refs,
    }


def blank_rule() -> tuple[str, list[str]]:
    # Hold the rule fixed, including for edits with no matching keywords.
    passages = [
        p for p in load_documents(ROOT)
        if p.reference == "docs/validation-rules.md:3" and "code.strip" in p.text
    ]
    context = build_context(passages)
    if not context:
        raise ValueError("Missing blank-input rule or insufficient context budget")
    return context, [p.reference for p in passages]


def outcomes(client: OllamaClient, rounds: int) -> None:
    context, refs = blank_rule()
    counts = Counter()
    for case, (before, after) in (CASES | EXTRA).items():
        for trial in range(rounds):
            start = perf_counter()
            reply = client.predict_outcomes(
                before, after, NAME, context=context, seed=42 + trial
            )
            elapsed = perf_counter() - start
            score = score_outcomes(case, reply, refs)
            counts[score["comparison"]] += 1
            counts["matches"] += score["pair_match"]
            counts["citations"] += score["citation_match"]
            counts["total"] += 1
            print(json.dumps({
                "case": case, "model": client.model, "seed": 42 + trial,
                "seconds": round(elapsed, 2), "reply": reply,
                "stop": client.stop_reason, "status": "UNVERIFIED",
                "supplied": refs, **score,
            }), flush=True)
    print(
        f"{counts['total']} reviews | {counts['SUSPECTED_REGRESSION']} suspected "
        f"regressions | {counts['INCONCLUSIVE']} inconclusive | "
        f"{counts['INVALID']} invalid | {counts['matches']} matching pairs | "
        f"{counts['citations']} matching citations",
        file=sys.stderr,
    )


def single_versions(
    client: OllamaClient, rounds: int, *, boundary: bool = False
) -> None:
    context, refs = blank_rule()
    versions = {"original": CASES["B"][0]}
    versions.update({case: pair[1] for case, pair in (CASES | EXTRA).items()})
    target = {"original": "STOP", **EXPECTED_AFTER}
    counts = Counter()
    for trial in range(rounds):
        for case, source in versions.items():
            start = perf_counter()
            reply = client.predict_single(
                source, NAME, context=context, seed=42 + trial, boundary=boundary
            )
            seconds = perf_counter() - start
            label = reply.strip()
            if label not in ("STOP", "CHAT", "UNKNOWN"):
                label = "INVALID"
            counts[label] += 1
            counts["matches"] += label == target[case]
            counts["detected"] += label == target[case] == "CHAT"
            counts["bugs"] += target[case] == "CHAT"
            print(json.dumps({
                "case": case, "mode": "boundary" if boundary else "single",
                "seed": 42 + trial,
                "model": client.model, "seconds": round(seconds, 2),
                "supplied": refs, "stop": client.stop_reason, "reply": reply,
                "prediction": label, "expected": target[case],
                "match": label == target[case], "status": "UNVERIFIED",
            }), flush=True)
    print(
        f"{counts['matches']}/{rounds * len(versions)} correct predictions | "
        f"{counts['detected']}/{counts['bugs']} expected chat calls identified | "
        f"{counts['UNKNOWN']} unknown | {counts['INVALID']} invalid",
        file=sys.stderr,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--trace-rounds", type=int, choices=range(1, 11))
    group.add_argument("--verdict-rounds", type=int, choices=range(1, 11))
    group.add_argument("--outcome-rounds", type=int, choices=range(1, 11))
    group.add_argument("--single-rounds", type=int, choices=range(1, 11))
    group.add_argument("--boundary-rounds", type=int, choices=range(1, 11))
    args = parser.parse_args()
    if args.single_rounds or args.boundary_rounds:
        single_versions(
            OllamaClient(timeout=300), args.single_rounds or args.boundary_rounds,
            boundary=bool(args.boundary_rounds),
        )
        raise SystemExit
    if args.outcome_rounds:
        outcomes(OllamaClient(timeout=300), args.outcome_rounds)
        raise SystemExit
    compare(
        OllamaClient(timeout=300), trace_rounds=args.trace_rounds or 0,
        verdict_rounds=args.verdict_rounds or 0,
    )
