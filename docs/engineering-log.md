# RepoGuard AI experiment and implementation log

Historical notes from individual milestones. Test counts, commands, model
settings and next steps below describe their respective snapshots. For current
decisions see the [roadmap](../ROADMAP.md). For comparable denominators see
the [evaluation guide](evaluation.md).

**Active milestone · Phase 4, deterministic validation.** The local review
dashboard was brought forward from Phase 5. Further prompt experiments are paused.

## Phase 4 · Evidence linked to individual findings

**Decision.** Opt in via `--validate` on whole files. MCP supplies a source
snapshot. The Ollama adapter returns structured candidates. Python owns IDs,
source digest, tool selection, permission checks, evidence and statuses. See
the README architecture and approval instructions. Keep the dashboard and
ordinary reviews unverified. Generated fixes and tests have no execution path.

**Live evidence.** Local Qwen identified line 2 of examples/buggy_code.py as
possible division by zero and supplied x as its symbol. Ruff returned exit 0
and no F821 diagnostics. The result stayed Suspected without approval. This
motivated accepting the operand x alongside the function name within the fixed
two-line scenario. Ruff checks in the trusted suite independently confirmed
an undefined name and rejected a mismatched location, identifier and defined
name. The Docker daemon was unavailable. No live isolated run was established.

**Checks and limits.** 96 trusted tests passed with Inspector enabled. Ruff and
Git whitespace checks passed. Mock container tests cover success, normal return,
invalid evidence, timeout, launch and cleanup failures. They establish command
construction and scoring only. Static matches cannot validate explanations or
fixes. Runtime support covers one function shape and one input. No arbitrary
reviewed tests run on the host. The remaining question is whether the approved
local runtime enforces the intended limits and reliably records both outcomes.
Next within Phase 4, use an explicitly approved disposable environment to
exercise the fixed zero and nonzero scenarios and inspect teardown and isolation.

Phase 1 implementation and smoke test are complete.

## How repository inspection works

Run the README inspection commands. The client initializes an MCP session over
stdio and requests list_files or read_file. The server fixes the root at startup.
The repository layer skips links and opens each component with O_NOFOLLOW.
Rechecking the list costs a directory walk per read but keeps access rules together.

11 tests passed, including a real MCP subprocess read and traversal rejection.
Ruff passed. A live client read returned the example source. The server currently
checks for a .git marker and lists visible Python files even when Git ignores them.
The review CLI now requests read_file through MCP inside a working tree.
13 tests passed. A real MCP subprocess delivered the source to a mocked model.
Denied paths stopped before model initialization. The live Qwen result below
predates this integration.

## Phase 2 · Inspect Git changes

The MCP tool `get_git_diff` compares one saved Python file with its last committed
version (HEAD). The server uses the existing reader for the working copy and
Git cat-file for committed bytes. Python builds the diff locally. This keeps
repository-specific diff programs out of the review path. Raw line ending
changes can appear. New and deleted paths are outside this first version.

14 tests passed. A temporary repository and real MCP subprocess showed
`x / 2` changing to `x / 0` across staged and unstaged edits. Tests also covered
access denial, size limits, missing commits and untracked paths. The live CLI
reported an unchanged example. The diff inspection runs without a model.

## Phase 2 · Review Git changes

`python -m app.main --diff examples/buggy_code.py` requests the patch through
MCP. Python sends the filename and patch to Qwen with instructions to focus on
new problems. The smaller input can omit relevant callers. Use whole-file
review when more context is needed.

18 tests passed. The CLI test used a real MCP subprocess and mocked reviewer.
The live unchanged example skipped AI review. A separate live adapter call
sent a synthetic change from x / 2 to x / 0 to local Qwen. It identified the
new division by zero but suggested rejecting zero numerators in the repair,
which would break valid input for x / 2. The repair was never run.

## Phase 2 · Repository structure

`python -m app.mcp.client --structure .` calls `get_repository_structure`.
Grouping the sorted list_files paths reuses the existing exclusions and omits
empty folders. Only paths are displayed. A live MCP run showed app/main.py
and tests/test_main.py. All 19 tests passed, including nested folders and links.
The tree suggests possible tests by name. Qwen still receives only the chosen
source or diff.

## Phase 2 · External MCP client

MCP Inspector 2.13.0 discovered and called all four tools over standard input
and output. In a temporary Git project it saw the change from x / 2 to x / 0
and received an error when requesting a real file outside the selected root.
All 20 tests passed with Inspector enabled. The optional test uses cached npm
packages so the default Python setup stays independent of Node.js.

