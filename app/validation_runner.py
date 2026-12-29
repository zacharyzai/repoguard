"""One approved, bounded pytest scenario in a disposable local container."""

import hashlib
import os
import re
import secrets
import subprocess
import tempfile
import time
from enum import StrEnum


class Status(StrEnum):
    SUSPECTED = "Suspected"
    VERIFIED = "Verified"
    MISSED = "Not reproduced"
    UNCLEAR = "Inconclusive"
    FAILED = "Validation failed"


SCENARIO = "division-by-zero-v1"
RUN_LABEL = "com.repoguard.validation.run"

# Trusted literals: no model-written test or invocation enters this runner.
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
    digest = hashlib.sha256(source.encode()).hexdigest()
    record = {
        "status": Status.FAILED,
        "scenario": SCENARIO,
        "behavior": "buggy_function(10) raises ZeroDivisionError",
        "source_sha256": digest,
        "image_id": image,
        "observation": None,
        "environment": {
            "network": "none",
            "root_filesystem": "read-only",
            "user": "65534:65534",
            "privileges": "all capabilities dropped; no-new-privileges",
            "limits": "0.5 CPU, 256 MiB memory, 32 PIDs, 15 s client timeout",
        },
        "cleanup_succeeded": False,
        "audit": [],
        "commands": [],
    }

    def note(phase, action, outcome, **details):
        record["audit"].append(
            {"phase": phase, "action": action, "outcome": outcome, **details}
        )

    if approval != digest:
        record.update(status=Status.UNCLEAR, reason="Approval digest mismatch")
        note("preflight", "source approval", "rejected")
        return record
    if not re.fullmatch(
        r"def buggy_function\(x\):\n    return x / [0-9](?:  #[ -~]*)?\n?", source
    ):
        record.update(status=Status.UNCLEAR, reason="Unsupported scenario")
        note("preflight", "source shape", "rejected")
        return record
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", image or ""):
        record.update(reason="Require a trusted local image ID")
        note("preflight", "image identity", "rejected")
        return record

    note("preflight", "source approval and shape", "accepted", sha256=digest)
    token = secrets.token_hex(12)
    name = f"repoguard-validation-{token}"
    record["run_token"] = token
    create = [
        "create",
        "--name=" + name,
        "--label=" + RUN_LABEL + "=" + token,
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
    container = None
    creation_attempted = False

    def call(phase, action, args, data=b"", timeout=10, allowed=(0,)):
        entry = {
            "phase": phase,
            "action": action,
            "argv": DOCKER + args,
            "timeout_seconds": timeout,
        }
        record["commands"].append(entry)
        record["audit"].append(entry)
        started = time.monotonic()
        try:
            result = docker(args, data=data, timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            entry.update(
                outcome="timeout",
                stdout=(exc.stdout or b"").decode(errors="replace"),
                stderr=(exc.stderr or b"").decode(errors="replace"),
            )
            raise RuntimeError(f"{action} timed out") from exc
        except OSError as exc:
            entry.update(outcome="start failed", error="Docker unavailable")
            raise RuntimeError(f"{action} could not start") from exc
        except (KeyboardInterrupt, SystemExit):
            entry.update(outcome="interrupted")
            raise
        finally:
            entry["seconds"] = time.monotonic() - started
        entry.update(
            exit=result.returncode,
            stdout=result.stdout.decode(errors="replace"),
            stderr=result.stderr.decode(errors="replace"),
            outcome="completed" if result.returncode in allowed else "failed",
        )
        if result.returncode not in allowed:
            raise RuntimeError(f"{action} failed (exit {result.returncode})")
        return entry["stdout"].strip(), result.returncode

    def owned_id(phase, target):
        identity, _ = call(
            phase,
            "check container ownership",
            [
                "container",
                "inspect",
                "--format",
                '{{.Id}} {{.Name}} {{.Image}} {{index .Config.Labels "'
                + RUN_LABEL
                + '"}}',
                target,
            ],
        )
        parts = identity.split()
        if (
            len(parts) != 4
            or not re.fullmatch("[a-f0-9]{64}", parts[0])
            or parts[1:] != ["/" + name, image, token]
            or (target != name and parts[0] != target)
        ):
            raise RuntimeError("Container ownership mismatch")
        return parts[0]

    receipt = None
    phase = "preflight"
    try:
        actual_image, _ = call(
            "preflight",
            "inspect immutable image",
            ["image", "inspect", "--format", "{{.Id}}", image],
        )
        if actual_image != image:
            raise RuntimeError("Local image identity does not match approval")
        note("preflight", "immutable image identity", "accepted", image_id=image)

        try:
            with tempfile.NamedTemporaryFile(
                mode="w", prefix="repoguard-validation-", delete=False
            ) as receipt:
                receipt.write(f"{name} {image} {digest}\n")
                record["recovery_file"] = receipt.name
        except OSError as exc:
            raise RuntimeError("Cannot save recovery record") from exc
        phase = "execution"
        creation_attempted = True
        container_id, _ = call("execution", "create container", create)
        if not re.fullmatch(r"[a-f0-9]{64}", container_id):
            raise RuntimeError("Container creation returned a missing or invalid ID")
        container = owned_id(phase, container_id)
        output, _ = call(
            "execution",
            "start attached container",
            ["start", "--attach", "--interactive", container],
            source.encode(),
            15,
        )
        phase = "observation"
        exit_code, _ = call(
            "observation",
            "inspect process exit",
            [
                "container",
                "inspect",
                "--format",
                "{{.State.Status}} {{.State.ExitCode}} {{.State.OOMKilled}}",
                container,
            ],
        )
        record["observation"] = {"state": exit_code}
        if exit_code != "exited 0 false":
            raise RuntimeError("Trusted harness failed")
        markers = [line for line in output.splitlines() if line.startswith("OBSERVED_")]
        record["observation"].update(markers=markers, process_exit=0)
        if markers == ["OBSERVED_ZERO_DIVISION"]:
            record["status"] = Status.VERIFIED
            note("observation", "interpret fixed marker", "exception observed")
        elif markers == ["OBSERVED_NORMAL_RETURN"]:
            record["status"] = Status.MISSED
            note("observation", "interpret fixed marker", "normal return observed")
        else:
            record.update(
                status=Status.UNCLEAR,
                reason="Missing or conflicting observation markers",
            )
            note("observation", "interpret fixed marker", "ambiguous", markers=markers)
    except RuntimeError as error:
        record["error"] = str(error)
        note(phase, "run trusted scenario", "failed", error=str(error))
    finally:
        if creation_attempted:
            try:
                # A lost create response can leave a real container behind.
                target = owned_id("cleanup", container or name)
                call(
                    "cleanup",
                    "remove exact container",
                    ["rm", "--force", "--volumes", target],
                )
                remaining, _ = call(
                    "cleanup",
                    "confirm container absent",
                    [
                        "container",
                        "ls",
                        "--all",
                        "--quiet",
                        "--no-trunc",
                        "--filter=id=" + target,
                    ],
                )
                if remaining:
                    raise RuntimeError("Container still exists after removal")
                record["cleanup_succeeded"] = True
                note("cleanup", "remove and confirm exact container", "succeeded")
            except RuntimeError as error:
                record["cleanup_error"] = str(error)
                note("cleanup", "confirm removal", "failed", error=str(error))
        else:
            record["cleanup_succeeded"] = True
            note("cleanup", "container cleanup", "not required")
        if receipt and record["cleanup_succeeded"]:
            try:
                os.unlink(receipt.name)
            except OSError:
                record["cleanup_succeeded"] = False
                record["cleanup_error"] = "Recovery file removal failed"
        if not record["cleanup_succeeded"]:
            record["status"] = Status.FAILED
            record.setdefault("cleanup_error", "Cleanup could not be established")
        elif "error" in record:
            record["status"] = Status.FAILED
    return record
