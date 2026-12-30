"""Local-only diagnostic pass. Only synthetic changes, no source in new logs."""

import argparse
import json
import random
from pathlib import Path
from unittest.mock import patch as intercept
from urllib.request import ProxyHandler, build_opener

from app.validation import unique_fields
from evaluations.benchmark_changes import (
    MODEL,
    SCHEMA,
    SEED,
    ChangeReviewer,
    changes,
    review_model,
)

BASE = Path(__file__).parent
SIMPLE = {
    "type": "object",
    "required": ["kind", "line"],
    "properties": {"kind": {"type": "string"}, "line": {"type": "integer"}},
}
RUNS = {"original": (SCHEMA, 96), "simple": (SIMPLE, 96), "long": (SCHEMA, 192)}


def diagnose(reply, count):
    try:
        data = json.loads(reply, object_pairs_hook=unique_fields)
    except json.JSONDecodeError:
        return "malformed" if reply.strip() else "empty"
    except (ValueError, RecursionError):
        return "duplicate-or-depth"
    if not isinstance(data, dict):
        return "schema"
    if not {"kind", "line"} <= data.keys():
        return "missing"
    line = data["line"]
    kind = data["kind"]
    if (
        set(data) != {"kind", "line"}
        or not isinstance(line, int)
        or isinstance(line, bool)
        or kind not in SCHEMA["properties"]["kind"]["enum"]
        or line < 0
    ):
        return "schema"
    if kind in ("safe", "unknown"):
        return "valid" if line == 0 else "nonzero-" + kind
    if line == 0:
        return "zero-alert"
    return "valid" if line <= count else "outside"


def fresh():
    rows = []
    for name, kind, line, old, bug, safe in json.loads(
        (BASE / "format_holdout.json").read_text()
    ):
        for variant, value in (("bug", bug), ("safe", safe)):
            lines = old.splitlines()
            lines[line - 1] = value
            rows.append(
                (
                    name + "-" + variant,
                    old,
                    "\n".join(lines) + "\n",
                    (kind, line) if variant == "bug" else None,
                )
            )
    random.Random(SEED).shuffle(rows)
    return rows


def coupled(count):
    def branch(kinds, lines):
        return SCHEMA | {
            "properties": {
                "kind": {"type": "string", "enum": kinds},
                "line": {"type": "integer", "enum": lines},
            }
        }

    kinds = SCHEMA["properties"]["kind"]["enum"]
    return {
        "oneOf": [
            branch(["safe", "unknown"], [0]),
            branch(
                [k for k in kinds if k not in ("safe", "unknown")],
                list(range(1, count + 1)),
            ),
        ]
    }


class Probe(ChangeReviewer):
    def classify(self, patch):
        if self.arm == "coupled":
            schema, limit = coupled(self.count), 96
        else:
            schema, limit = RUNS[self.arm]

        def observe(**kwargs):
            kwargs["options"]["num_predict"] = limit
            kwargs["format"] = schema
            response = self.send(**kwargs)
            self.tokens = dict(
                input=response.prompt_eval_count,
                output=response.eval_count,
                stop=response.done_reason,
            )
            self.reason = diagnose(response.message.content or "", self.count)
            return response

        with intercept.object(self.client, "chat", observe):
            return super().classify(patch)


def run(location=False):
    client = Probe(host="http://127.0.0.1:11434", model=MODEL)
    client.require_tools()
    client.send = client.client.chat
    identity = next(m.digest for m in client.client.list().models if m.model == MODEL)
    with build_opener(ProxyHandler({})).open(
        "http://127.0.0.1:11434/api/version", timeout=5
    ) as info:
        version = json.load(info)["version"]
    path = BASE / ("format_location.jsonl" if location else "format_run.jsonl")
    with path.open("x") as out:
        print(
            json.dumps(dict(model=MODEL, digest=identity, version=version)),
            file=out,
            flush=True,
        )
        for group, rows in [("frozen", changes()), ("fresh", fresh())]:
            for i, (name, old, new, _target) in enumerate(rows):
                arms = ["original", "simple"]
                if i % 2:
                    arms.reverse()
                if group == "frozen" and i < 4:
                    arms.append("long")
                for arm in ["coupled"] if location else arms:
                    client.arm = arm
                    client.count = len(new.splitlines())
                    client.reason = "error"
                    client.tokens = {}
                    result = review_model(client, old, new)
                    print(
                        json.dumps(
                            dict(
                                group=group,
                                case=name,
                                arm=arm,
                                reason=client.reason,
                                **(client.tokens | result),
                            )
                        ),
                        file=out,
                        flush=True,
                    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", required=True)
    parser.add_argument("--location", action="store_true")
    run(parser.parse_args().location)
