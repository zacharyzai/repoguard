"""Paired local reviews of synthetic patches. Fixture code is text only."""

import argparse
import json
import re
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--trace-rounds", type=int, choices=range(1, 11))
    group.add_argument("--verdict-rounds", type=int, choices=range(1, 11))
    args = parser.parse_args()
    compare(
        OllamaClient(timeout=300), trace_rounds=args.trace_rounds or 0,
        verdict_rounds=args.verdict_rounds or 0,
    )
