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

## Paired change benchmark

**When does a second reviewer help?** A developer replaces subtraction with
addition in a discount calculation. The patch still uses valid Python names.
Ruff was quiet, while local Qwen identified the incorrect computation on
line 3. In the safe companion, the developer adds a negative discount instead.
Qwen's reply for that patch failed the output contract. Silence would hide the
difference between recognizing a safe edit and failing to give a usable answer.

[Labeled pairs](../evaluations/change_cases.json) ·
[Runner and scoring](../evaluations/benchmark_changes.py) ·
[Recorded case results](../evaluations/change_run.jsonl) ·
[Independent scoring tests](../tests/test_change_benchmark.py)

### Live observations

One local run used 32 synthetic edits across 16 starting files. Each starting
file has one buggy and one safe variant. Labels and reasons were written
before inference by the assistant implementing the benchmark. They have not
had independent human adjudication. Each of eight categories contributes
two positive and two negative examples.

| Reviewer | Exact detections / 16 bugs | False alarms / 16 safe edits | Explicit unknown / 32 | Invalid / 32 | Median / mean seconds per edit |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ruff | 8/16 (50%) | 1/16 (6.25%) | n/a | 0/32 | 0.0369 / 0.0382 |
| Qwen | 5/16 (31.25%) | 3/16 (18.75%) | 0/32 | 17/32 | 3.2028 / 3.5705 |
| Both, either can flag | 11/16 (68.75%) | 3/16 (18.75%) | 0/32 | 15/32 | 3.2368 / 3.6087 |

**The model correctly classified zero safe controls.** It produced three alerts
and 13 invalid replies on the 16 controls. The false alarm rate alone obscures
those 13 unusable answers. On buggy edits Qwen raised 12 valid alerts. Five
matched the defect and line, seven missed the category or location and four
responses were invalid. A model reply on the dictionary-default example
identified the issue but cited the mutation on line 2 instead of the default
on line 1. The strict score gives that reply no credit.

Ruff and Qwen both matched the two optimization-sensitive assertion regressions.
Qwen alone matched the discount, upper-bound and empty-average regressions.
Combining the two reports added three exact matches over Ruff alone, two extra
false alarms and 15 unusable cases. The combined result still missed five
regressions. Both missed the literal zero divisor. The prior approved division
probe exercised a different fixture and supplied no benchmark evidence.

One control deliberately keeps an explicit check for nonpositive integers and
adds a redundant assertion. Under optimization the assertion disappears and
the check remains. Both reviewers flagged the edit. Ruff's S101 accurately
identifies an assertion. Calling it an introduced behavioral defect would be a
false alarm under the stated label. Qwen also flagged equivalent rewrites of
the blank-string and balance checks. Inspect the paired cases before relying
on the totals.

### Protocol and scoring

1. Python constructs each saved file in memory by replacing the indicated
   line in the original text. Seed 42 shuffles the order. None of these snippets
   are imported, run, evaluated as Python expressions or used as pytest tests.
2. The production static comparison lints both texts with isolated Ruff F, B and S
   rules and subtracts pre-existing diagnostics. F821 maps to undefined name,
   B006 to shared default, B023 to late binding and S101 to assertion guard.
   Other diagnostics can trigger a false alarm. An empty result means quiet.
3. The Ollama adapter sends one anonymous unified patch per edit to the
   loopback service. Qwen gets the same category vocabulary on every request.
   Labels, case IDs, reasons and tool output stay out of the prompt. No reference
   documents are supplied. This tests an experimental single-defect JSON prompt
   rather than trying to score arbitrary CLI prose. Model decisions remain
   unverified. No model adjudicator, retries or post-run relabeling were used.
4. The combined score takes the union of those same two outputs for each edit.
   One matching alert suffices even if another is wrong. Duplicates count once
   per edit. A Ruff alert survives an invalid model answer. This explains the
   difference between 17 invalid model responses and 15 invalid combined results.
   The combined arm reuses the two independent measurements. It has no third
   inference pass or special rule for resolving disagreements.
5. Detection requires the expected category **and** the one-based current-file
   line. Any alert on a labeled safe edit counts as one false alarm. Incorrect
   alerts on buggy edits miss the target and do not enter the safe denominator.
   A valid `unknown` requires line 0, as does `safe`. Malformed JSON, duplicate
   fields, extra keys and inconsistent locations are invalid. Invalid, unknown
   and unavailable results stay in their denominators. All 32 calls ended
   normally and the run recorded zero service or tool errors.

**Latency and scope.** Local macOS arm64, Ruff 0.17.8, Ollama 0.40.26,
`qwen2.5-coder:7b`, temperature 0.1, context 8,192, seed 42, 96-token output
cap. Wall timing includes both Ruff invocations per edit, and the model adapter
request including any loading. Combined time sums the two durations per edit
before computing the median. It excludes Git, MCP, display and benchmark scoring.
The first model call took 12.88 s. The run made 32 requests, once per patch.

These are paired development examples, with similar patterns, explicit
requirements and a taxonomy chosen for the cases. Matching fields cannot
prove an explanation. The compact prompt permits only one alert, whereas Ruff
can return several. The stored results omit raw replies, so malformed outputs
can be counted but their individual formatting mistakes cannot be reconstructed.
This run provides no general accuracy estimate or threshold for automatic blocking.

### Reproduce the comparison

Run from a trusted checkout with the installed virtual environment. The first
command checks the archived scores against the corpus hash and case records.
The second uses real Ruff locally without requesting inference. The last
requires the local model to be installed and Ollama to be running. Redirect
to a fresh filename to preserve the original results.

```sh
.venv/bin/python -B -m pytest -q tests/test_change_benchmark.py -k saved_run
.venv/bin/python -B -m evaluations.benchmark_changes
.venv/bin/python -B -m evaluations.benchmark_changes --live > /tmp/repoguard-comparison.jsonl
```