This check covers the Inspector client. Claude Code compatibility remains
untested. No model participated in inspection.

## Phase 3A · Local document retrieval

Decision: opt in with `--context` or inspect references offline with `--retrieve`.
After MCP supplies a permitted file or diff, the CLI reads seven approved Markdown
locations with the same bounded directory-relative reader used for Python.
This preserves the external four-tool contract. Python ranks distinct word
matches on bounded passages and packs at most three references, default 1,500 bytes.
Only changed lines drive diff search. The source takes priority when space runs
out. The byte allowance approximates tokens. Large files can lose all references.

**Retrieval revision.** Keep keyword scoring and the seven approved locations.
Group up to four lines with inclusive ranges, normalize aliases and identifiers,
ignore diff headers and drop weak matches. Freeze evaluation inputs to prevent
README edits shifting labels. On the same 30 answerable cases, original → revised
precision@1 was 0.600 → 1.000, precision@3 0.278 → 0.411, recall@3 0.633 → 0.983
and MRR@3 0.633 → 1.000. Correct abstentions rose from 4/5 to 5/5. Exact
citations were 44/44 and 47/47. Median/mean milliseconds across 35 queries
rose from 0.807/0.821 to 1.618/1.700 including loading. Reproduce the revised
run with `python -B -m evaluations.evaluate_retrieval`. The offline npm cache
query missed the separate Inspector setup passage. These are development cases.
An open question is how well single-term exceptions generalize to new projects.
Next, check unfamiliar terminology on independent repositories before expanding
the vocabulary. No live model experiment was part of this revision.

**Historical working-tree measurements.** On 20 hand-labeled cases, macro precision@3 was 0.467
and recall@3 was 0.908. 28 of 60 possible slots matched labels. All 38 returned
texts matched their reported lines. Median local retrieval was 2.004 ms and
mean 3.384 ms in one run, excluding MCP startup and model time. These small,
mostly keyword-based cases use this project's own documents. The earlier
111.57-second model review used a different input and measures end-to-end time.
The single-word pytest command missed the two-term threshold. The query
"blank input guard" missed the empty-file rule. The README itself participates,
so documentation edits can change rankings and invalidate labels.

**Checks.** The default run passed 29 tests with Inspector skipped. The opt-in
run passed all 30 including Inspector. Ruff and Git whitespace checks passed.
Real MCP reads and mocked model calls covered the CLI. Mocked chat requests
showed reference data in the user message and fixed instructions in the system
message. This checks prompt construction. Model resistance to malicious text
remains unknown. Approved documents can contain sensitive data.

**Live evidence.** Whole-file preview of app/main.py found docs/validation-rules.md:3.
For a synthetic diff deleting the blank-input check, local Qwen identified
the missing guard. Its first reply omitted the citation and overlooked the
adapter's independent blank-input check. A repeat with stricter instructions
received just the relevant rule and described the deletion. The CLI now lists
supplied references independently of generated prose. A retrieved rule states
intent. The actual impact remains UNVERIFIED. The earlier division-by-zero
repair below illustrates the separate problem of evaluating fixes.

**Next within 3A.** Compare identical edits with and without documents, including
correct edits and paraphrases. Measure citation use and false positives. Decide
whether grouping neighboring lines improves recall enough to justify more context.

## Phase 3A · Paired review comparison

The optional `evaluations.compare_reviews` runner uses three synthetic patches
with enough surrounding lines to see the backup check. Each patch goes through
the standard Ollama diff adapter once per mode. The context arm also includes
the reference instructions, so the experiment measures that combination.
All three context requests retrieved only docs/validation-rules.md:3.

Live local qwen2.5-coder:7b, temperature 0.1, 8,192 tokens. Manual scoring
compares the replies with the control flow shown in the patches. The fixtures
and generated pytest suggestions were never executed.

| Patch | Plain review | With references |
| --- | --- | --- |
| A · Backup guard remains | 141.77 s. False alarm. Contradicted itself about analyze. | 72.99 s. False alarm. Treated rejection in review itself as mandatory. |
| B · Only guard removed | 71.66 s. Caught the new call on empty input. | 74.09 s. Caught the new call and mentioned whitespace. |
| C · Equivalent rewrite | 82.73 s. Contradictory reasoning, no explicit bypass claim. | 122.84 s. False alarm. Claimed whitespace bypasses strip. |

