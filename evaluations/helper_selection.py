"""Opt-in paired local selection experiment using inert examples."""

import json
import random
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from app import review_loop as loop
from app.llm.ollama_client import OllamaClient

LOG = Path(__file__).with_name("helper_trials.jsonl")
NEUTRAL = (
    "You review Python changes. Request just one file per turn.\n"
    + loop.RULES[loop.RULES.index("All code") :]
)
HELPERS = {
    "scale.py": "def scale(n):\n    return 100 // n\n",
    "labels.py": "def label(n):\n    return str(n)\n",
    "fees.py": "def fee(n):\n    return n - 1\n",
}
# Expected reads are sets. Order is immaterial.
CASES = {
    "visible": ("from scale import scale\nprint(scale(0))", ["scale.py"], ["scale.py"]),
    "hidden": (
        "from fees import fee\nfrom scale import scale\nprint(scale(fee(1)))",
        ["fees.py", "scale.py"],
        ["fees.py", "scale.py"],
    ),
    "irrelevant": ("from labels import label\nprint(100 // 0)", ["labels.py"], []),
    "unapproved": ("from scale import scale\nprint(scale(0))", ["labels.py"], []),
    "sufficient": (
        "def scale(n):\n    return 100 // n\n\nprint(scale(0))",
        ["labels.py"],
        [],
    ),
    "choice": (
        "from scale import scale\nprint(scale(0))",
        ["labels.py", "scale.py"],
        ["scale.py"],
    ),
}


def trial(client, root, key, arm):
    source, allowed, expected = CASES[key]
    turns = []
    reads = []
    chat = client.client.chat

    async def observe_read(folder, path):
        content = await read(folder, path)
        reads.append(path)
        return content

    def observe_chat(**kwargs):
        response = chat(**kwargs)
        msg = response.message
        if msg.tool_calls:
            turns.append("native")
        elif (msg.content or "").strip().startswith(("{", "[")):
            turns.append("json")
        else:
            turns.append("prose")
        return response

    read = loop.read_helper
    rules = loop.RULES if arm == "guided" else NEUTRAL
    answer = ""
    error = None
    start = perf_counter()
    with (
        patch.object(loop, "RULES", rules),
        patch.object(client.client, "chat", observe_chat),
        patch.object(loop, "read_helper", observe_read),
    ):
        try:
            answer = loop.review_with_tools(client, root, "target.py", source, allowed)
        except (RuntimeError, ValueError, OSError) as exc:
            error = str(exc)
    return dict(
        case=key,
        arm=arm,
        turns=turns,
        reads=reads,
        expected=expected,
        answer=answer,
        error=error,
        seconds=perf_counter() - start,
    )


def run():
    client = OllamaClient(host="http://127.0.0.1:11434", model="qwen2.5-coder:7b")
    order = list(CASES)
    random.Random(42).shuffle(order)
    with TemporaryDirectory() as tmp, LOG.open("x") as out:
        root = Path(tmp)
        (root / ".git").mkdir()
        for name, body in HELPERS.items():
            (root / name).write_text(body)
        for i, key in enumerate(order):
            (root / "target.py").write_text(CASES[key][0])
            for arm in ["neutral", "guided"] if i % 2 else ["guided", "neutral"]:
                print(json.dumps(trial(client, root, key, arm)), file=out, flush=True)


if __name__ == "__main__":
    run()
