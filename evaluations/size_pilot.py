"""Opt-in loopback pilot. No pulls, no execution of reviewed text."""

import argparse
import hashlib
import json
import random
import subprocess
from difflib import unified_diff
from pathlib import Path
from statistics import median
from threading import Event, Thread
from time import perf_counter
from urllib.request import ProxyHandler, build_opener

from app.rag.context_builder import review_messages
from evaluations.benchmark_changes import (
    DATA,
    MODEL,
    PROMPT,
    SCHEMA,
    SEED,
    ChangeReviewer,
    changes,
    parse_prediction,
    summarize,
)
from evaluations.format_probe import diagnose

BASE = Path(__file__).parent
FRESH = BASE / "size_holdout.json"
MODELS = [MODEL, "qwen2.5-coder:3b"]
OPTIONS = dict(seed=SEED, temperature=0.1, num_ctx=8192, num_predict=96)
PAIRS = {"discount", "access", "labels", "checkout"}
HOST = "http://127.0.0.1:11434"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def memory():
    rss = sum(
        int(line.split()[0])
        for line in command("ps", "-axo", "rss,comm").splitlines()
        if "ollama" in line.lower()
    )
    swap = command("sysctl", "-n", "vm.swapusage").split("used =")[1].split()[0]
    return dict(rss_kib=rss, swap=swap)


def trial(client, case, old, new):
    patch = "".join(
        unified_diff(
            old.splitlines(True),
            new.splitlines(True),
            "a/subject.py",
            "b/subject.py",
            n=10,
        )
    )
    messages = review_messages(
        PROMPT, "changes since HEAD in", "subject.py", "git_diff", patch, ""
    )
    start = perf_counter()
    try:
        response = client.client.chat(
            model=client.model, messages=messages, options=OPTIONS, format=SCHEMA
        )
    except (ValueError, OSError, ConnectionError, RuntimeError) as exc:
        return dict(
            case=case,
            state="error",
            alerts=[],
            seconds=perf_counter() - start,
            error=type(exc).__name__,
        )
    elapsed = perf_counter() - start
    raw = response.message.content or ""
    count = len(new.splitlines())
    result = parse_prediction(raw, count)
    return dict(
        case=case,
        **result,
        reason=diagnose(raw, count),
        seconds=elapsed,
        load_ns=response.load_duration,
        prompt_ns=response.prompt_eval_duration,
        decode_ns=response.eval_duration,
        input=response.prompt_eval_count,
        output=response.eval_count,
        stop=response.done_reason,
        request_hash=hashlib.sha256(
            json.dumps([messages, OPTIONS, SCHEMA], sort_keys=True).encode()
        ).hexdigest(),
    )


def pilot():
    client = ChangeReviewer(host=HOST, model=MODEL)
    client.require_tools()
    api = client.client
    if api.ps().models:
        raise RuntimeError("Start with an idle service")
    models = {m.model: m for m in api.list().models if m.model in MODELS}
    if set(models) != set(MODELS):
        raise RuntimeError("Both models must already be installed")
    with build_opener(ProxyHandler({})).open(HOST + "/api/version", timeout=5) as info:
        version = json.load(info)["version"]
    rows = [r for r in changes() if r[0].rsplit("-", 1)[0] in PAIRS]
    assert len(rows) == 8 and sum(bool(r[-1]) for r in rows) == 4
    assert (
        digest(DATA)
        == json.loads(DATA.with_name("change_run.jsonl").read_text().splitlines()[0])[
            "corpus_sha256"
        ]
    )
    assert (
        digest(FRESH)
        == "141697f50eee1cf22ecd8e0d5fe3969f19cd3bf5f6434e0d66724301c90f5c66"
    )
    order = MODELS.copy()
    random.Random(SEED).shuffle(order)
    with (BASE / "size_pilot.jsonl").open("x") as out:

        def save(**row):
            print(json.dumps(row), file=out, flush=True)

        save(
            version=version,
            hardware=command("sysctl", "-n", "machdep.cpu.brand_string", "hw.memsize"),
            os=command("sw_vers"),
            power=command("pmset", "-g", "batt"),
            thermal=command("pmset", "-g", "therm"),
            pressure=command("memory_pressure", "-Q").splitlines()[-1],
            settings=OPTIONS,
            history=digest(DATA),
            holdout=digest(FRESH),
            order=order,
        )
        for name in order:
            client.model = name
            model = models[name]
            save(
                model=name,
                digest=model.digest,
                params=model.details.parameter_size,
                quant=model.details.quantization_level,
                stored=model.size,
                before=memory(),
            )
            samples = []
            done = Event()

            def sample(done=done, samples=samples):
                while not done.wait(0.5):
                    samples.append(memory())

            worker = Thread(target=sample)
            worker.start()
            try:
                start = perf_counter()
                load = api.generate(
                    model=name, prompt="", options=OPTIONS, keep_alive="10m"
                )
                seconds = perf_counter() - start
                (active,) = api.ps().models
                assert active.digest == model.digest
                save(
                    preload_seconds=seconds,
                    load_ns=load.load_duration,
                    resident=active.size,
                    metal_bytes=active.size_vram,
                    context=getattr(active, "context_length", None),
                )
                save(
                    warmup=trial(
                        client,
                        "warmup",
                        "def identity(a):\n    return a\n",
                        "def identity(a):\n    return (a)\n",
                    )
                )
                for case, old, new, _ in rows:
                    save(**trial(client, case, old, new))
            finally:
                done.set()
                worker.join()
                api.generate(model=name, prompt="", keep_alive=0)
            save(
                samples=len(samples),
                peak_rss_kib=max(s["rss_kib"] for s in samples),
                after=memory(),
                pressure=command("memory_pressure", "-Q").splitlines()[-1],
            )


def score():
    targets = {
        case: target
        for case, _, _, target in changes()
        if case.rsplit("-", 1)[0] in PAIRS
    }
    records = [
        json.loads(line)
        for line in (BASE / "size_pilot.jsonl").read_text().splitlines()
    ]
    if records[0]["history"] != digest(DATA) or records[0]["holdout"] != digest(FRESH):
        raise ValueError("Dataset changed")
    groups = {}
    for row in records[1:]:
        if "model" in row:
            group = groups[row["model"]] = []
        if "case" in row:
            group.append(row)
    if set(groups) != set(MODELS):
        raise ValueError("Missing model")
    hashes = {}
    for model, group in groups.items():
        if [r["case"] for r in group] != list(targets):
            raise ValueError("Unpaired cases")
        for row in group:
            if (
                "request_hash" in row
                and hashes.setdefault(row["case"], row["request_hash"])
                != row["request_hash"]
            ):
                raise ValueError("Different requests")
        metrics = summarize([(targets[r["case"]], r) for r in group])
        metrics["correct_safe"] = sum(
            r["state"] == "safe" and targets[r["case"]] is None for r in group
        )
        metrics["p95_seconds"] = max(r["seconds"] for r in group)
        durations = [
            (r["prompt_ns"] + r["decode_ns"]) / 1e9
            for r in group
            if r["state"] != "error"
        ]
        metrics["median_inference_seconds"] = median(durations) if durations else None
        print(model, metrics)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    if parser.parse_args().live:
        pilot()
    else:
        score()