Both modes found 1/1 regression. Plain raised 1/2 explicit false alarms and
context raised 2/2. Plain C first recognized equivalent checks, then claimed
they could never both be true. Both modes recommended undoing C. All three
context replies omitted the exact citation (0/3). Only B's new failure follows
from the supplied rule and patch together. Mean adapter times were 98.72 s
plain and 89.97 s with context. Loading, caching, order and response lengths
vary. A single pair per case cannot establish a speed or quality effect.

Both B replies speculated about code execution without evidence in the diff.
For A, the rule requires stopping before AI analysis. The unchanged analyze
function still does so. A local check disappearing alone cannot establish
that a model call happens.

**Checks and next step.** 32 tests passed including Inspector. The two new
mock-based checks cover pairing and missing references. Ruff and Git whitespace
checks passed. The live replies remain UNVERIFIED. Next within 3A, test whether
requiring a trace of the exact input through each remaining guard before making
a claim reduces false alarms. Repeat the pairs to measure run-to-run variation.

## Phase 3A · Paired input examples

Try `python -B -m evaluations.compare_reviews --trace-rounds 3`. The context and
trace prompts both received the same rule at docs/validation-rules.md:3.
The extra instruction asks for a before/after example using three spaces,
including the stopping check or destination and an exact reference. This is
specific to these edits. The ordinary CLI still uses the original prompt.

**Live protocol.** Local qwen2.5-coder:7b, temperature 0.1, 8192 context,
192 generated tokens per call, seeds 42–44 matched within pairs. Order alternated
by case and round. Excluded an aborted setup run with a reference wiring error.
The counts below come from manual reading of the returned text. A false alarm
means a claim that the edit newly allows blank text to reach analysis. Count a
contradiction separately even when the same reply also raises a false alarm.
An exact citation is the literal path and line in the reply. Check separately
whether the patch supports the cited claim.

| Case | Current instructions | Extra input example |
| --- | --- | --- |
| A | 3/3 false alarms | 3/3 false alarms despite recognizing the backup |
| B | 3/3 caught the missing check | 3/3 caught the missing check |
| C | Two explicit bypass claims and one contradictory explanation | One explicit bypass claim, one clear equivalence and one inconclusive |

In seed order, C context called the two conditions mutually exclusive, then
claimed a whitespace bypass twice. Trace C raised unrelated issues without
clearly stating the outcome, recognized equivalence, then said a true condition
would skip the raise. That last statement contradicts the displayed code.

Across the six safe-edit replies per mode, explicit false alarms went from
5 to 4. The difference depends on how partial answers are scored. Exact rule
citations appeared in context B42 and trace A42 and C43. Only B42 and C43
supported the stated behavior. The trace instruction improved citation presence
from 1/9 to 2/9, with one supported citation in each mode. Mean adapter time was
40.40 s for context and 40.24 s for trace. All 18 hit the output cap. These are
partial reviews of just three patches. The run cannot establish a general gain.

**Checks.** 33 tests passed including Inspector. The mocked pairing test checks
matching inputs, references, seeds, generation caps and stop reasons. Ruff and
Git whitespace checks passed. Live results are UNVERIFIED. Keep the default
prompt. Next within 3A, try a compact verdict first, with a separate field
for the stopping check and a citation, and measure complete replies.

For A, the revised reply at seed 42 says analyze raises ValueError, then says
the same input reaches the model. Its citation identifies the applicable rule
but fails to establish the alleged bypass. B is the only real regression.
The examples and generated suggestions stayed as text throughout.

## Phase 3A · Compact verdict experiment

**Decision.** Keep the compact format experimental. Run
`python -B -m evaluations.compare_reviews --verdict-rounds 3` with local Ollama.
The sub-agent review caught competing Summary and JSON instructions. The
initial launch was stopped and excluded. The corrected run used only the
four-field request, with the untrusted-data rule and the same reference as above.

**Live evidence.** Nine local qwen2.5-coder:7b replies, seeds 42–44 per edit,
temperature 0.1, 8,192 context, 192 output cap. Compared with the earlier run
on the same examples, all nine stopped naturally versus 18 previous cutoffs.
All nine returned four nonblank fields. Every verdict and check was UNKNOWN.
Manual scoring against the text fixtures gave 0/9 decisive labels, 8/9 exact
rule locations and a mean adapter time of 17.07 s. No sample code was executed.

