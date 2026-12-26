"""One approved, bounded pytest scenario in a disposable local container."""

import hashlib
import re
import subprocess
from enum import StrEnum


class Status(StrEnum):
    SUSPECTED = "Suspected"
    VERIFIED = "Verified"
    MISSED = "Not reproduced"
    UNCLEAR = "Inconclusive"
    FAILED = "Validation failed"


# The test and the invocation are trusted literals. There is no model test slot.
TEST = """
from subject import buggy_function

def test_division():
    try:
        buggy_function(10)
    except ZeroDivisionError:
        print("OBSERVED_ZERO_DIVISION")
    else:
        print("OBSERVED_NORMAL_RETURN")
"""
HARNESS = f"""
import pathlib, sys, pytest
pathlib.Path("subject.py").write_bytes(sys.stdin.buffer.read())
pathlib.Path("test_case.py").write_text({TEST!r})
sys.path.insert(0, "/tmp")
raise SystemExit(pytest.main(["-p", "no:cacheprovider", "-q", "-s", "test_case.py"]))
"""
DOCKER = ["docker", "--host", "unix:///var/run/docker.sock"]


def docker(args, *, data=b"", timeout=10):
    return subprocess.run(
        DOCKER + args,
        input=data,
        capture_output=True,
        timeout=timeout,
        cwd="/",
        env={"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/nonexistent"},
    )


def run_scenario(source: str, image: str, approval: str) -> dict:
    if approval != hashlib.sha256(source.encode()).hexdigest():
        return dict(status=Status.UNCLEAR, reason="Approval digest mismatch")
    if not re.fullmatch(
        r"def buggy_function\(x\):\n    return x / [0-9](?:  #[ -~]*)?\n?", source
    ):
        return dict(status=Status.UNCLEAR, reason="Unsupported scenario")
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", image or ""):
        return dict(status=Status.FAILED, reason="Require a trusted local image ID")
    create = [
        "create",
        "--pull=never",
        "--interactive",
        "--network=none",
        "--read-only",
        "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=16m,mode=1777",
        "--workdir=/tmp",
        "--user=65534:65534",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--cpus=0.5",
        "--memory=256m",
        "--memory-swap=256m",
        "--pids-limit=32",
        "--env=PYTEST_DISABLE_PLUGIN_AUTOLOAD=1",
        "--entrypoint=python",
        image,
        "-I",
        "-B",
        "-c",
        HARNESS,
    ]
    record = dict(status=Status.FAILED, commands=[])
    container = None

    def call(args, data=b"", timeout=10):
        entry = {"argv": DOCKER + args, "timeout_seconds": timeout}
        record["commands"].append(entry)
        try:
            result = docker(args, data=data, timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            entry.update(
                timed_out=True,
                stdout=(exc.stdout or b"").decode(errors="replace"),
                stderr=(exc.stderr or b"").decode(errors="replace"),
            )
            raise
        entry.update(
            exit=result.returncode,
            stdout=result.stdout.decode(errors="replace"),
            stderr=result.stderr.decode(errors="replace"),
        )
        if result.returncode:
            raise RuntimeError("Container command failed")
        return entry["stdout"].strip()

    try:
        container_id = call(create)
        if not re.fullmatch("[a-f0-9]{64}", container_id):
            raise RuntimeError("Invalid container ID")
        container = container_id
        output = call(
            ["start", "--attach", "--interactive", container], source.encode(), 15
        )
        if call(["inspect", "--format", "{{.State.ExitCode}}", container]) != "0":
            raise RuntimeError("Pytest failed")
        markers = [line for line in output.splitlines() if line.startswith("OBSERVED_")]
        if markers == ["OBSERVED_ZERO_DIVISION"]:
            record["status"] = Status.VERIFIED
        elif markers == ["OBSERVED_NORMAL_RETURN"]:
            record["status"] = Status.MISSED
        else:
            record["status"] = Status.UNCLEAR
    except (OSError, subprocess.TimeoutExpired, RuntimeError) as error:
        record["error"] = str(error)
    finally:
        if container:
            try:
                call(["rm", "--force", "--volumes", container])
            except (OSError, subprocess.TimeoutExpired, RuntimeError) as error:
                record.update(status=Status.FAILED, cleanup_error=str(error))
    return record