The first JSON line records the corpus digest, tag and seed. The next 32
contain bounded classifications, rule codes and times. The final lines hold
the aggregate counts. Service failures are recorded separately. Check this
field before reporting any comparison. Unit tests use fake model replies to
check the adapter, scoring and errors. The table above uses live calls only.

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

## Staged warnings

Run `.venv/bin/python -B -m evaluations.evaluate_staged` with Ruff 0.17.8.
Before screening, the advisory policy required zero alarms across 16 reused
safe edits and 60 fresh controls, exactly the labeled name and staged line on
each of 12 F821 edits, and zero failed comparisons. Real Ruff met these
conditions (0/76, 12/12, zero failures). Median comparison time was 25.5 ms
per pair excluding Git discovery. The fixtures stayed text throughout.

These hand-written development cases measure one specific undefined-name
warning. They cannot estimate production false alarms, general bug coverage
or model accuracy. A new use of an already undefined symbol can be missed.
The earlier combined review raised three false alarms on 16 controls with
13 unusable control responses. It remains outside the hook.

### Phase 4 runner recovery simulations

Mock Docker responses exercise lost create replies, malformed IDs, ownership
mismatch, interrupted or timed-out attachment, startup and inspection failures,
conflicting markers and removal or confirmation failures. A simulated exception
marker survives in observation evidence when removal fails and the verdict
becomes Validation failed. Earlier live measurements apply to the original pair.

## Phase 4 paired review pilot

A developer changes the parcel limit from `weight <= 20` to `weight < 20`.
Python retrieves the parcel rule once and supplies the same reference to
both reviewers. At 20 kilos the old check accepts the parcel and the new
check rejects it. The prewritten target requires both boundary and line 2.
Even an exact prediction remains a model suspicion.

A uses the existing change benchmark prompt and schema with the retrieved
reference appended by the adapter's message builder. B first describes the
patch without the rule, then receives the original patch, the description as
untrusted text and the same reference. Its judgment requests evidence and
a citation. This comparison measures the whole workflow. Added instructions,
response fields and generation budgets also affect the outcome.

The 12 synthetic cases were labeled before inference by the experiment
author independently of model predictions. They have no second human
adjudication. Assume ordinary integer counts and weights, Boolean access
flags and pure helpers. Five regression/control pairs share rules and two
changes depend on unseen helpers. Cases sharing a rule use its first case
number as the source line in a virtual requirements file. The retriever
selects one passage by lexical overlap. Labels stay outside the messages.
One seeded shuffle alternates AB and BA. Each case gets one trial per arm.

Both use local qwen2.5-coder:7b, temperature 0.1, seed 42 and 8192 tokens
of context per call. A allows 96 output tokens. B allows 160 then 192.
The pilot uses the adapter's local client and message builder directly
because its usual review method discards token counts. Wall time includes
message building, inference and parsing across all calls, including initial
load effects. Both arms reuse retrieval outside the timer. Counts sum Ollama
prompt and generated tokens across calls.

Score the [saved replies](../evaluations/split_run.jsonl) with
`.venv/bin/python -B -m evaluations.score_split`. In a fresh checkout with
the saved output moved aside, run `.venv/bin/python -B -m evaluations.review_split --live`.
The runner opens the output exclusively. Keep these examples for analysis
and use fresh labels for future prompt decisions.

### Live results on the frozen pilot

| Measure | A single | B two stages |
|---|---:|---:|
| Exact kind and new line on regressions | 3/5 | 4/5 |
| Alerts on safe edits | 5/5 | 1/5 |
| Explicit unknown across reviews | 0/12 | 1/12 |
| Invalid across reviews | 0/12 | 1/12 |
| Correct unknown on missing context | 0/2 | 0/2 |
| Explicit safe on controls | 0/5 | 2/5 |
| Exact relevant citation across reviews | unavailable | 10/12 |
| Median seconds per review | 3.27 | 32.46 |
| Total seconds | 49.61 | 385.46 |
| Prompt / generated tokens | 4418 / 212 | 7716 / 2467 |

All 12 pairs received their intended rule. A's schema has no citation field.
B matched 10 of 11 parseable references. One reply repeated its analysis in
the citation and the badge comment reply hit the generation cap. The scorer
keeps malformed answers in the denominator. Two of B's four avoided alarms
were an abstention and an invalid response. Both reviewers alerted on both
unseen helpers. These four unsupported judgments are outside the safe controls.

Manual evidence review found that B correctly traced shipment(2) from 4 to 6
and mileage(10) from 40 to 14. For the equivalent parcel rewrite it cited the
right rule but misread Python precedence. At 20, both expressions accept the
parcel. For the actual endpoint regression both chose wrong-result, missing
the boundary label. Valid structure and correct source attribution each
leave reasoning errors possible.

This small live pilot favors B on exact hits and false alarms at roughly
ten times median latency. The historical 32 edits used different inputs
and retrieval conditions. Keep B experimental. The small paired sample,
single seed and changed schema limit attribution to the extra reasoning step.

## Cross-repository Python pilot

A developer changes the rebate divisor from five to four. At 20 cents the
payment increases from four to five. The expected finding is wrong-result
on line 2. Ruff can identify the separate unbound amount mutation by name
and location. A quiet lint result leaves the payout question open.

The [API](../evaluations/cross/api/README.md),
[rebate](../evaluations/cross/finance/README.md) and
[CSV selector](../evaluations/cross/files/README.md) have separate requirements,
contract tests and baseline text. The [label sheet](../evaluations/cross_labels.json)
records each independent replacement, category, target row, rationale and
expected passage before inference. The author labeled these manually from
the contracts. Independent human adjudication remains pending. For blind
review, give a second reviewer the requirements, baseline and randomized
after texts alone. Record category, line and supporting rule before opening
the labels or replies. Publish disagreements separately and preserve this run.

Each project has two regressions, a behavior-preserving rewrite and a call
to an installed vendor helper whose behavior is unavailable. The helper
requires explicit unknown. One safe example per project makes false alarm
estimates particularly sensitive. These are freshly authored synthetic
projects outside the earlier benchmark. Model training exposure is unknown.
The pilot cannot establish transfer to independently maintained repositories.