| Edit | What the explanation said | Exact citation |
| --- | --- | --- |
| A | All three saw the backup. Seed 44 still suggested a bypass. | 2/3 |
| B | Two named the newly reachable chat call. One only described the deletion. | 3/3 |
| C | All three incorrectly said the rewrite only rejects an empty string. | 3/3 |

The C replies cite the right rule but miss that stripping spaces produces an
empty string. Treat abstentions separately from safe verdicts. This small
historical comparison changes the task instructions as well as answer length.
The runner gained automatic field scoring after launch. The numbers above
were read from the live JSON responses. All model findings remain UNVERIFIED.

**Trusted checks.** 40 tests passed including Inspector. Mocked chat tests
check prompt separation, supplied references, malformed answers and scoring
independently of cutoff. Ruff and Git whitespace checks passed.

**Next within 3A.** Test whether asking for the observed outcome first
(raises, reaches chat, or insufficient context) reduces abstentions. Keep
the rule citation separate and compare with fresh examples before adoption.

## Phase 3A · Predict the outcome before and after

**Decision.** Keep this experiment separate from everyday reviews. Give Qwen
two full versions as text and one fixed rule. Ask where three spaces go in
each version. Python compares the answers and keeps all model findings
UNVERIFIED. See the README for the six cases and command.

**Live evidence.** Local qwen2.5-coder:7b, seeds 42–44, temperature 0.1,
8,192 context and 192 output tokens. The initial pilot stopped because a
return-only edit had no search hits. Another query picked up benchmark notes
from README. The final run fixed the input to docs/validation-rules.md:3
and clarified the requested fields. Only the final 18 calls count below.

All 18 stopped normally and returned valid fields and the correct rule location.
All 18 predicted UNKNOWN for both versions. Zero matched both expected outcomes.
The model flagged neither deletion of the only guard (B) nor the weakened
comparison (E) across six chances. In D the missing helper justifies UNKNOWN
after the edit, while the visible original guard is sufficient to predict STOP.
The old three cases and three new cases each yielded nine inconclusive pairs.
There is no evidence of fewer abstentions. The previous verdict run used diffs
and a different prompt, so these results cannot isolate the effect of wording.

**Tests and limitations.** 53 tests passed with Inspector enabled. Ruff and Git
whitespace checks passed. Mocked adapter checks cover all six cases, reference
placement and scoring. Hand-labeled examples and deterministic comparisons
establish how Python interprets replies. Source snippets were never executed.
The counter summary was added during the run and checked separately with mocks.
Next within 3A, isolate the cause of UNKNOWN by asking about one version at
a time without a citation task. Check a visible guard and a missing helper first.
Keep the default CLI unchanged until there is evidence of useful predictions.

## Phase 3A · One version per request

**Decision.** Keep the experiment in evaluations. Python supplies the same
blank-input rule and records its location. Qwen gets one function version,
three spaces and a one-word task. We use the shared original once per round
and all six edited versions. D hides a helper. It is the only example where
the intended response is UNKNOWN. The optional boundary prompt clarifies
that reaching the chat call suffices regardless of its implementation.

**Live evidence.** Local qwen2.5-coder:7b, seeds 42–44, temperature 0.1,
8,192 context and a 192-token generation cap. Each prompt returned UNKNOWN
21/21 times. Both matched 3/21 labels, all for D. Both got 0/18 visible
outcomes correct, including 0/6 newly reachable chat calls. The model stopped
normally. A supplied reference records Python's selection, not model agreement.
Synthetic snippets stayed as text. Repeated seeds on seven related examples
cannot establish general accuracy. Changing the input layout and response
format together limits conclusions about the earlier citation task.

**Trusted checks.** 55 tests passed including Inspector. Mock requests check
the prompt, case separation, scoring, invalid answers and the distinction
between justified uncertainty and a missed reachable call. Ruff and Git
whitespace checks passed. Model outputs remain UNVERIFIED.

## Phase 3A · Review reliability comparison

**Decision.** Keep the normal CLI unchanged. Run
`.venv/bin/python -B -m evaluations.reliability --rounds 1` with local Ollama.
The runner uses the fixtures and fixed rule from `evaluations.compare_reviews`.
It prints unverified JSON records followed by summaries. The live run collected
raw replies first and scored them offline with the same scorer now in the runner.

