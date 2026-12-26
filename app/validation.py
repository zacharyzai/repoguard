"""Validate narrow claims against the exact reviewed text, never a model fix."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from app.validation_runner import Status, run_scenario

RUFF = [
    str(Path(sys.executable).with_name("ruff")),
    "check",
    "--isolated",
    "--no-cache",
    "--ignore-noqa",
    "--select",
    "F821",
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
    record = {"argv": RUFF, "timeout_seconds": 10}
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
            if type(d["location"]["row"]) is not int:
                raise ValueError("Invalid location")
        return record, diagnostics
    except subprocess.TimeoutExpired as exc:
        return record | {
            "error": "Ruff timed out",
            "stdout": (exc.stdout or b"").decode(errors="replace"),
            "stderr": (exc.stderr or b"").decode(errors="replace"),
        }, []
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        return record | {"error": str(exc)}, []


def validate(source: str, path: str, reply: str, *, approval=None, image=None) -> dict:
    digest = hashlib.sha256(source.encode()).hexdigest()
    items = parse_findings(reply, source.count("\n") + int(not source.endswith("\n")))
    findings = []
    results = []
    methods = {}
    diagnostics = []
    if any(item["kind"] != "other" for item in items):
        methods["ruff"], diagnostics = lint(source)
    for index, item in enumerate(items, 1):
        finding_id = f"F{index}"
        findings.append(dict(id=finding_id, **item))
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
        path=path, sha256=digest, findings=findings, validation=results, methods=methods
    )
