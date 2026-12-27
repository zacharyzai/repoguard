"""Validate narrow claims against the exact reviewed text, never a model fix."""

import hashlib
import json
import subprocess
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

from app.validation_runner import Status, run_scenario

RUFF = [
    str(Path(sys.executable).with_name("ruff")),
    "check",
    "--isolated",
    "--no-cache",
    "--ignore-noqa",
    "--select",
    "F,B,S",
    "--output-format",
    "json",
    "--stdin-filename",
    "subject.py",
    "-",
]


def unique_fields(pairs: list[tuple]) -> dict:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field")
    return fields


def parse_findings(reply: str, lines: int) -> list[dict]:
    try:
        items = json.loads(reply, object_pairs_hook=unique_fields)
    except (ValueError, RecursionError) as error:
        raise ValueError("Invalid findings JSON") from error
    if not isinstance(items, list) or len(items) > 10:
        raise ValueError("Expected up to ten findings")
    for item in items:
        if not (
            isinstance(item, dict)
            and set(item) == {"kind", "claim", "line", "symbol"}
            and isinstance(item["symbol"], str)
            and item["symbol"].isidentifier()
            and item["kind"] in ("undefined-name", "division-by-zero", "other")
            and type(item["line"]) is int
            and 1 <= item["line"] <= lines
            and isinstance(item["claim"], str)
            and 0 < len(item["claim"].strip())
            and len(item["claim"]) <= 500
        ):
            raise ValueError("Invalid finding fields or source location")
    return items


def lint(source: str) -> tuple[dict, list]:
    """Ruff parses stdin only. Never discover repository settings or apply fixes."""
    record = {
        "argv": RUFF,
        "timeout_seconds": 10,
        "sha256": hashlib.sha256(source.encode()).hexdigest(),
    }
    try:
        result = subprocess.run(
            RUFF,
            input=source.encode(),
            capture_output=True,
            timeout=record["timeout_seconds"],
            cwd="/",
            env={"LANG": "C", "RAYON_NUM_THREADS": "1"},
        )
        record.update(
            exit=result.returncode,
            stdout=result.stdout.decode(),
            stderr=result.stderr.decode(errors="replace"),
        )
        if result.returncode not in (0, 1):
            return record | {"error": "Ruff failed"}, []
        diagnostics = json.loads(record["stdout"])
        if not isinstance(diagnostics, list) or bool(diagnostics) != bool(
            result.returncode
        ):
            raise ValueError("Inconsistent Ruff response")
        for d in diagnostics:
            if not isinstance(d["code"], str) or not isinstance(d["message"], str):
                raise ValueError("Invalid diagnostic")
            if any(
                type(d["location"][axis]) is not int or d["location"][axis] < 1
                for axis in ("row", "column")
            ):
                raise ValueError("Invalid location")
        return record, diagnostics
    except subprocess.TimeoutExpired as exc:
        return record | {
            "error": "Ruff timed out",
            "stdout": (exc.stdout or b"").decode(errors="replace"),
            "stderr": (exc.stderr or b"").decode(errors="replace"),
        }, []
    except OSError:
        return record | {"error": "Cannot start Ruff in the project environment"}, []
    except (ValueError, TypeError, KeyError, RecursionError):
        return record | {"error": "Invalid Ruff response"}, []


def tool_findings(diagnostics: list[dict]) -> list[dict]:
    return [
        dict(
            origin="tool-detected",
            tool="ruff",
            rule=d["code"],
            line=d["location"]["row"],
            column=d["location"]["column"],
            message=d["message"],
        )
        for d in diagnostics
    ]