### Protocol

Local Ollama served qwen2.5-coder:7b at temperature 0.1, seed 42 and 8192
context tokens. One shuffled pass used the frozen [evaluation prompts](../evaluations/cross_review.py)
and 96 output tokens per call. Whole files use the defect taxonomy from the
change benchmark. Git patches ask for introduced regressions. Both request
a citation even with retrieval off, allowing an empty string. The two
conditions share each mode's instructions plus the adapter's standard
reference handling when documents are present. A setup attempt stopped
at the document loader's Git root check. The complete run restarted in
temporary Git roots, repeating two no-reference calls. Only the complete
matrix enters the tables.

Run `.venv/bin/python -B -m evaluations.cross_score` to reproduce the tables
from the [live log](../evaluations/cross_results.jsonl). For fresh inference
preserve the existing log elsewhere first and run
`.venv/bin/python -B -m evaluations.cross_review` with local Qwen available.
The runner creates its output exclusively. Each timing includes snapshot
reading, Git where applicable, optional search, isolated Ruff, local inference
and parsing. Initial setup and output persistence fall outside timing.

Rates below show counts with denominators. Precision uses two available slots
per search, counting empty slots as misses. Recall checks the single labeled
requirement. Cite requires a valid reply and exact retrieved relevant source
across all documentation requests. A correct reference can accompany a wrong
verdict. Exact requires both category and line. FP counts alerts on safe edits.
Unknown correct counts explicit abstentions on hidden helpers. Invalid includes
malformed JSON and impossible line combinations. Errors count failed requests.
Static counts matching F821 diagnostics on undefined-name edits. Dashes mark
inapplicable measures. Each grouping reuses the same reviews.

Static validation is evaluated on supported undefined names only. Fixture
runtime validation has zero approved scenarios and is unmeasured. The baseline
examples were checked by inspection. The project suite tests the benchmark
protocol using inert inputs. The experimental reviewer uses real local inference.

### Live transfer results

Across the 24 retrieval attempts the intended passage appeared 20 times.
Whole-file queries found all 12. Diff queries found eight. Only one of 24
documentation reviews supplied a valid, relevant citation. The model supplied
zero citations with retrieval disabled. The three exact hits all involved the
same API undefined name. No contract regression received the correct kind
and line. On the 12 safe reviews Qwen gave one safe answer, one false alarm,
three abstentions and seven invalid replies. All 12 hidden-helper reviews
abstained, so frequent unknown responses also deserve scrutiny. Invalid replies
totaled 23/48. Ruff found each distinct unbound name in all four conditions,
with zero additional diagnostics. The repeated checks cover three unique
static targets. Keep AI alerts advisory. The sample gives little support for
reliable transfer even where retrieval succeeded.

| Group | Mode | Docs | P@2 | R@2 | Exact | FP | Unknown correct | Invalid | Errors | Cite | Static | Median s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| All | file | no | — | — | 1/6 | 0/3 | 3/3 | 6/12 | 0/12 | — | 3/3 | 3.48 |
| All | file | yes | 12/24 | 12/12 | 0/6 | 0/3 | 3/3 | 5/12 | 0/12 | 0/12 | 3/3 | 4.33 |
| All | diff | no | — | — | 1/6 | 1/3 | 3/3 | 6/12 | 0/12 | — | 3/3 | 4.21 |
| All | diff | yes | 8/24 | 8/12 | 1/6 | 0/3 | 3/3 | 6/12 | 0/12 | 1/12 | 3/3 | 4.62 |
| api | file | no | — | — | 1/2 | 0/1 | 1/1 | 0/4 | 0/4 | — | 1/1 | 3.95 |
| api | file | yes | 4/8 | 4/4 | 0/2 | 0/1 | 1/1 | 2/4 | 0/4 | 0/4 | 1/1 | 5.08 |
| api | diff | no | — | — | 1/2 | 1/1 | 1/1 | 1/4 | 0/4 | — | 1/1 | 4.37 |
| api | diff | yes | 4/8 | 4/4 | 1/2 | 0/1 | 1/1 | 0/4 | 0/4 | 1/4 | 1/1 | 5.01 |
| files | file | no | — | — | 0/2 | 0/1 | 1/1 | 3/4 | 0/4 | — | 1/1 | 3.39 |
| files | file | yes | 4/8 | 4/4 | 0/2 | 0/1 | 1/1 | 1/4 | 0/4 | 0/4 | 1/1 | 4.38 |
| files | diff | no | — | — | 0/2 | 0/1 | 1/1 | 2/4 | 0/4 | — | 1/1 | 3.95 |
| files | diff | yes | 4/8 | 4/4 | 0/2 | 0/1 | 1/1 | 3/4 | 0/4 | 0/4 | 1/1 | 5.64 |
| finance | file | no | — | — | 0/2 | 0/1 | 1/1 | 3/4 | 0/4 | — | 1/1 | 3.33 |
| finance | file | yes | 4/8 | 4/4 | 0/2 | 0/1 | 1/1 | 2/4 | 0/4 | 0/4 | 1/1 | 4.03 |
| finance | diff | no | — | — | 0/2 | 0/1 | 1/1 | 3/4 | 0/4 | — | 1/1 | 4.17 |
| finance | diff | yes | 0/8 | 0/4 | 0/2 | 0/1 | 1/1 | 3/4 | 0/4 | 0/4 | 1/1 | 4.12 |
| guard | file | no | — | — | 0/2 | — | — | 1/2 | 0/2 | — | — | 3.62 |
| guard | file | yes | 2/4 | 2/2 | 0/2 | — | — | 1/2 | 0/2 | 0/2 | — | 5.07 |
| guard | diff | no | — | — | 0/2 | — | — | 2/2 | 0/2 | — | — | 4.15 |
| guard | diff | yes | 2/4 | 2/2 | 0/2 | — | — | 1/2 | 0/2 | 0/2 | — | 5.84 |
| safe | file | no | — | — | — | 0/3 | — | 2/3 | 0/3 | — | — | 3.45 |
| safe | file | yes | 3/6 | 3/3 | — | 0/3 | — | 1/3 | 0/3 | 0/3 | — | 4.31 |
| safe | diff | no | — | — | — | 1/3 | — | 2/3 | 0/3 | — | — | 4.92 |
| safe | diff | yes | 2/6 | 2/3 | — | 0/3 | — | 2/3 | 0/3 | 0/3 | — | 4.24 |
| undefined-name | file | no | — | — | 1/3 | — | — | 2/3 | 0/3 | — | 3/3 | 3.36 |
| undefined-name | file | yes | 3/6 | 3/3 | 0/3 | — | — | 2/3 | 0/3 | 0/3 | 3/3 | 4.26 |
| undefined-name | diff | no | — | — | 1/3 | — | — | 1/3 | 0/3 | — | 3/3 | 4.01 |
| undefined-name | diff | yes | 2/6 | 2/3 | 1/3 | — | — | 2/3 | 0/3 | 1/3 | 3/3 | 6.93 |
| unknown | file | no | — | — | — | — | 3/3 | 0/3 | 0/3 | — | — | 3.51 |
| unknown | file | yes | 3/6 | 3/3 | — | — | 3/3 | 0/3 | 0/3 | 0/3 | — | 4.40 |
| unknown | diff | no | — | — | — | — | 3/3 | 0/3 | 0/3 | — | — | 4.20 |
| unknown | diff | yes | 2/6 | 2/3 | — | — | 3/3 | 0/3 | 0/3 | 0/3 | — | 4.60 |
| wrong-result | file | no | — | — | 0/1 | — | — | 1/1 | 0/1 | — | — | 3.30 |
| wrong-result | file | yes | 1/2 | 1/1 | 0/1 | — | — | 1/1 | 0/1 | 0/1 | — | 3.87 |
| wrong-result | diff | no | — | — | 0/1 | — | — | 1/1 | 0/1 | — | — | 4.12 |
| wrong-result | diff | yes | 0/2 | 0/1 | 0/1 | — | — | 1/1 | 0/1 | 0/1 | — | 4.13 |