**Live run.** Local qwen2.5-coder:7b (dae161e27b0e), seed 42, temperature 0.1,
8,192 context, 192 generated tokens maximum. All 18 calls stopped normally.
Each case received the same docs/validation-rules.md:3 in a separate reference
block. Order rotated by case. Verdict uses the existing compact diff prompt.
Diff and versions ask separately for the requirement, old and new outcomes for
three spaces, an edited line and a citation. Versions supplies separate old/new
strings instead of +/- lines. Python compares the predictions with hand labels.
The model sees neither the labels nor suggested repairs.

| Measure | Verdict | Diff | Versions |
| --- | ---: | ---: | ---: |
| Regression detection (B, E) | 0/2 | 0/2 | 0/2 |
| False positives (A, C, F) | 0/3 | 0/3 | 0/3 |
| Correct abstention (D) | 1/1 | 0/1 | 1/1 |
| Valid inconclusive | 5/6 | 1/6 | 4/6 |
| Invalid | 1/6 | 5/6 | 2/6 |
| Exact supplied citation | 2/6 | 3/6 | 1/6 |
| Complete schema | 5/6 | 1/6 | 4/6 |
| Median / mean seconds | 14.373 / 16.133 | 14.818 / 14.131 | 11.580 / 11.543 |

All 18 replies were either inconclusive or invalid. The false positive counts
therefore tell us little about discrimination. D delegates to an unseen helper.
Only D warrants abstention. Both alternatives returned UNKNOWN for every old
outcome and matched zero complete behavior pairs. Diff copied an edited line
6/6 times and versions 3/6. They identified the required STOP 1/6 and 4/6
respectively. Citation, exact stripped line and requirement checks are independent
of schema validity. A matching line may be unreachable or irrelevant. Completeness
requires exactly the requested nonblank string fields and valid enum values.
UNKNOWN for the requirement fails that contract. A wrong nonempty path fails
the citation check separately. Invalid answers stay in all applicable denominators.

**Failures.** B removes the guard. Verdict cited the correct rule and described
the direct call but returned UNKNOWN. Versions attributed the deleted raise to
the new function and predicted STOP. In C, verdict claimed the replacement
only rejects empty strings, overlooking strip(). In E it described the whitespace
bug but embedded unescaped quotes in JSON. Several replies copied rule prose
or the diff into the citation field. The faster versions run missed both bugs.

**Limits and next step.** One seed, six related edits, one input and a pinned
rule isolate prompt behavior. Latency includes local request overhead and
possible first-call loading. The baseline uses a different schema. These runs
cannot establish general accuracy, retrieval quality, or safety on valid inputs.
No reviewed code or suggested fix ran. Within 3A, isolate why even the original
guard gets UNKNOWN by comparing the same visible guard with and without the
document. Include a nonblank control before judging repair quality.

**Trusted checks.** 74 tests passed, optional Inspector skipped. Mock and
hand-scored tests cover input separation, malformed output, citation versus
behavior, metric denominators and timing arithmetic. Ruff and whitespace passed.
Keep regular reviews unchanged until the model can distinguish them.

## Local review dashboard

A developer picks a file and previews the source or saved Git changes through
MCP. Python uses the same document budget as the CLI. On Run review it rechecks
the selected input and references against a digest of the preview. A mismatch
requires a refresh. One local Ollama request runs at a time. The report can
be copied or downloaded. Existing CLI reviews remain available.

**Live demo.** Chrome displayed the example and Qwen identified division by
zero. Its proposed guard checked the numerator and still divided by zero for
nonzero inputs. The UNVERIFIED report appeared beside the original source.
Neither the example nor suggested tests were executed. The browser showed
an unchanged diff, highlighted saved edits and displayed paths for project
references on app/config.py. A mobile-width check used a 375-pixel viewport.

**Focused checks.** A mocked browser reply kept embedded HTML inert and
downloaded a Markdown report. Server tests cover local request boundaries,
changed previews, reference consistency and clean diffs. No model benchmark
was run. The dashboard serves a single selected root, keeps reports in the
current page and requires a loopback Ollama host. Large repositories still
pay for directory scans. Decide whether persistent local reports are useful
after trying the flow. Next, address practical friction from regular reviews.

## Dashboard · Saved reviews

**Decision.** Save findings only on request in browser storage. Keep the newest
20 per repository root and browser origin. The server supplies a stable key
derived from the resolved root. When a developer changes the zero divisor
and reruns a whole-file review, the old and current reports can appear together.
The preview fingerprint covers code, scope, filename and supplied references.
Users can compare and delete reports without making another Ollama request.

