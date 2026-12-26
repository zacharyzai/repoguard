import hashlib
import json
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app import main, validation, validation_runner
from app.validation import validate

SOURCE = "def buggy_function(x):\n    return x / 0\n"
IMAGE = "sha256:" + "a" * 64
CID = "b" * 64
DIGEST = hashlib.sha256(SOURCE.encode()).hexdigest()
DIVISION = dict(kind="division-by-zero", line=2, symbol="buggy_function", claim="zero")
NAME = dict(kind="undefined-name", line=1, symbol="missing", claim="undefined name")


def test_real_static_evidence_and_unrelated_claims():
    code = "print(missing)  # noqa: F821\nprint(123)"
    claims = [
        NAME,
        NAME | {"line": 2},
        NAME | {"symbol": "other"},
        NAME | {"kind": "other"},
    ]
    report = validate(code, "demo.py", json.dumps(claims))
    assert report["sha256"] == hashlib.sha256(code.encode()).hexdigest()
    assert [r["status"] for r in report["validation"]] == [
        "Verified",
        "Not reproduced",
        "Not reproduced",
        "Suspected",
    ]
    for finding, result in zip(report["findings"], report["validation"], strict=True):
        assert finding["id"] == result["finding_id"]
        assert "status" not in finding
    record = report["methods"]["ruff"]
    assert json.loads(record["stdout"])[0]["code"] == "F821"
    assert "--isolated" in record["argv"] and record["exit"] == 1


def test_invalid_source_is_inconclusive():
    report = validate("def broken(:", "a.py", json.dumps([NAME]))
    assert report["validation"][0]["status"] == "Inconclusive"


@pytest.mark.parametrize(
    "extra",
    [
        {"test": "def test_broken(:"},
        {"fix": "pass"},
        {"status": "Verified"},
        {"line": True},
        {"line": 3},
    ],
)
def test_generated_payload_rejected_before_tools(monkeypatch, extra):
    monkeypatch.setattr(validation, "lint", Mock(side_effect=AssertionError))
    with pytest.raises(ValueError):
        validate(SOURCE, "file.py", json.dumps([DIVISION | extra]))


@pytest.mark.parametrize(
    "failure", [FileNotFoundError("ruff"), subprocess.TimeoutExpired("ruff", 10)]
)
def test_missing_or_stalled_ruff(monkeypatch, failure):
    monkeypatch.setattr(subprocess, "run", Mock(side_effect=failure))
    report = validate("print(missing)", "a.py", json.dumps([NAME]))
    assert report["validation"][0]["status"] == "Validation failed"
    assert "error" in report["methods"]["ruff"]


def test_scenario_requires_approval_and_shape(monkeypatch):
    monkeypatch.setattr(validation_runner, "docker", Mock(side_effect=AssertionError))
    for code, digest, status in [
        (SOURCE, None, "Suspected"),
        (SOURCE, "stale", "Inconclusive"),
        (SOURCE, DIGEST, "Validation failed"),
        ("import os\n" + SOURCE, None, "Inconclusive"),
    ]:
        if code != SOURCE:
            digest = hashlib.sha256(code.encode()).hexdigest()
        result = validate(code, "demo.py", json.dumps([DIVISION]), approval=digest)
        assert result["validation"][0]["status"] == status


@pytest.mark.parametrize(
    ("reply", "exit_code", "expected"),
    [
        ("OBSERVED_ZERO_DIVISION", "0", "Verified"),
        ("OBSERVED_NORMAL_RETURN", "0", "Not reproduced"),
        ("OBSERVED_ZERO_DIVISION", "1", "Validation failed"),
        ("", "0", "Inconclusive"),
        (subprocess.TimeoutExpired("pytest", 15), "0", "Validation failed"),
        (FileNotFoundError("docker"), "0", "Validation failed"),
    ],
)
def test_isolated_protocol(monkeypatch, reply, exit_code, expected):
    def response(value):
        return SimpleNamespace(returncode=0, stdout=value.encode(), stderr=b"")

    runner = Mock(
        side_effect=[
            response(CID),
            reply if isinstance(reply, Exception) else response(reply),
            response(exit_code),
            response(""),
        ]
    )
    monkeypatch.setattr(validation_runner, "docker", runner)
    report = validate(
        SOURCE, "demo.py", json.dumps([DIVISION]), approval=DIGEST, image=IMAGE
    )
    assert report["validation"][0]["status"] == expected
    args = runner.call_args_list[0].args[0]
    assert {
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--user=65534:65534",
        "--cpus=0.5",
        "--memory=256m",
        "--pids-limit=32",
        "--pull=never",
    } <= set(args)
    assert SOURCE not in args and "--volume" not in args
    assert runner.call_args_list[1].kwargs["data"] == SOURCE.encode()
    assert runner.call_args.args[0] == ["rm", "--force", "--volumes", CID]


def test_cli_uses_one_snapshot(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "demo.py"
    path.write_text("print(missing)")
    model = Mock()
    model.structured_findings.return_value = json.dumps([NAME])
    monkeypatch.setattr(main, "OllamaClient", lambda: model)
    monkeypatch.setattr(sys, "argv", ["repoguard", "--validate", str(path)])
    main.main()
    report = json.loads(capsys.readouterr().out)
    assert report["validation"][0]["status"] == "Verified"
    model.structured_findings.assert_called_once_with("print(missing)", str(path))


def test_review_stays_data_even_with_exact_approval(monkeypatch):
    source = SOURCE + "print('extra statement')\n"
    monkeypatch.setattr(validation_runner, "docker", Mock(side_effect=AssertionError))
    result = validate(
        source,
        "a.py",
        json.dumps([DIVISION]),
        approval=hashlib.sha256(source.encode()).hexdigest(),
        image=IMAGE,
    )
    assert result["validation"][0]["status"] == "Inconclusive"


def test_real_static_false_positive():
    result = validate(
        "missing = 1\nprint(missing)", "a.py", json.dumps([NAME | {"line": 2}])
    )
    assert result["validation"][0]["status"] == "Not reproduced"
    assert result["methods"]["ruff"]["exit"] == 0


def test_bad_tool_output_is_not_a_clean_check(monkeypatch):
    monkeypatch.setattr(
        subprocess,
        "run",
        Mock(
            return_value=SimpleNamespace(returncode=0, stdout=b"not JSON", stderr=b"")
        ),
    )
    report = validate("print(missing)", "a.py", json.dumps([NAME]))
    assert report["validation"][0]["status"] == "Validation failed"
    assert report["methods"]["ruff"]["stdout"] == "not JSON"


def test_cleanup_failure_disqualifies_evidence(monkeypatch):
    def ok(text):
        return SimpleNamespace(returncode=0, stdout=text.encode(), stderr=b"")

    monkeypatch.setattr(
        validation_runner,
        "docker",
        Mock(
            side_effect=[
                ok(CID),
                ok("OBSERVED_ZERO_DIVISION"),
                ok("0"),
                OSError("cleanup failed"),
            ]
        ),
    )
    report = validate(
        SOURCE,
        "a.py",
        json.dumps([DIVISION | {"symbol": "x"}]),
        approval=DIGEST,
        image=IMAGE,
    )
    assert report["validation"][0]["status"] == "Validation failed"
    assert report["methods"]["pytest"]["cleanup_error"] == "cleanup failed"
