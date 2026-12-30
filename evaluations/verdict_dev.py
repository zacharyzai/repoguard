"""Loopback experiment on synthetic historical-independent edits."""

import argparse
import hashlib
import json
import random
from difflib import unified_diff
from pathlib import Path
from time import perf_counter

from app.rag.context_builder import review_messages
from evaluations.benchmark_changes import (
    KINDS,
    PROMPT,
    SCHEMA,
    SEED,
    ChangeReviewer,
)

BASE = Path(__file__).parent
DATA = BASE / "verdict_dev.json"
LOG = BASE / "verdict_live.jsonl"
FROZEN = "1516f4145056451f9f009142b47dbe5ca3234f496beeeed69ee19e4bcd58d34c"
EXPLICIT = (
    PROMPT.split("Use safe if")[0]
    + """Decide the verdict first. SAFE means no apparent regression. UNKNOWN means
missing context prevents judgment. REGRESSION means a new defect.
Return only verdict, category, line and explanation as JSON. For SAFE and
UNKNOWN set category and line to null. For REGRESSION use a listed category
and the 1-based changed line in the new file. Explain the relevant behavior
or missing evidence in one brief sentence."""
)


def branch(verdicts, alert):
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["verdict", "category", "line", "explanation"],
        "properties": {
            "verdict": {"type": "string", "enum": verdicts},
            "category": {"type": "string", "enum": [*KINDS, "other"]}
            if alert
            else {"type": "null"},
            "line": {"type": "integer", "minimum": 1} if alert else {"type": "null"},
            "explanation": {"type": "string", "minLength": 1, "maxLength": 320},
        },
    }


FORMAT = {"oneOf": [branch(["SAFE", "UNKNOWN"], False), branch(["REGRESSION"], True)]}
OPTIONS = dict(seed=SEED, temperature=0.1, num_ctx=8192, num_predict=96)


def cases():
    if hashlib.sha256(DATA.read_bytes()).hexdigest() != FROZEN:
        raise ValueError("Labels changed")
    rows = json.loads(DATA.read_text())
    random.Random(SEED).shuffle(rows)
    for name, old, line, replace, expected, kind, location, _ in rows:
        lines = old.splitlines()
        lines[line - 1 : line] = replace
        new = "\n".join(lines) + "\n"
        patch = "".join(
            unified_diff(
                old.splitlines(True),
                new.splitlines(True),
                "a/subject.py",
                "b/subject.py",
                n=10,
            )
        )
        yield (
            name,
            patch,
            new,
            set(range(line, line + len(replace))),
            [expected, kind, location],
        )


def run():
    reviewer = ChangeReviewer(host="http://127.0.0.1:11434", model="qwen2.5-coder:7b")
    reviewer.require_tools()
    api = reviewer.client
    if api.ps().models:
        raise ValueError("Start idle")
    installed = {m.model: m.digest for m in api.list().models}
    models = {
        r["model"]: r["digest"]
        for r in map(json.loads, (BASE / "size_pilot.jsonl").read_text().splitlines())
        if "digest" in r
    }
    trials = list(cases())
    with LOG.open("x") as log:
        for j, (model, digest) in enumerate(models.items()):
            if installed[model] != digest:
                raise ValueError("Changed model")
            api.generate(model=model, prompt="", options=OPTIONS, keep_alive="10m")
            try:
                api.chat(
                    model=model,
                    messages=[{"role": "user", "content": "Return the word ready."}],
                    options=OPTIONS,
                )
                for i, (name, patch, _, _, _) in enumerate(trials):
                    for arm in (
                        ["compact", "explicit"]
                        if (i + j) % 2 == 0
                        else ["explicit", "compact"]
                    ):
                        prompt, schema = (
                            (PROMPT, SCHEMA) if arm == "compact" else (EXPLICIT, FORMAT)
                        )
                        messages = review_messages(
                            prompt,
                            "changes since HEAD in",
                            "subject.py",
                            "git_diff",
                            patch,
                            "",
                        )
                        start = perf_counter()
                        response = api.chat(
                            model=model,
                            messages=messages,
                            format=schema,
                            options=OPTIONS,
                        )
                        print(
                            json.dumps(
                                dict(
                                    model=model,
                                    case=name,
                                    arm=arm,
                                    seconds=perf_counter() - start,
                                    input=response.prompt_eval_count,
                                    output=response.eval_count,
                                    stop=response.done_reason,
                                    raw=response.message.content,
                                )
                            ),
                            file=log,
                            flush=True,
                        )
            finally:
                api.generate(model=model, prompt="", keep_alive=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", required=True, action="store_true")
    parser.parse_args()
    run()