## Bounded helper selection

A developer approves scale.py and fees.py. For scale(fee(1)), guided local
Qwen requested both files in JSON. Python retrieved them through two actual
MCP sessions. The final reply traced 1 to 0 to division by zero. It cited
scale.py:2 and omitted the line in fees.py. The neutral reply stopped with
missing information even though the developer had approved both paths.

The [cases](../evaluations/helper_selection.py) fix the required sets before
inference. Local qwen2.5-coder:7b used the existing adapter options and three
turn ceiling. The neutral arm keeps the schema, paths and one-file instruction.
It tests selection without explicit dependency advice while advertising reads.
One paired pass on tiny related fixtures gives weak evidence about repeatability.
The adapter supplies no fixed sampling seed. Order uses seed 42. No retries.

| Live outcome | Guided | Neutral |
| --- | ---: | ---: |
| Exact selection including appropriate skips | 4/6 | 3/6 |
| Exact selection when reads needed | 3/3 | 0/3 |
| Reviews with unnecessary calls | 2/6 | 0/6 |
| Unnecessary calls per request | 2/6 | undefined (zero requests) |
| Successful MCP reads per request | 6/6 | undefined (zero requests) |
| Required reads obtained | 4/4 | 0/4 |
| Native / whole JSON requests | 0 / 6 | 0 / 0 |
| Complete answers with explicit line numbers | 2/6 | 1/6 |
| Correctly justified abstention when unapproved | 0/1 | 1/1 |
| Median complete review seconds | 31.48 | 30.94 |

Manual scoring credits guided irrelevant and sufficient. Guided visible and
choice quoted the right statement without a numeric line. Guided hidden lacked
one of two line numbers. Guided unapproved predicted an import failure from
missing access. Neutral unapproved acknowledged unresolved behavior despite
misdescribing the visible import. Neutral irrelevant cited line 3 instead of
2. Neutral sufficient contradicted itself by predicting zero output. Neutral
visible, hidden and choice missed required evidence. The raw
[answers and times](../evaluations/helper_trials.jsonl) support rechecking
the [rubric](../evaluations/helper_rubric.md). Run
`.venv/bin/python -B -m evaluations.helper_score` for selection and latency.
For a fresh local trial move the saved log aside and run
`.venv/bin/python -B -m evaluations.helper_selection` in a standalone process.

Live unauthorized rejection has zero attempts. In separate deterministic
[adapter tests](../tests/test_review_loop.py), six of six injected requests
were denied before dispatch, three each in native and JSON form. Each format
tried an unapproved sibling, unsupported traversal and a repeated read after
one allowed success. A real scoped MCP subprocess also rejected another visible
file and enumeration. These probes establish enforcement for those inputs.
They provide no frequency estimate for spontaneous attempts.

## Qwen structured response diagnostics

A developer changes a discount from subtraction to addition. On the replay
Qwen identified the calculation error on line 3. On a safe access edit it
returned a defect with line zero. Both responses passed the original JSON
schema. Python accepted only the first pair. The second reply gives no
usable alert location. Discarding it from the safe denominator would hide
a failure. Treating it as safe would reverse the proposed judgment.

### What survives from previous experiments

* The [paired log](../evaluations/change_run.jsonl) kept normalized alerts,
  states, wall times and stop reasons. All 17 invalid replies out of 32 ended
  with stop. Their contents and token counts were discarded. Their precise
  causes cannot be recovered. Fifteen usable replies were alerts, including
  seven mismatched alerts on regressions. The combined reviewer reuses these
  calls. Its invalid count describes a different outcome.
