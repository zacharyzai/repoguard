"""Offline benchmark with evidence anchored by fixture path and line text."""

import json
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from app.rag.document_loader import DOCUMENTS, Passage, load_documents
from app.rag.retriever import retrieve, review_query

HERE = Path(__file__).resolve().parent


def resolve_labels(
    labels: list[dict[str, str]], sources: dict[str, list[str]]
) -> set[str]:
    """Require a unique full line within the labeled fixture before scoring."""
    expected = set()
    for label in labels:
        path, text = label["path"], label["text"]
        if path not in sources or not text.strip():
            raise ValueError(f"Invalid fixture path or blank evidence: {path!r}")
        matches = [
            number
            for number, line in enumerate(sources[path], 1)
            if line.strip() == text.strip()
        ]
        if len(matches) != 1:
            raise ValueError(
                f"{path}: expected one match for {text!r}, found {len(matches)}"
            )
        expected.add(f"{path}:{matches[0]}")
    return expected


def scores(hits: list[Passage], expected: set[str]) -> tuple[float, ...]:
    """Credit a passage once and each evidence line at most once."""
    remaining = expected.copy()
    ranks = []
    for rank, hit in enumerate(hits[:3], 1):
        lines = {
            f"{hit.path}:{n}" for n in range(hit.line, (hit.end_line or hit.line) + 1)
        }
        if remaining & lines:
            ranks.append(rank)
            remaining -= lines
    return (
        float(1 in ranks),
        len(ranks) / 3,
        1 - len(remaining) / len(expected),
        1 / ranks[0] if ranks else 0.0,
    )


def exact(hit: Passage, sources: dict[str, list[str]]) -> bool:
    lines = sources.get(hit.path, [])
    end = hit.end_line if hit.end_line is not None else hit.line
    return (
        1 <= hit.line <= end <= len(lines)
        and "\n".join(line.strip() for line in lines[hit.line - 1 : end]) == hit.text
    )


def benchmark(root: Path, sources: dict[str, list[str]]) -> None:
    cases = json.loads((HERE / "retrieval_cases.json").read_text())
    positive = []
    negatives = []
    timings = []
    correct = total = 0
    for index, case in enumerate(cases, 1):
        expected = resolve_labels(case["expected"], sources)
        query = case["query"]
        diff = query.startswith(("--- ", "diff --git ", "@@ "))
        start = perf_counter_ns()
        hits = retrieve(review_query(query, diff=diff), load_documents(root))
        timings.append((perf_counter_ns() - start) / 1_000_000)
        if expected:
            positive.append(scores(hits, expected))
        else:
            negatives.append(not hits)
        correct += sum(exact(hit, sources) for hit in hits)
        total += len(hits)
        print(f"{index:02}: {[hit.reference for hit in hits]}")
    columns = zip(*positive, strict=True)
    for name, values in zip(("P@1", "P@3", "Recall@3", "MRR@3"), columns, strict=True):
        print(f"{name}={mean(values):.3f}")
    print(f"{len(positive)} answerable, abstentions {sum(negatives)}/{len(negatives)}")
    print(
        f"Exact references: {correct}/{total}, median {median(timings):.3f} ms, "
        f"mean {mean(timings):.3f} ms"
    )


def main() -> None:
    # Exercise the production loader without depending on edits to the live README.
    with TemporaryDirectory() as directory:
        root = Path(directory)
        (root / ".git").mkdir()
        (root / "docs").mkdir()
        sources = {}
        for path in DOCUMENTS:
            fixture = HERE / "fixtures" / path
            if fixture.is_file():
                data = fixture.read_bytes()
                (root / path).write_bytes(data)
                sources[path] = data.decode().split("\n")
        benchmark(root, sources)


if __name__ == "__main__":
    main()
