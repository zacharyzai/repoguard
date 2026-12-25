"""Paired local reviews of synthetic patches. Fixture code is text only."""

import json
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


def compare(client: OllamaClient) -> None:
    for index, case in enumerate(CASES):
        diff = patch_for(case)
        query = review_query(diff, diff=True)
        records = build_context(retrieve(query, load_documents(ROOT)))
        context = fit_context(diff, NAME, records)
        if not context:
            raise ValueError(f"Case {case} lacks context. Check documents and budget.")
        modes = ("plain", "context") if index % 2 == 0 else ("context", "plain")
        for mode in modes:
            supplied = context if mode == "context" else ""
            start = perf_counter()
            reply = client.analyze_diff(diff, NAME, context=supplied)
            elapsed = perf_counter() - start
            refs = [json.loads(line)["source"] for line in supplied.splitlines()]
            print(json.dumps({
                "case": case, "mode": mode, "model": client.model,
                "seconds": round(elapsed, 2), "supplied": refs,
                "status": "UNVERIFIED", "reply": reply,
            }), flush=True)


if __name__ == "__main__":
    compare(OllamaClient(timeout=300))
