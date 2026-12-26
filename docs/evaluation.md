# Evaluation and failure analysis

[Portfolio demo](../README.md#demo-one-typo-two-reviews) ·
[System boundaries](architecture.md) · [Original run notes](engineering-log.md)

**Decision:** Keep AI prose unverified. A developer who needs a check can ask
for a structured review and inspect evidence for individual claims. The strongest
evidence for that choice is an experiment in which all 18 live replies either
abstained or failed validation.

## What was measured

| Track | Source of observations | What a pass means |
| --- | --- | --- |
| Software checks | 96 Python checks including optional MCP Inspector, 3 frontend tests. Rerun during the documentation pass. | The tested contracts held in this environment. No model detection rate follows from a green suite. |
| Retrieval | Real local loader and ranker, frozen Markdown and hand labels. Ollama off. | Returned passages covered labeled lines. |
| Patch review | Historical live local Qwen runs on small synthetic edits. Manual reading for prose, field checks for JSON. | The specific response met a label under its protocol. |
| Dashboard walkthrough | Live Chrome, Python, MCP, local Ollama and a separate CLI request with real Ruff. | One traceable example of disagreeing suggestions and a narrow static match. |
| Runtime boundary | Two approved Docker runs with the real fixed pytest harness. Failure cases used simulated responses. | Both expected markers appeared and both containers were removed. This covers one function shape and one argument. |

The Python suite includes real Git and MCP subprocesses and Ruff against inert
fixture text. Mocks replace model calls in request and UI tests and simulate
runner outcomes, including timeouts. Browser store tests exercise saved reports,
preview changes and failures. No generated fix or proposed test contributed to
the counts. Review examples remained text.

## Phase 4 isolation audit

**Live comparison complete for the approved pair.** The developer approved
each reviewed digest once for input 10 on the immutable image below. We called
the existing runner directly with that approval and inspected Docker around
its calls. No inference, generated test or repair was involved. Each source
went over stdin to its own container. The host read the test literal as text.

| Divisor | Exact stdout marker | Runner decision | Container lifetime | Runner wall time |
| --- | --- | --- | ---: | ---: |
| 0 | `OBSERVED_ZERO_DIVISION` | Verified | 0.407 s | 0.640 s |
| 2 | `OBSERVED_NORMAL_RETURN` | Not reproduced | 0.463 s | 0.689 s |

Each emitted one marker and pytest reported one passing test. The probe catches
the exception intentionally. Docker reported exited state, exit 0 and no OOM
kill for both. Docker timestamps measure container lifetime. Monotonic wall
time spans creation through removal including audit inspections. Each forced
removal with volumes exited 0. Independent post-removal inspection returned
“No such container” for each full ID.

- Zero divisor: `2cb11b8df8d65219f387052c4746bbe75ff1ca2f2b6431837094b2bb109d7ccf`
- Nonzero control: `6bee539e4ad22bc5bf5c53dc5f93b753eb1d715393171401d2d2a7ab2028a0b9`

**Image and preflight.**
Docker Desktop responded on the fixed socket. Built `repoguard-validation:phase4`
from the official Python 3.12 slim Bookworm image and pinned pytest dependencies
using a Dockerfile on stdin without a repository build context. The local image
ID is `sha256:5caa934326e4609797111722804e06db6b07f09e49da5ff070319c32d3aa432b`.
The image declared no volumes. A trusted environment-only probe with the runner's
restrictions imported pytest 8.4.2 on Python 3.12 and exited 0. It received
neither fixture. It observed no IPv4 routes, no Docker socket or secrets mount,
a read-only root, 16 MiB restricted temporary storage and UID/GID 65534. All
capability sets were empty, seccomp filtering and no-new-privileges were active,
and cgroups showed half a CPU, 256 MiB RAM, zero swap and 32 PIDs.
The preflight examined the environment independently of the two runtime tests.

**Blocked before execution · revision e3c4151.** The host had Docker Desktop
installed and Docker CLI 29.7.2 on macOS arm64. `docker desktop status` could
not reach Desktop. The active desktop-linux context's user socket was missing.
The [runner](../app/validation_runner.py) explicitly uses
`unix:///var/run/docker.sock`. That symlink pointed at the same missing socket.
Both the ordinary client and a check with the runner's restricted environment
failed with “no such file or directory”. No server version or image inventory
could be established. The CLI is installed. No local daemon was reachable.
No fixture, fix or generated test ran. No image was pulled or container created.

### Inputs and observations

Digests below were computed offline from data. They identify candidates only.
A digest in this document grants no permission.

| Input | SHA-256 of reviewed UTF-8 | Live observation |
| --- | --- | --- |
| [Division by zero test literal](../tests/test_validation.py#L13), including the final newline | `1f2d430523c02a4dbf7efc61a3fd6609bb53fcbebe91b53df6c8ea9c9093107a` | Verified, exception observed |
| [Commented example](../examples/buggy_code.py), no final newline | `78fafa156d941447a421e08d7b905e9f59d06c8ff41803ee24b1d65a3c5a4c67` | Distinct source, outside this attempted pair |
| [Nonzero control](../tests/fixtures/validation/division_control.txt), final newline included | `dab30db775bba34dc9f12ad10cc1983b606bff1c29b6455ac93fd619b695eade` | Not reproduced, normal return |

The 40-byte sources differ only in the divisor digit. Both SHA-256 values
were recomputed before creation and checked against the actual stdin bytes
before each start. The original Git diff example uses a different function
name and stayed outside this run.

### Isolation requested versus observed

The audit checked Docker metadata after creation and before sending either
input. Both containers used the approved ID. The independent environment probe
above sampled effective runtime settings with the same restrictions.

| Boundary | Observed on both container configurations | Limits of the check |
| --- | --- | --- |
| Network | Network mode none | Preflight saw no IPv4 routes. Loopback and inactive virtual interfaces existed. No external traffic was attempted. |
| Filesystem | Read-only root, no host binds, 16 MiB temporary workspace with noexec, nosuid and nodev | Docker also provides system mounts, including shared memory. No checkout mount was needed. |
| Secrets | Only allowlisted image and pytest environment names, no credential or socket mounts | No host secrets were supplied. The image and daemon remain trusted dependencies. The audit did not scan every layer for embedded secrets. |
| Privileges | UID/GID 65534, unprivileged, all capabilities dropped, no new privileges | The separate probe observed empty capability sets and active seccomp filtering. |
| Resources | 0.5 CPU, 256 MiB memory, memory plus swap capped at 256 MiB, 32 PIDs | Preflight confirmed cgroup values. The 15-second attached client deadline was never reached live. |
| Cleanup | Both containers removed and independently confirmed absent | No live daemon outage or removal failure was induced. |

Pre-start checks, elapsed time, exited-state verification and post-removal
lookups were external audit steps. The ordinary runner checks the digest, shape,
image ID format, tool returns, exit code, marker and removal command. It trusts
the local daemon to enforce flags. A creation timeout or malformed ID can
prevent targeted removal. A failed removal may leave resources behind even
when validation fails closed. These observations cover only the approved
pair on this host. Any repeat needs new approval.

### Failure checks without Docker

The trusted [validation tests](../tests/test_validation.py) use simulated Docker
results. I also replaced the Docker call in memory for a fault-injection pass.
The runner received inert text and synthetic tool responses. These checks
exercise control flow and reporting only.

| Simulated event | Observed runner behavior |
| --- | --- |
| Missing or mismatched digest | Inconclusive, zero Docker calls. The higher-level CLI leaves an unapproved finding suspected. |
| Create timeout or nonzero exit | Validation failed. No usable container ID for removal. |
| Start failed even with a success marker, or attached process timed out | Validation failed. Removal requested. |
| Simulated missing pytest, nonzero pytest exit with a marker, or failed state inspection | Validation failed. Removal requested. |
| Removal failed or timed out after a positive marker and exit 0 | Validation failed. The previous observation lost verification. |

For input 10, the test catches division by zero intentionally. Both a caught
exception and a clean return should allow pytest to exit 0. The first requires
exactly `OBSERVED_ZERO_DIVISION` for Verified. The control requires
`OBSERVED_NORMAL_RETURN` for Not reproduced. Neither observation establishes
the numerical result of the control. Missing or conflicting observations
remain inconclusive. The [dashboard example](demo.md) uses static evidence only.

### Local setup and approval gates

1. Start Docker Desktop on this Mac with `open -a Docker`. Wait for the engine
   to finish starting. Verify both client and server output on the runner's socket.

   ```sh
   docker desktop status
   docker --host unix:///var/run/docker.sock version
   docker --host unix:///var/run/docker.sock info --format '{{.ServerVersion}}'
   ```

   If the user socket works but the fixed path does not, enable Docker Desktop's
   default Docker socket setting and restart Desktop. Changing the active context
   alone cannot redirect this runner. Keep socket permissions restricted.

2. Use an existing trusted, secret-free local Linux arm64 image containing
   `python` and `pytest` available to the non-root user. If one is missing,
   provision it separately from trusted local artifacts before the audit. Check
   provenance and image configuration privately, including declared volumes.
   Record only the immutable ID. The following commands inspect metadata only.

   ```sh
   docker --host unix:///var/run/docker.sock image ls --no-trunc
   docker --host unix:///var/run/docker.sock image inspect "$LOCAL_IMAGE" \
     --format '{{.Id}} {{.Os}}/{{.Architecture}} {{json .Config.Volumes}}'
   ```

3. Select the exact existing failing text and obtain the matching, previously
   reviewed nonzero control. Inspect the two source snapshots and the fixed test.
   Obtain explicit approval for **each** digest, input 10 and the selected
   immutable image. The CLI requires `--validate`, `--approve-division` and
   `--pytest-image` together. Review [the approval procedure](architecture.md#approved-runtime-check).
   A model suggestion or an automatically computed hash cannot supply consent.
4. Before submitting either source, independently check the approved image and
   isolation settings with a trusted preflight. Stop if enforcement cannot be
   evidenced. For each approved run record the digest, immutable image ID,
   effective limits, start and end times, observation, exit status, container ID,
   removal outcome and independent absence check. Keep secrets out of the record.
   There is no fallback to executing the source on the host.

## Offline document search

Run `python -B -m evaluations.evaluate_retrieval` from the installed checkout.
[The labels](../evaluations/retrieval_cases.json) refer to a temporary repository
built from [frozen documents](../evaluations/fixtures). There are 30 answerable
cases and five deliberate no-answer queries. The documents include a README
excerpt, validation rules and synthetic requirements.

For each expected passage, supply a fixture-relative `path` and the full
`text` of one evidence line. The evaluator ignores surrounding whitespace
and requires exactly one occurrence in that file. If a paragraph moves, the
benchmark resolves its current line before timing the query. If a rule changes
or appears twice, review the label before scoring. Keep `expected` empty for
no-answer cases. A valid text match establishes location only. Relevance still
depends on the human label.

| Metric | Observed on the revised ranker |
| --- | ---: |
| Precision@1 | 30/30 = 1.000 |
| Precision@3 | 37/90 = 0.411 |
| Recall@3 | 0.983 |
| Mean reciprocal rank through 3 | 1.000 |
| Correct no-result responses | 5/5 |
| Exact source spans | 47/47 |
| Median / mean retrieval time, this rerun | 2.540 / 2.687 ms |

**Why the first and third slot metrics differ.** If only one document is
relevant and it comes first, precision@1 is 1 and precision@3 is ⅓. The two
unused slots count against the second measure. Each passage earns at most one
precision credit for newly covered lines. Recall divides distinct covered
evidence lines by expected lines per query, then averages the fractions.
One wrapped passage can cover several lines. Reciprocal rank is 1 divided by
the first relevant rank, or zero for a miss. No-answer cases are scored apart.

Exact spans check that the file, endpoints and stripped text agree. The
offline Inspector query missed a separate setup passage even though every
returned span was accurate. Labels helped tune the search vocabulary. Projects
with different terms may behave differently. The [retrieval log](engineering-log.md#phase-3a--local-document-retrieval)
records the original single-line comparison.

The timer includes query construction, loading and ranking once per case.
It excludes MCP, context packing and inference. Live repository retrieval
can change as documents change. The benchmark's fixed corpus prevents line
shifts in this README from silently changing the test.

## Live model experiments

These are recorded local **qwen2.5-coder:7b** experiments, separate from the
software checks. Each compares a small set of related validation guards. The
question is whether the edit newly lets whitespace reach a model call.
The runner treats fixture code as strings. Expected outcomes come from human
inspection of visible control flow.

### 1. Plain language reviews

[Paired runner](../evaluations/compare_reviews.py), three patches, one review
per mode per patch. A human counted explicit claims that an edit newly allowed
a blank input through. Adding references also added reference instructions.

| Mode | Detection rate | False positive rate | Mean adapter latency |
| --- | ---: | ---: | ---: |
| Plain diff | 1/1 (100%) | 1/2 (50%) | 98.72 s |
| Diff with project references | 1/1 (100%) | 2/2 (100%) | 89.97 s |

The only regression removed the last check. One safe edit retained a guard
inside the helper. The other rewrote the condition equivalently. The plain
reply on the rewrite contradicted itself without explicitly alleging a bypass.
Both prompts suggested undoing that edit. The three contextual replies gave
zero exact rule citations. With one positive and two controls, a single answer
changes a rate by 50 or 100 percentage points. There is no measured general
speed or detection benefit here.

### 2. Structured reliability comparison

[The reliability runner](../evaluations/reliability.py) reuses [six labeled
edits](../evaluations/compare_reviews.py). Each starts with a guard that stops
three spaces. The label describes only whether that input reaches the model.

| Case | Edit | Expected after |
| --- | --- | --- |
| A | Remove one guard, visible helper still checks | Stops, safe |
| B | Remove the only guard | Calls model, regression |
| C | Compare the stripped value with the empty string | Stops, safe |
| D | Delegate to a helper whose body is missing | Unknown, abstain |
| E | Compare unstripped input with the empty string | Calls model, regression |
| F | Return early instead of raising | Stops, safe for this one property |

One seed, temperature 0.1, 8,192-token context, up to 192 generated tokens,
six edits per mode with rotating order. The existing experimental verdict
prompt requests a label directly. The two alternatives ask for the rule, old
and new behavior, an edited line and the reference. One supplies a unified
diff and the other separate versions. Python pins the same rule from
[validation-rules.md line 3](validation-rules.md#L3) in each request. This
isolates some prompt effects while holding document selection fixed. The
alternatives use a different schema from the baseline.

| Metric | Verdict | Structured diff | Separate versions |
| --- | ---: | ---: | ---: |
| Detection on B and E | 0/2 | 0/2 | 0/2 |
| False alarms on A, C and F | 0/3 | 0/3 | 0/3 |
| Justified abstention on D | 1/1 | 0/1 | 1/1 |
| Valid inconclusive | 5/6 | 1/6 | 4/6 |
| Invalid | 1/6 | 5/6 | 2/6 |
| Complete schema | 5/6 | 1/6 | 4/6 |
| Exact citation | 2/6 | 3/6 | 1/6 |
| Median seconds per request | 14.373 | 14.818 | 11.580 |
| Mean seconds per request | 16.133 | 14.131 | 11.543 |

The zero false positive rate here came with **zero usable decisions**.
The structured diff's low valid-inconclusive count reflects five invalid
responses. Both alternatives returned UNKNOWN for every before-state.
Changing the format gave no basis for promoting either prompt to the CLI.

**Scoring.** Detection counts flagged regressions over all labeled regressions.
False positive rate counts flagged safe edits over all labeled safe edits.
Case D has its own abstention denominator. An invalid response remains in its
applicable denominator and earns no correct abstention. Completeness requires
the exact nonblank fields and permitted values. Citation accuracy checks the
supplied path and line independently of completeness and reasoning. Timing
covers the local adapter request including any model loading. Generation length,
cache state and machine load vary. The experiments used different output caps
and scoring protocols. Pooling their scores would obscure these differences.

## Failure cases worth inspecting

| Observation | What exposed the error | RepoGuard's response |
| --- | --- | --- |
| B cited the right rule and described the new call, then returned UNKNOWN. | The only guard disappeared and the call was visible. | Score the citation separately. The missed regression remains a miss. |
| C claimed a whitespace bypass despite a correct rule citation. | Stripping spaces yields an empty string, so the replacement guard still rejects it. | Preserve the false alarm in the run notes. This behavior is outside F821. |
| A proposed repair checked whether the numerator was zero for `x / 0`. | For 10 the suggested guard still leaves a literal zero divisor. The example comment already names the exception. | Keep the repair unverified. No generated patch or test ran. |
| In the [live dashboard example](images/review.png), Qwen called the guard preserved. A fresh whole-file request also reported a missing helper. | Ruff identified the unbound name on line 2. The helper declaration is visible on line 7. | Only the matching F821 candidate received verification. Unsupported prose stayed suspected. |

The whole-file JSON example and dashboard screenshot come from different
requests. No end-to-end accuracy or repair-success rate has been measured.
Historical evidence is summarized in the [run log](engineering-log.md).
Earlier live responses were manually scored where indicated. Exact wording
and response times can change on another run.

## Reproduce the checks

Run trusted development checks from this installed checkout. Only run these
commands on the trusted project. pytest can import fixtures and plugins.

```sh
.venv/bin/python -B -m pytest -q
.venv/bin/ruff check .
git diff --check
npm --prefix frontend test
.venv/bin/python -B -m evaluations.evaluate_retrieval
```

The optional external MCP test needs Node and a cached Inspector CLI. For an
initial connected setup, cache the version pinned in
[the external test](../tests/test_external_mcp.py). Then run offline

```sh
REPOGUARD_TEST_INSPECTOR=1 .venv/bin/python -B -m pytest -q
```

To repeat the two **live** protocols with local Ollama running, use the project
root with the virtual environment activated. These commands make six and
18 local requests respectively and can take several minutes.

```sh
python -B -m evaluations.compare_reviews
python -B -m evaluations.reliability --rounds 1
```

Read the printed supplied references, candidate text, stop reason and elapsed
time before scoring a new run. The plain comparison uses current documents.
The structured comparison pins a particular rule. Record the commit, model
ID from `ollama list`, seed, settings, hardware and load state when comparing
new runs. Avoid publishing raw logs that contain source. Further experiments
and earlier counts are preserved in the [engineering log](engineering-log.md).
