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


def compare(client: OllamaClient, *, trace_rounds: int = 0) -> None:
    for index, case in enumerate(CASES):
        diff = patch_for(case)
        query = review_query(diff, diff=True)
        records = build_context(retrieve(query, load_documents(ROOT)))
        context = fit_context(diff, NAME, records)
        if not context:
            raise ValueError(f"Case {case} lacks context. Check documents and budget.")
        modes = ("context", "trace") if trace_rounds else ("plain", "context")
        for trial in range(trace_rounds or 1):
            order = modes if (index + trial) % 2 == 0 else modes[::-1]
            for mode in order:
                run_review(client, case, diff, mode, context, trial, bool(trace_rounds))


def run_review(
    client: OllamaClient, case: str, diff: str, mode: str, context: str,
    trial: int, paired: bool,
) -> None:
    supplied = "" if mode == "plain" else context
    seed = 42 + trial if paired else None
    start = perf_counter()
    if paired:
        reply = client.analyze_diff(
            diff, NAME, context=supplied, trace=mode == "trace", seed=seed,
            max_tokens=192,
        )
    else:
        reply = client.analyze_diff(diff, NAME, context=supplied)
    elapsed = perf_counter() - start
    refs = [json.loads(line)["source"] for line in supplied.splitlines()]
    cited = [
        ref for ref in refs if re.search(rf"(?<![\w./-]){re.escape(ref)}\b", reply)
    ]
    print(json.dumps({
        "case": case, "mode": mode, "model": client.model, "round": trial + 1,
        "seed": seed, "stop": client.stop_reason if paired else None,
        "seconds": round(elapsed, 2), "supplied": refs, "cited": cited,
        "status": "UNVERIFIED", "reply": reply,
    }), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--trace-rounds", type=int, choices=range(1, 11))
    args = parser.parse_args()
    compare(OllamaClient(timeout=300), trace_rounds=args.trace_rounds or 0)