def static_review(source: str, baseline: str | None = None) -> dict:
    """Compare two complete snapshots. Never lint unified diff markup."""
    record, diagnostics = lint(source)
    evidence = {
        "sha256": record["sha256"],
        "findings": [],
        "error": record.get("error"),
    }
    if baseline is not None:
        evidence["head_sha256"] = hashlib.sha256(baseline.encode()).hexdigest()
    if evidence["error"]:
        return evidence
    existing = Counter()
    if baseline is not None:
        prior, previous = lint(baseline)
        if "error" in prior or any(d["code"] == "invalid-syntax" for d in previous):
            evidence["error"] = "HEAD comparison unavailable"
        else:
            # Map equal blocks to their new rows, including lines shifted by insertions.
            matcher = SequenceMatcher(None, baseline.splitlines(), source.splitlines())
            rows = {
                old + offset + 1: new + offset + 1
                for old, new, size in matcher.get_matching_blocks()
                for offset in range(size)
            }
            for d in previous:
                loc = d["location"]
                existing[
                    rows.get(loc["row"]), loc["column"], d["code"], d["message"]
                ] += 1
    unmatched = []
    for d in diagnostics:
        loc = d["location"]
        key = (loc["row"], loc["column"], d["code"], d["message"])
        if existing[key]:
            existing[key] -= 1
            continue
        unmatched.append(d)
    evidence["findings"] = tool_findings(unmatched)
    return evidence


def format_static(evidence: dict) -> str:
    """Present evidence separately from any model-written prose."""
    lines = []
    if evidence["error"]:
        lines.append(f"Ruff incomplete: {evidence['error']} (current results only)")
    elif "head_sha256" in evidence:
        lines.append(f"Ruff: {len(evidence['findings'])} new diagnostics vs HEAD")
    else:
        lines.append(f"Ruff: {len(evidence['findings'])} diagnostics")
    for hit in evidence["findings"]:
        lines.append(
            f"[tool-detected] {hit['line']}:{hit['column']} "
            f"{hit['rule']} {hit['message']}"
        )
    return "\n".join(lines)


def validate(
    source: str, path: str, reply: str, *, approval=None, image=None, static=None
) -> dict:
    digest = hashlib.sha256(source.encode()).hexdigest()
    items = parse_findings(reply, source.count("\n") + int(not source.endswith("\n")))
    findings = []
    results = []
    record, diagnostics = lint(source) if static is None else static
    if record["sha256"] != digest:
        raise ValueError("Ruff input changed before validation")
    methods = {"ruff": record}
    for index, item in enumerate(items, 1):
        finding_id = f"F{index}"
        findings.append(dict(id=finding_id, origin="model-suspected", **item))
        status, reason, method = Status.SUSPECTED, "No supported check", None
        if item["kind"] != "other":
            method = "ruff"
            if "error" in methods["ruff"]:
                status, reason = Status.FAILED, "Static check failed"
            elif any(d["code"] == "invalid-syntax" for d in diagnostics):
                status, reason = Status.UNCLEAR, "Source did not parse"
            elif item["kind"] == "undefined-name":
                if any(
                    d["code"] == "F821"
                    and d["location"]["row"] == item["line"]
                    and d["message"] == f"Undefined name `{item['symbol']}`"
                    for d in diagnostics
                ):
                    status, reason = (
                        Status.VERIFIED,
                        "Ruff F821 matches line and name only",
                    )
                else:
                    status, reason = Status.MISSED, "No matching F821 at this line"
            elif item["line"] != 2 or item["symbol"] not in ("buggy_function", "x"):
                status, reason = Status.UNCLEAR, "Unsupported location or function"
            elif not approval:
                status, reason = Status.SUSPECTED, "Runtime scenario requires approval"
            else:
                method = "pytest"
                if method not in methods:
                    methods[method] = run_scenario(source, image, approval)
                status = methods[method]["status"]
                reason = "Check whether buggy_function(10) raises ZeroDivisionError"
        results.append(
            dict(
                finding_id=finding_id,
                status=status,
                method=method,
                scope=reason,
                evidence=["ruff", "pytest"]
                if method == "pytest"
                else [method]
                if method
                else [],
            )
        )
    return dict(
        path=path,
        sha256=digest,
        findings=findings,
        validation=results,
        methods=methods,
        tool_findings=tool_findings(diagnostics),
    )
