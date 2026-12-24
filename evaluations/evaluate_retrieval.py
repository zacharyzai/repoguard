"""Run from the project root with python -m evaluations.evaluate_retrieval."""

import json
from pathlib import Path
from statistics import mean, median
from time import perf_counter_ns

from app.rag.document_loader import load_documents
from app.rag.retriever import retrieve, review_query

ROOT = Path(__file__).resolve().parents[1]
K = 3


def main() -> None:
    cases = json.loads(Path(__file__).with_name("retrieval_cases.json").read_text())
    precision = []
    recall = []
    timings = []
    correct = total = 0
    for index, case in enumerate(cases, 1):
        expected = set(case["expected"])
        start = perf_counter_ns()
        query = case["query"]
        terms = review_query(query, diff=query.startswith("--- "))
        hits = retrieve(terms, load_documents(ROOT), K)
        timings.append((perf_counter_ns() - start) / 1_000_000)
        found = [hit.reference for hit in hits]
        matches = len(expected.intersection(found))
        precision.append(matches / K)
        recall.append(matches / len(expected))
        # Independently check the reported text against the original physical line.
        for hit in hits:
            lines = (ROOT / hit.path).read_bytes().decode().split("\n")
            if 1 <= hit.line <= len(lines) and lines[hit.line - 1].strip() == hit.text:
                correct += 1
            total += 1
        print(f"{index:02}: {found} missing={sorted(expected.difference(found))}")
    print(f"{len(cases)} cases, precision@{K}={mean(precision):.3f}, "
          f"recall@{K}={mean(recall):.3f}")
    print(f"Exact references: {correct}/{total}, median {median(timings):.3f} ms, "
          f"mean {mean(timings):.3f} ms")


if __name__ == "__main__":
    main()