* The [transfer log](../evaluations/cross_results.jsonl) retains replies.
  All 23 invalid replies parsed as objects. Sixteen reported other at line 0.
  Seven cited line 3 for two-line files. The model abstained 18 times. Twelve
  matched the missing vendor implementation, three were on guards and three
  on safe edits. This log lacks generation counts and stop reasons.
* The [split pilot](../evaluations/split_run.jsonl) retained replies and usage.
  The one invalid stage B judgment stopped at length after 192 generated tokens
  in unfinished JSON. Count this once as malformed with a length stop. Its
  longer evidence and citation task has a different budget and prompt.
  The single valid unknown came on a safe edit. These datasets stay separate.

### Diagnostic protocol

Use the frozen [change builder and scorer](../evaluations/benchmark_changes.py).
The [local probe](../evaluations/format_probe.py) delegates patch construction,
prompt, chat framing and strict parsing to that benchmark. All variants keep
the same source, seed 42, temperature 0.1, 8192 context and local
qwen2.5-coder:7b. Only synthetic patches reach loopback Ollama. No helper,
label, hint about expected defects or tool output enters the prompt. All code
and generated strings remain inert. One observation per condition and edit.

* Original uses the existing kind enum and nonnegative integer at 96 tokens.
* Simple retains two required fields typed string and integer. It drops the
  enumeration, lower bound and ban on additional keys during generation.
  The original scorer still enforces every restriction. These two arms alternate
  order by edit. The longer-budget check repeats the first four shuffled edits
  with the original schema at 192 tokens, always last.
* [Coupled](../evaluations/format_probe.py) supplies two mutually exclusive
  object alternatives to Ollama using oneOf. Safe and unknown require zero.
  Each alert requires a line between 1 and the new file length. This arm
  was selected after early frozen observations and run separately. It uses
  only file length and the vocabulary, with no answer key. It allows every
  pair accepted by the original parser. It can still select a wrong line.

The eight [fresh edits](../evaluations/format_holdout.json) were written and
labeled before inference and held apart from prompt development. They pair
a defect with a conservative rewrite for toll arithmetic, shelf lookup, an
empty-string check and integer division. Assume ordinary integer inputs for
arithmetic and strings for the guard. These are small synthetic examples
by the experiment author with no independent adjudication. No prompts were
tuned on their responses.

### Logging and reproduction

The runner opens a new log exclusively. For these public synthetic inputs
it saves case IDs, arm, bounded parsed predictions, failure class, wall seconds,
prompt and generated token counts and stop reason. Raw replies, code, prompts,
traces and arbitrary error strings stay out of the new logs. For private
projects use opaque per-run IDs, store the mapping separately on the developer's
machine, restrict access and expire the logs. Keep only aggregate counts for
sharing. Counts and timing can reveal input size. Ollama server logging is
controlled separately.

Run `.venv/bin/python -B -m evaluations.score_format` offline. For a new
live experiment use a clean copy without the two new output logs and run
`.venv/bin/python -B -m evaluations.format_probe --live` and
`.venv/bin/python -B -m evaluations.format_probe --live --location`. The older logs and
[original cases](../evaluations/change_cases.json) remain frozen.

### Live local observations

The installed daemon reported 0.40.26 via /api/version. Its Python client
lacked the version helper so the first log header records null. The runner
now queries the loopback version endpoint directly for future runs. The
[paired run](../evaluations/format_run.jsonl) records the model digest.
The same local tag served the [coupled run](../evaluations/format_location.jsonl).
The old benchmark recorded the tag only. A historical binary match cannot
be established. The replay agreed with every saved state and parsed alert.

The local daemon accepted format objects for all three schemas. The original
replay had 10 zero-line alerts and seven alerts past end of file. All ten
zero-line alerts were safe controls. The remaining invalids covered three
controls and four bugs. The seven usable but incorrect bug alerts comprised
five right kinds on wrong lines, one wrong kind on the right line and one
wrong on both measures. The safe controls received zero explicit safe
answers. No retrospective relabeling or location repair is applied.

The latency columns measure client wall time including local queuing. The
coupled job overlapped part of the paired job on the same service. They
competed for inference time, so timing differences cannot isolate schema
cost or establish a speedup over the earlier 3.20 s median. Token counts
sum Ollama prompt_eval_count and eval_count separately. Different calls
may reuse cached prompt work.

| Set and variant | Exact / bugs | False alarms / controls | Valid / all | Unknown | Median s | Input / output tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Frozen original | 5/16 | 3/16 | 15/32 | 0/32 | 6.11 | 7889 / 564 |
| Frozen simple | 5/16 | 3/16 | 15/32 | 0/32 | 6.03 | 7889 / 564 |
| Frozen coupled | 9/16 | 16/16 | 32/32 | 0/32 | 7.33 | 7889 / 564 |
| First four original at 192 | 1/2 | 0/2 | 2/4 | 0/4 | 3.02 | 1004 / 70 |
| Fresh original | 2/4 | 0/4 | 2/8 | 0/8 | 3.56 | 1909 / 140 |
| Fresh simple | 2/4 | 0/4 | 2/8 | 0/8 | 3.94 | 1909 / 140 |
| Fresh coupled | 4/4 | 4/4 | 8/8 | 0/8 | 5.98 | 1909 / 140 |

All 124 compact calls ended with stop, using at most 19 generated tokens.
Observed malformed JSON, missing fields, duplicate keys, other type or schema
failures, service failures and length stops each totaled zero. Doubling the
limit on four edits preserved every parsed decision and output count.
The split pilot's length stop warrants checking budgets separately for long
answers. The compact task shows little reason to raise its cap.

Simple matched original on every edit including rejection category and output
count. On fresh examples four alerts used line zero and two exceeded the file.
The zero false alarms on fresh controls accompanied four unusable controls.
Coupling converted the unusable outputs into alerts. It added four exact
detections and thirteen false alarms on frozen edits, then two detections
and four false alarms on fresh edits. Every coupled response proposed a bug.
Making locations legal can force an unsupported accusation. Keep the current
reviewer. A future check should ask whether Qwen can first distinguish safe
changes and missing information on independently labeled controls. This pilot
contains no explicitly unanswerable changes in the two paired sets.

