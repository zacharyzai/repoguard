"""Paired historical-only output experiment. No repository or generated code runs."""

import argparse
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from evaluations.benchmark_changes import (
    DATA,
    MODEL,
    SCHEMA,
    ChangeReviewer,
    changes,
    review_model,
)
from evaluations.size_pilot import HOST, OPTIONS, PAIRS

BASE = Path(__file__).parent
LOG = BASE / "size_diagnosis.jsonl"
PILOT = BASE / "size_pilot.jsonl"
ARMS = {"A": 96, "B": 192, "C": 96, "D": 96}


def reason(raw, count):
    def distinct(pairs):
        if len(dict(pairs)) != len(pairs):
            raise ValueError
        return dict(pairs)

    try:
        data = json.loads(raw, object_pairs_hook=distinct)
    except json.JSONDecodeError:
        return "malformed" if raw.strip() else "empty"
    except (ValueError, RecursionError):
        return "duplicate-or-depth"
    if not isinstance(data, dict):
        return "shape"
    if not {"kind", "line"} <= data.keys():
        return "missing"
    if set(data) != {"kind", "line"}:
        return "extra"
    kind, line = data["kind"], data["line"]
    if not isinstance(kind, str) or not isinstance(line, int) or isinstance(line, bool):
        return "type"
    if kind not in SCHEMA["properties"]["kind"]["enum"]:
        return "unsupported"
    if line < 0 or line > count:
        return "outside"
    if kind in ("safe", "unknown"):
        return "valid" if line == 0 else "contradiction"
    return "valid" if line else "zero-alert"


def identities():
    return {
        item["model"]: item["digest"]
        for item in map(json.loads, PILOT.read_text().splitlines())
        if "digest" in item
    }


def records():
    saved = {}
    for line in PILOT.read_text().splitlines():
        row = json.loads(line)
        if "history" in row:
            if hashlib.sha256(DATA.read_bytes()).hexdigest() != row["history"]:
                raise ValueError("Changed corpus")
        if "model" in row:
            model = row["model"]
            saved[model] = {}
        if "case" in row:
            saved[model][row["case"]] = row
    return saved


def live():
    saved = records()
    reviewer = ChangeReviewer(host=HOST, model=MODEL)
    reviewer.require_tools()
    api = reviewer.client
    if api.ps().models:
        raise ValueError("Start with idle Ollama")
    cases = [r for r in changes() if r[0].rsplit("-", 1)[0] in PAIRS]
    expected = identities()
    installed = {m.model: m.digest for m in api.list().models}
    if len(expected) != 2 or any(
        installed.get(tag) != value for tag, value in expected.items()
    ):
        raise ValueError("Install the approved pilot digests before comparing")
    with LOG.open("x") as out:
        for offset, model in enumerate(reversed(saved)):
            reviewer.model = model
            if set(saved[model]) != {c[0] for c in cases}:
                raise ValueError("Unpaired pilot")
            api.generate(model=model, prompt="", options=OPTIONS, keep_alive="10m")
            try:
                (active,) = api.ps().models
                if active.digest != expected[model] or active.context_length != 8192:
                    raise ValueError("Model or context changed")
                reviewer.classify(
                    "".join(
                        [
                            "--- a/subject.py\n+++ b/subject.py\n@@ -1 +1 @@\n",
                            "-item = 12\n+item = (12)\n",
                        ]
                    )
                )
                for i, (name, before, after, _) in enumerate(cases):
                    arms = list(ARMS)
                    shift = (i + offset) % 4
                    for arm in arms[shift:] + arms[:shift]:
                        record = dict(model=model, case=name, arm=arm, reason="service")
                        send = api.chat

                        def observe(
                            send=send,
                            arm=arm,
                            name=name,
                            record=record,
                            after=after,
                            chosen=model,
                            **kwargs,
                        ):
                            signature = hashlib.sha256(
                                json.dumps(
                                    [
                                        kwargs["messages"],
                                        kwargs["options"],
                                        kwargs["format"],
                                    ],
                                    sort_keys=True,
                                ).encode()
                            ).hexdigest()
                            if signature != saved[chosen][name]["request_hash"]:
                                raise ValueError("Request differs from pilot")
                            kwargs["options"]["num_predict"] = ARMS[arm]
                            if arm == "D":
                                del kwargs["format"]
                            result = send(**kwargs)
                            raw = result.message.content or ""
                            record.update(
                                reason=reason(raw, len(after.splitlines())),
                                output=result.eval_count,
                                input=result.prompt_eval_count,
                                load_ns=result.load_duration,
                                decode_ns=result.eval_duration,
                                prompt_ns=result.prompt_eval_duration,
                                stop=result.done_reason,
                            )
                            return result

                        with patch.object(api, "chat", observe):
                            result = review_model(reviewer, before, after)
                        if record["reason"] == "empty":
                            result.update(state="invalid")
                        print(json.dumps(record | result), file=out, flush=True)
            finally:
                api.generate(model=model, prompt="", keep_alive=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", required=True, action="store_true")
    parser.parse_args()
    live()