**Evidence.** Chrome with the live dashboard and mocked review replies showed
no writes before consent, persistence after reload, side-by-side comparison,
inert HTML text and deletion. The dialog fit a 375-pixel viewport. All 59
trusted tests passed with Inspector, including the workspace identifier check.
Ruff, JavaScript syntax and Git whitespace checks passed. No live model run.

**Limits.** The browser profile can expose saved replies, including code quotes.
The original source is not archived. Changing ports or moving a checkout changes
the key. Stored reviews cannot establish whether a fix works. Next, decide
whether users need a way to mark individual findings for follow-up.

## Dashboard · Vue and Pinia migration

**Decision.** Keep the two-column review screen, local Python API and browser
history format. Move editable JavaScript, Vue components, Pinia stores, styles
and tests to frontend/. Vite builds the three assets Python serves. Bootstrap
handles responsive columns and utilities. Explanations under the scope buttons
describe the difference between a full review and a Git diff. Developer notes
in frontend/README.md follow the division-by-zero example from file selection
to model response and optional save.

**Live checks.** Chrome loaded the built page from Python, selected the example
and showed its two lines. A clean Git diff disabled review. Editing the dashboard
server showed highlighted additions and deletions. The references switch found
README passages for app/config.py. The layout stacked at 375 pixels. No live
inference or model evaluation was needed for this interface change.

**Simulated replies.** Chrome with a mocked review showed a pre-migration record
beside the current report, escaped script tags, restored an explicit save after
reload, downloaded Markdown and cleared the report on a new selection. Three
Node tests cover review state, denied reads, clean diffs and local history.
All 59 Python checks passed with Inspector enabled, including the asset routes
and original loopback access policy. A clean npm install, Vite build, three
frontend tests, Ruff and Git whitespace checks passed.

**Limits and next step.** A fresh checkout needs npm ci and a build before
starting the dashboard. The watcher requires a browser refresh. The source
viewer highlights common Python tokens and does not parse the language fully.
Saved reports remain browser-specific. Next, decide whether to let a developer
mark a finding for follow-up across reviews. Model experiments remain paused.

## Follow one review

With the development environment installed and local Ollama running, try

```sh
source .venv/bin/activate
python -m app.main examples/buggy_code.py
```

1. Python packaging declares the runtime and development dependencies.
   The CLI locates the repository and asks MCP for examples/buggy_code.py.
   The server checks the path, limits the read to 20,000 bytes by default
   and decodes UTF-8. A denied read stops the review. Standalone files
   outside repositories use the original local reader.
2. Configuration reads the host, model, timeout and size limit from the
   environment at import time. The Ollama adapter rejects blank input and builds
   a system message with review rules and a user message containing the path
   and source. Keeping the SDK here lets tests replace chat with a mock.
3. Temperature 0.1 favors more predictable token choices. The 8,192-token
   context budget covers instructions, source and output. Byte limits only
   approximate token usage. A file can pass validation and still crowd out
   the response.
4. The adapter rejects empty replies and translates model and connection
   errors. The CLI prints UNVERIFIED above the review or exits with status 1
   on handled errors.

## Review evidence

The earlier run and the repeat run both passed 9 tests and Ruff. The earlier
Git whitespace check passed. Mocks check file handling, CLI behavior, request
construction and empty responses. The prompt asks the model to ignore embedded
instructions. Resistance to prompt injection remains unmeasured.

On 2026-12-24 the local qwen2.5-coder:7b review took 111.57 seconds end to end.
It identified division by zero in buggy_function but omitted the precise
reference (`examples/buggy_code.py`, line 2). The comment names the exception,
so this run gives limited evidence of independent detection.

The proposed repair checks whether x is zero. For x = 10 it still evaluates
10 / 0 because the denominator is always zero. The generated tests and repair
were never executed. The finding remains unverified.

## Future demonstrations

- **3 · Retrieval** — Compare text search results with expected documentation
  references. Use missed references and local resource costs to decide whether
  to add embeddings.
- **4 · Evaluation** — Compare labeled buggy and correct cases over repeated
  runs. Report detection, false positives, test usefulness, latency and
  consistency. Require user approval and isolation for untrusted execution.
- **5 · Portfolio** — Publish a reproducible demo, architecture diagram,
  evaluation results and a failure analysis with before-and-after measurements.
  Tie résumé claims to recorded results.