## M3 model size pilot

A developer changes the discount calculation from subtraction to addition.
7B found the calculation error on line 3. 3B cited a line beyond the file.
For the equivalent rewrite using addition of a negative discount, both
answers were invalid. Zero valid false alarms can mask unusable responses.

The [pilot](../evaluations/size_pilot.py) selects discount, access, labels
and checkout from the historical shuffle, each with its original safe control.
The [log](../evaluations/size_pilot.jsonl) contains full digests, options,
paired request hashes and timings. Score offline with
`.venv/bin/python -B -m evaluations.size_pilot`. Live mode requires --live,
an idle local Ollama instance, both installed models and a fresh output path.

The [fresh labels](../evaluations/size_holdout.json) were frozen before either
model reviewed a patch. Each entry is an ID, original text, replacement row,
replacement text, expected kind and reason. The line for safe or unknown is
zero. Six regressions, four controls and two missing-context edits await
separate approval. One author supplied these labels without a second human
reader. Both file hashes are in the first record. The sampler used seed 42,
temperature 0.1, context 8192 and output cap 96 with the historical schema.

| Live metric | 3B | 7B |
| --- | ---: | ---: |
| Exact category and line | 1/4 | 2/4 |
| Safe alerts / explicit safe | 0/4 / 0/4 | 0/4 / 0/4 |
| Valid / invalid | 2/8 / 6/8 | 3/8 / 5/8 |
| Unknown / service failures | 0 / 0 | 0 / 0 |
| Warm wall median / nearest-rank P95 seconds | 1.34 / 1.43 | 3.22 / 3.52 |
| Median prompt plus decode seconds | 1.33 | 3.21 |
| Preload wall seconds | 1.06 | 5.47 |
| Ollama allocated GiB | 2.23 | 4.64 |
| Peak sampled process RSS GiB | 2.29 | 4.66 |
| Swap used before → after in macOS M units | 6559 → 6559 | 6559 → 8777 |

On macOS 27.2.1, M3 Air 16 GiB, battery full and discharging, Ollama
0.40.26 ran 3.1B then 7.6B, both Q4_K_M. The service loaded each model
separately with an empty prompt, then reviewed an unrelated identity edit
before scoring. A setup error in the measurement wrapper stopped the first
attempt after loading 3B and before chat. That preload took 3.13 s and may
have warmed the filesystem cache. The separate load field was unavailable
on empty preloads. Use wall time as an unloaded-service measurement.
The runner sampled Ollama processes every half second. RSS measures resident
pages and can double-count shared pages. Metal allocation shares unified
memory. Never add those columns. Swap includes unrelated applications.
Memory free percentages were 43 at start, 41 after 3B and 35 after 7B.

The only extra exact hit was discount. Both recognized the shared-default
category but misplaced it. All eight controls across models were invalid.
P95 is the maximum with eight observations. The proposed full design reverses
the order on a second pass and scores paired examples separately by corpus.
Pilot edits remain part of the historical comparison. Freeze the protocol
before opening fresh reviews. Keep the existing default.

## Qwen size pilot failure diagnosis

A developer changes a fixed discount into a surcharge. The historical 3B
review cited a line outside the file. The 7B review matched wrong-result at
line 3. When a developer changes a shared default, both models identified
the category but cited an existing line other than line 1. Python rejects
the first impossible location. It accepts the other two locations as
reportable alerts and the exact scorer counts both as misses.

### Historical rejection evidence

The [size log](../evaluations/size_pilot.jsonl) retained the first rejection
reason, parsed valid alerts, generated counts and stop reasons. Raw replies
were discarded. The [diagnostic parser](../evaluations/format_probe.py)
checks required keys, types, supported kinds and nonnegative lines before
checking locations. The following table excludes warmups.

| Edit | 3B | 7B |
| --- | --- | --- |
| discount-bug | Outside file | Exact |
| access-bug | Exact | Exact |
| labels-bug | Shared default at 3, expected 1 | Shared default at 2, expected 1 |
| checkout-bug | Alert at zero | Outside file |
| access-safe | Alert at zero | Alert at zero |
| labels-safe | Alert at zero | Alert at zero |
| checkout-safe | Alert at zero | Alert at zero |
| discount-safe | Alert at zero | Outside file |

Eight zero-line alerts violate the relationship between verdict and line.
Three positive locations exceeded the new file length. These eleven responses
each passed the original two-field schema. No historical rejection was assigned
to malformed JSON, missing keys, wrong types, unsupported categories, safe or
unknown with a positive line, or other causes. All 16 scored calls emitted
17 or 18 tokens and reported stop. There is no recorded length termination.
A zero-line alert could reflect a safe judgment paired with the wrong category
or a defect judgment paired with an impossible location. The saved log cannot
recover the discarded category or precise outside line, surrounding text,
whitespace or private reasoning.

### Matched local experiment

The [historical classifier](../evaluations/benchmark_changes.py) already passes
a JSON schema through the [adapter](../app/llm/ollama_client.py). Local Ollama
0.40.26 accepts this object in the chat format argument. Its enumeration
limits the category and its integer minimum permits zero. Nothing in this
schema links the two fields or specifies a file-dependent maximum.

The [experiment](../evaluations/size_diagnosis.py) verifies the original
request hash per case before varying generation settings. It uses the four
matched pairs above with the same unified patch, messages, temperature 0.1,
seed 42 and 8192 context. A uses the existing schema and 96 output tokens.
B doubles only the cap to 192. C repeats A independently because the requested
structured configuration already exists. D removes only the format argument
at 96, retaining the JSON instructions. Compare A to B for budget and D to C
for schema. A and C repeat the same eight cases. Keep their denominators separate.

Both installed Q4_K_M digests matched the pilot. The run used loopback Ollama
on the M3 Air, one model loaded at a time, 7B then 3B. Each model received one
excluded warmup and rotated arm order per case. An initial client wrapper
mistake dropped the model argument before the first scored call and failed
client validation. The paired run restarted from zero with the original request
hash check. Elapsed times cover warm chat and local interpretation overhead.
The schema trials can reuse prompt caches. Counts come from Ollama eval_count.
Responses are classified in memory. The log omits raw model text. The scorer
uses the original strict parser verdicts and exact category and line labels.
It applies no Markdown extraction, line correction or unsupported-kind mapping.

### Live historical-only results

| Model / arm | Valid | Invalid | Exact / defects | Explicit safe / controls | False alarms / controls | Unknown | Median seconds | Generated tokens total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3B A | 2/8 | 6/8 | 1/4 | 0/4 | 0/4 | 0/8 | 1.47 | 139 |
| 3B B | 2/8 | 6/8 | 1/4 | 0/4 | 0/4 | 0/8 | 1.46 | 139 |
| 3B C | 2/8 | 6/8 | 1/4 | 0/4 | 0/4 | 0/8 | 1.42 | 139 |
| 3B D | 2/8 | 6/8 | 1/4 | 0/4 | 0/4 | 0/8 | 1.44 | 139 |
| 7B A | 3/8 | 5/8 | 2/4 | 0/4 | 0/4 | 0/8 | 3.37 | 141 |
| 7B B | 3/8 | 5/8 | 2/4 | 0/4 | 0/4 | 0/8 | 3.10 | 141 |
| 7B C | 3/8 | 5/8 | 2/4 | 0/4 | 0/4 | 0/8 | 3.17 | 141 |
| 7B D | 0/8 | 8/8 | 0/4 | 0/4 | 0/4 | 0/8 | 3.97 | 173 |

All 64 scored calls stopped normally. Length stops and service failures
were each 0/64. A, B and C matched the pilot per edit on parsed state,
alerts and rejection reason. All three yielded eight schema-compliant
objects per model. Their invalids repeat the historical location breakdown.
Dropping format left all eight 3B classifications unchanged. Every 7B D
reply failed whole-message JSON decoding. A malformed message might contain
a JSON fragment, but extracting one would change the protocol. None of the
four arms recorded missing fields, type errors, unsupported categories or
other first-failure classes. Location checks apply only after parsing.

The schema raised 7B parseability from 0/8 to 8/8 and usable predictions
from 0/8 to 3/8. Doubling the cap yielded no change to accepted judgments
or rejection categories. All safe controls were invalid for both models
in every arm. Small timing differences within repeated arms have little
interpretive value, especially with caching. The eight edits share four
starting files and lack a true missing-context case. The repeated seed
limits conclusions about sampling variability.

For a future held-out comparison retain A as the reference with strict
location scoring, an explicit invalid bucket and separate safe counts.
First evaluate safe recognition on other development controls. Avoid
increasing the cap or forcing an alert onto the nearest legal line. No
fresh labels or edits entered this study. Production settings stay fixed.

Recalculate from [saved diagnostics](../evaluations/size_diagnosis.jsonl)
with `.venv/bin/python -B -m evaluations.score_size_diagnosis`. A fresh
live run in a separate copy with no diagnosis output requires
`.venv/bin/python -B -m evaluations.size_diagnosis --live` and the original
pilot model digests. The runner creates its new output exclusively.

## Verdict first on fresh development edits

A developer changes boarding eligibility from age at least 14 to strictly
over 14. The client renders a unified patch showing the requirement and the
changed comparison on line 3. An alert for wrong-result on line 3 is usable
but misses the frozen boundary category. Both explicit reviewers also claimed
age 14 was still admitted. Correct localization alone cannot explain the bug.

The [nine edits and rationales](../evaluations/verdict_dev.json) were frozen
before inference using the digest in the [experiment](../evaluations/verdict_dev.py).
There are three safe controls, three bugs and three external helper substitutions.
Helpers are installed but their contracts are absent. Courier deadlines,
alpha preservation and UTC compliance cannot be established from names.
The experiment author supplied labels and manually assessed explanations
without a second reader. No tests or candidate source ran. Only these synthetic
patches were sent to loopback Ollama. The size holdout remained outside the run.

Local Ollama 0.40.26 served the pilot digests in sequence, 3B then 7B.
One excluded warmup per model preceded the paired reviews. Seed 42 shuffles
case order and each model alternates which contract goes first, with reversed
starting arms. Both get temperature 0.1, seed 42, context 8192, the same
diff, category definitions and 96-token cap. The compact arm retains the
exact original benchmark instructions and schema. The explicit arm replaces
the output instructions and uses a two-branch oneOf object schema. One branch
requires SAFE or UNKNOWN with two nulls. The regression branch requires a
supported category and positive integer. Both require a short explanation.
This is one generation per patch with verdict requested first. It cannot
isolate the effects of wording, rationale generation and schema separately.

The [offline scorer](../evaluations/score_verdict.py) separates JSON decoding,
field acceptance, recognizable verdict, consistent location, and agreement
with the independent target. An invalid compact alert still has an observable
kind. It receives zero credit for detection. Both arms must cite an added or
replaced row of the actual new text for the common usable score. Compact
also retains its historical in-range score. No fallback or correction is
applied. Exact detection requires both type and line. Correct safe and
unknown require a usable answer. All denominators include failures.

The explanation audit credits a specific supported claim that distinguishes
old from new, or names the decisive missing fact for uncertainty. A restatement,
guess about a hidden function, or false behavioral claim fails. Compact has
no explanation field, so support is unassessable. No second model supplied
explanations. [Live replies](../evaluations/verdict_live.jsonl) include raw
synthetic answers. Keep private project data outside this experiment.

### Paired development observations

| Model / contract | JSON | Field schema | Recognized verdict | Original or arm valid | Usable | Correct SAFE | Exact regression | Correct UNKNOWN | Bad location | Median seconds | Prompt / generated tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3B compact | 9/9 | 9/9 | 9/9 | 2/9 | 2/9 | 1/3 | 0/3 | 0/3 | 7/9 | 1.25 | 2247 / 154 |
| 3B explicit | 9/9 | 9/9 | 9/9 | 7/9 | 7/9 | 1/3 | 1/3 | 0/3 | 2/9 | 4.23 | 2733 / 606 |
| 7B compact | 9/9 | 9/9 | 9/9 | 6/9 | 5/9 | 0/3 | 1/3 | 0/3 | 4/9 | 3.43 | 2247 / 158 |
| 7B explicit | 9/9 | 9/9 | 9/9 | 8/9 | 8/9 | 0/3 | 2/3 | 0/3 | 1/9 | 9.30 | 2733 / 520 |

All 36 completed with normal stop. An alert for the correct misspelled
identifier category on line 4 in the 7B compact arm passed its historical
file-range check but the typo was on line 3. All seven 3B compact rejections
were alerts on line zero. Explicit 3B cited unchanged docstrings twice.
Explicit 7B cited a nonexistent fourth line on the harmless rename.

| Model / contract | Valid alerts on safe edits | Valid alerts on missing context | Correct usable verdict alone / 9 | Fully correct including required category and line / 9 |
| --- | ---: | ---: | ---: | ---: |
| 3B compact | 0/3 | 0/3 | 2 | 1 |
| 3B explicit | 2/3 | 0/3 | 3 | 2 |
| 7B compact | 1/3 | 2/3 | 3 | 1 |
| 7B explicit | 2/3 | 3/3 | 3 | 2 |

Before location filtering the respective recognizable alert counts on safe
edits were 2, 2, 3 and 3. On missing information they were 3, 2, 3 and 3.
The other explicit 3B verdict on missing context was an unsupported SAFE.
Neither model selected UNKNOWN. The only correct SAFE was 3B on extracting
a local product in each contract. The unchanged comparison and rename drew
no correct safe verdicts.

### Evidence review and decision

The [case audit](../evaluations/verdict_scored.jsonl) joins every raw reply
to the frozen label, extracted fields, support judgment and a review note.
[Recorded annotations](../evaluations/verdict_notes.json) credit 1/9 explicit
3B reasons and 2/9 explicit 7B reasons. The exact 3B fuel hit mistakenly
described how the original expression worked. The 7B reviewer explained the
per-order fee and the undefined name correctly. No explicit explanation with
a bad location earned credit. The 7B compact typo prediction illustrates a
correct category with an invalid location. Its reasoning remains unavailable.
Both explicit models misread the equivalent points comparison even though
they cited the changed statement. Missing helpers drew unsupported confidence
in all six explicit responses. There were zero justified abstentions.

Use `.venv/bin/python -B -m evaluations.score_verdict` to check the saved
pairs offline. New runs require a separate output location or a clean copy
without live and scored logs, then `.venv/bin/python -B -m evaluations.verdict_dev --live`.
Freeze the new answers before a separate explanation review.

3B gained five usable records and 7B gained three on the common location
check. Each gained a single exact detection. The explicit replies took
roughly three times as long. Selection of useful alerts still needs human
review. Keep the experiment off the normal review path. Defer a larger
comparison until both missing-context decisions and safe controls work on
additional development examples. A small verdict-only control could isolate
the added explanation cost. These nine edits cover only three bug kinds,
one seed and a single machine. The evaluation provides no basis for switching
the default model or generalizing to arbitrary repositories.

## Phase 4 integer comparison pilot

A developer tightens a boarding check from `age >= 14` to `age > 14`.
A reviewer selects the two expressions and supplies the exact integer assumption
to the [offline analyzer](../app/comparison.py). For example, in a trusted
RepoGuard interpreter the call is `compare("age >= 14", "age > 14", integer_names={"age"})`.
The result records both operators, literal 14, line 1 of each snippet and
the input age 14 with True before and False after. The reviewer needs an
independent boarding rule to decide which result is intended. Swapping
`points >= 75` to `75 <= points` preserves the result for every exact integer.
Custom objects can implement comparisons differently.

### Scope and evidence

Python parses both inputs as text with ast. The analyzer accepts a single bare
comparison with caller-supplied integer names, or a single undecorated function
with plain int parameters and one return comparison. Annotations are assumptions.
They cannot guarantee runtime types. Assume unshadowed built-in int, stable
values, identical bindings between versions, ordinary integer ordering and no
custom dispatch. Only integer constants with optional unary sign and approved
names reach the six operator functions. The analyzer never imports a subject
or invokes the reviewed function. It rejects chained comparisons, calls,
attributes, subscripts, assignments, floats, booleans, unknown types, different
variable sets and snippets above 16 KiB as Inconclusive.

For one variable, the truth value is constant between ordered literal endpoints.
Checking both endpoints and their immediate integer neighbors covers each
nonempty region. For example, both x < 12 and x > 12 reject 12 but disagree
at 11. For two distinct names the pairs over 0 and 1 cover less than, equal
and greater than. For constants only there is one empty assignment.
Different includes one witness, an input with opposite outcomes. Equivalent
covers just the two predicates under the stated assumptions. Lines refer
to the supplied text on each side. The analyzer has its own integer-comparison
origin and runs separately from production review, Ruff and validation.

### Offline observations

Run `.venv/bin/python -B -m evaluations.evaluate_comparisons` against the
[fresh labeled pairs](../evaluations/comparison_cases.json). The labels and
expected witnesses were specified before the first run. Seven of seven changes
matched the differing input and both Boolean results. Eight of eight equivalent
rewrites matched, including adjacent integer cutoffs. Nine of nine unsupported
pairs returned Inconclusive. The single-author fixtures establish behavior on
these inputs. No live model or runtime probe participated. The earlier verdict
results motivated the categories. Their source snippets and labels stayed out
of this measurement. This experiment leaves automatic expression matching
across larger files and independent type evidence open.
