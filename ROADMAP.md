# RepoGuard AI roadmap

**Phase 4 · isolation milestone completed for the approved pair.** The fixed
pytest probe distinguished a zero divisor from a nonzero control in two
disposable containers. The result applies only to the approved input and image.

[Architecture](docs/architecture.md) · [Measurements](docs/evaluation.md) ·
[Historical decisions and run notes](docs/engineering-log.md)

## Decisions so far

| Area | Shipped | Evidence and open limits |
| --- | --- | --- |
| 1 · Local review | Python CLI and local Ollama adapter | A live review spotted division by zero but suggested a broken repair. The example comment named the exception. |
| 2 · Repository access | Four read-only MCP tools, working file and HEAD comparison | Real subprocess and external Inspector checks exercised reads, diffs and denied paths. Git-ignored files can still be visible. |
| 3A · Retrieval | Opt-in keyword search over seven approved paths with physical line ranges | On 30 development queries, precision@3 was 0.411 and recall@3 was 0.983. Independent projects remain unmeasured. |
| 3A · Review experiments | Paired prompts, labeled inputs, strict scoring and separate citation checks | All 18 answers in the six-edit prompt comparison were inconclusive or invalid. Keep the ordinary review prompt. |
| Dashboard · delivered early | Local Vue preview, diff, reference selection and saved reports | Saved history lives in the browser. The dashboard presents unverified prose. |
| 4 · Validation | Whole-file JSON, exact Ruff F821 matching and one approval-gated pytest probe | Real Ruff checks and two live Docker runs. Fault handling was tested with simulated responses. |

## Phase 4 isolation result

After Docker Desktop started, the fixed socket responded. The developer
approved the exact source digests and local image ID for one run each. The
[control](tests/fixtures/validation/division_control.txt) changes only the
divisor digit in the [test literal](tests/test_validation.py#L13).

| Input | Observation | Wall time including removal |
| --- | --- | ---: |
| 10 divided by 0 | ZeroDivisionError, verified | 0.640 s |
| 10 divided by 2 | Normal return, exception not reproduced | 0.689 s |

Each container exited 0 and a separate lookup confirmed its removal.
The [audit](docs/evaluation.md#phase-4-isolation-audit) records image identity,
digests, markers, effective limits and the distinction between the external
audit and the built-in checks. A normal return alone cannot establish that the
quotient was correct.

**Offline evidence.** Missing and stale approvals made zero Docker calls.
Simulated creation, startup, dependency, timeout, inspection and cleanup
failures all returned Validation failed. The trusted suite passed 96 Python
checks with Inspector and three frontend tests. The frontend build, Ruff
and Git whitespace checks passed.

## Phase 4 · repository-wide change review (proposal 1)

**Decision.** `repoguard --changed` compares saved Python files to HEAD.
When a developer stages division by 3 and then saves division by 0, Python
requests the final diff from MCP. The model sees the committed 2 changing
to 0. It receives no intermediate 3. A per-path summary exposes skipped
files and errors. Partial coverage exits 1. The model cannot choose paths.

**Live tools, no inference.** In this checkout, `--changed --retrieve` previewed
three edited Python files, skipped two new paths and reported zero failures.
The preview exited 1 for those skips. The three comparison patches still
selected only the validation rule at line 3 after the README changed.

**Trusted checks.** Real temporary Git workspaces and a local MCP subprocess
exercised staged and unstaged edits, denied reads and reference previews.
Mock Ollama calls checked per-file inputs and continuation after a model error.
An initial regression wrapped a denied single-file read in an exception group.
Decoding the result outside the session restored the original error contract.
The default suite passed 110 checks with the optional Inspector skipped.
The opt-in run passed all 111 checks including the external MCP Inspector.
Ruff and Git whitespace checks passed. No live model accuracy was measured.

**Limits.** Git names are enumerated up front. The CLI requests comparisons
sequentially, including for tracked candidates that turn out to be unchanged.
Large repositories can take time. A move across paths is a deletion plus an
addition. Independent reviews cannot establish cross-file behavior. Proposal 2
uses this existing comparison path to identify static diagnostics per file.

## Phase 4 · Ruff before inference (proposal 2)

**Decision.** Run isolated Ruff JSON checks for F, B and S before Ollama in
ordinary reviews, the dashboard, whole-file validation and batch reviews.
For example, a developer replaces a guard parameter with an undefined name.
Ruff supplies F821, its location and message even if Qwen overlooks it. Python
labels the observation `tool-detected` and the AI response `model-suspected`.
The model sees the same review input and selected references as before.
Whole-file validation reuses the digest-matched result. Only the specific
undefined-name check can receive static verification. B and S diagnostics
remain observations. A tool failure is reported separately from zero matches.

**Real tools.** Ruff on inert text reported B006 for a mutable default on
line 1, S101 for an assertion on line 2 and F821 for the unbound name in that
assertion. A real Git/MCP comparison removed a binding and found F821 on
line 10 outside the diff. An unrelated existing diagnostic was suppressed.
The patch returned to the caller omitted both unchanged lines. The browser
bundle built successfully and all three frontend tests passed.

**Simulations and checks.** Mocked Ollama requests confirmed ordering, separate
provenance and recovery of local evidence when the model failed. Simulated
Ruff timeouts and invalid output stayed explicit failures. No live Qwen run or
accuracy comparison was performed for this change. The Inspector-enabled
Python run passed 121 tests. Ruff and Git whitespace checks passed.

**Regression caught during documentation.** The first README example reused
the comparison fixture's guard. Keyword search supplied extra README passages
and the paired-input assertion failed. A price typo now demonstrates the same
diagnostic. Rechecking the three real retrieval queries yielded only the rule
on line 3. The historical live model numbers remain unchanged.

**Limits and next step.** The HEAD comparison matches equal lines by relative
position in matching blocks plus column, rule and message. Rewritten lines can
make old warnings appear new. A rule hit alone cannot establish exploitability
or reachability. Should a security warning count if the code path is unreachable?

## Phase 4 · paired change benchmark (proposal 3)

**Decision.** Keep tool observations and model suspicions separate. When a
developer changes a discount calculation from subtraction to addition, Python
compares the full versions with Ruff and sends only an anonymous patch to
local Qwen. In the live run Qwen matched the arithmetic defect and line 3,
while Ruff stayed quiet. On the related safe rewrite Qwen gave an unusable
answer. Keep that failure in the denominator.

**Live measurements.** The [paired experiment](docs/evaluation.md#paired-change-benchmark)
used 16 hand-labeled regressions and 16 controls. One Qwen request per change,
real local Ruff on both texts and a combined view reusing both outputs.
The [case records](evaluations/change_run.jsonl) retain individual times.

| Mode | Exact bug and line | False alarms | Explicit unknown | Invalid | Median seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ruff | 8/16 | 1/16 | n/a | 0/32 | 0.0369 |
| Qwen | 5/16 | 3/16 | 0/32 | 17/32 | 3.2028 |
| Either reviewer | 11/16 | 3/16 | 0/32 | 15/32 | 3.2368 |

**Bad outcomes.** Qwen classified no safe case correctly. Thirteen controls
were invalid and three raised alarms. Both reviewers missed the literal zero
divisor. Ruff correctly spotted an assertion behind an existing check, but the
edit preserved the required behavior. Count this as a regression false alarm.
The combined mode adds three localized hits and two false alarms to Ruff.
One run on related synthetic cases with a constrained prompt cannot establish
production accuracy. Keep the experiment separate from ordinary CLI behavior.

**Trusted checks.** All 138 Python tests passed with the external Inspector
enabled. The scoring tests use artificial predictions, mocked model transport,
an offline Ruff run and recalculation of the stored measurements. The live
numbers above come from local tools and inference only. The fixture texts
never ran. Ruff and Git whitespace checks passed.

**Open question.** How often would an independent reviewer accept the defect
labels and target lines? Review the unusable outputs on fresh controls before
adopting any quality gate. The paired benchmark used no model-directed reads.

## Phase 4 · bounded read-only context loop (proposal 4)

**Decision.** An operator who changes an invoice calculation can opt into
`--agent --allow-read pricing.py billing.py`. Only the CLI offers this mode.
Ruff still checks the selected target first. Python checks local Ollama's
advertised capabilities and offers a single read schema with the developer's
one or two approved paths. The model can answer immediately. If it asks for
the helper, Python validates the exact request and gives the fixed MCP reader
the path. The next model turn gets untrusted helper text. At most two distinct
reads and three chat calls are possible. See the [example](README.md#follow-a-call-into-an-approved-helper)
and [trust boundary](docs/architecture.md#bounded-helper-reads).

**Live evidence.** Local Qwen2.5-Coder 7B advertised tools. On a synthetic
invoice example, the initial prompt elicited a one-turn answer with no read.
After clarifying when to inspect a dependency, the service returned a bare
JSON request as prose. The first adapter displayed that request as the review.
We accepted a single complete JSON envelope through the same permission gate
as native calls. On the subsequent CLI run, Ruff showed zero diagnostics
on the target, the first turn requested the permitted pricing helper, real
MCP returned its text, and turn two flagged a possible zero-quantity division.
The report stayed UNVERIFIED. Neither fixture nor any suggested test ran.

**Mocked decisions and real access checks.** Simulated transport covered
immediate answers, native and JSON calls, unsupported models, repeated names,
multiple calls, extra arguments, unauthorized paths and the context ceiling.
Real MCP subprocesses read two inert helpers in response to mocked requests
and denied a symlink. The three-turn path was exercised with simulated decisions.
The trusted Python suite passed 186 checks with the optional Inspector skipped
and all 187 with Inspector enabled. Ruff and Git whitespace checks passed.

**Limits and open question.** The trace proves which reads succeeded. It cannot
prove Qwen used them correctly. The example explicitly encouraged inspection.
The live result does not establish native call reliability, spontaneous discovery
or an accuracy gain. Large inputs can exceed the 6,144-byte request budget.
An approved file may contain secrets or change between reads. The developer
controls that scope. Would the model request a guard on its own and withdraw
a false alarm when the helper already handles zero?

## Phase 4 · proposal 5 · opt-in staged warnings

The combined review raised three false alarms on 16 safe edits with 13
unusable control replies. Keep AI out of the hook. The optional README hook
always permits commits and leaves installation to the developer.

**Live screening.** Isolated Ruff 0.17.8 passed the preselected F821 threshold
with 0/76 false alarms (16 reused and 60 fresh controls), 12/12 exact target
names and lines, zero failures and 25.5 ms median per comparison excluding Git.
[Screening details](docs/evaluation.md#staged-warnings). Real temporary Git
tests distinguished staged bytes from working edits. Simulated Ruff failure
produced incomplete status and failed eligibility.

**Open question.** How often will developers dismiss warnings on real edits?
The synthetic sample and file-wide name suppression limit generalization.
Next, collect voluntary observations before considering a blocking policy.

## Remaining questions within Phase 4

**Retrieval benchmark maintenance · proposal 0.** The frozen labels still
resolved before migration. All 35 queries and 38 labels (26 distinct references)
mapped back to their original evidence after switching to path plus unique
full-line text. For example, when a developer removes the whitespace check
and a paragraph moves above its rule, the evaluator now follows the rule.
Deleting or duplicating its text requires human review. This protects the score
from silent line shifts. It cannot establish whether a rule is relevant.

**Offline rerun, no model.** Precision@1 1.000, precision@3 0.411, recall@3
0.983, MRR@3 1.000, 5/5 correct abstentions and 47/47 exact citations matched
the baseline. Median retrieval took 1.789 ms and mean 1.963 ms in this run.
The trusted suite passed 102 tests including Inspector. New synthetic fixture
checks cover movement, wrapped rules, ambiguity, missing paths and blank text.
Ruff and whitespace checks passed. Five tracked Python bytecode files still
need developer removal from the index. Existing ignore rules cover new copies.

The [live walkthrough](docs/demo.md) follows a name change from a dashboard
diff to a separate CLI report. Qwen cited the intended rule and overlooked a
definition. Ruff supplied independent evidence for one identifier on line 2.
The [evaluation record](docs/evaluation.md) keeps this demonstration separate
from the older hand-labeled runs. The fixed retrieval corpus protects benchmark
labels when docs change. Recheck live prompt references after editing this
project's README or architecture guide.

1. **Phase 4 runner recovery.** A developer approves the SHA-256 fingerprint
   of the two-line fixture and supplies a trusted image ID. The CLI records
   Docker timings and checks ownership before sending the approved bytes.
   A zero-division marker needs a clean exit and confirmed removal for Verified.
   Simulated failures cover lost IDs, interruption and failed cleanup.
   Earlier live evidence covers the original fixture pair only. Next, check
   recovery with a separately approved live run. How long should pending
   records survive temporary directory cleanup?
2. Keep one fixed scenario. Empty, boundary and invalid inputs need explicit
   function contracts and controls before a registry would help. Each addition
   needs a reviewed harness, source grammar, expected observation, scenario
   approval bound to source digest and immutable image, and a safety review.
3. **Measure the next change on fresh examples.** Include nonblank inputs,
   equivalent edits and missing helpers. Report inconclusive and invalid answers
   alongside detections and false alarms. Keep live model runs separate from
   mock tests and label any overlapping development examples.

## Deferred decisions

- Revisit retrieval vocabulary after collecting misses from other repositories.
  The current benchmark cannot establish the value of embeddings.
- Reconsider dashboard evidence display after verifying the isolated path.
  A saved model report can go stale when the reviewed bytes change.
- Keep generated repairs and tests outside the execution path. Any expansion
  needs a new safety review and approval before changing the execution boundary.

Project checks for proposal 5 passed with 192 pytest tests and one optional
MCP Inspector skip. Ruff and Git whitespace checks passed.

### Phase 4 follow-up to proposal 3

Keep the two-stage reviewer experimental. When a developer triples crate
charges, local Qwen traced two crates from four to six and identified the
changed helper line. The [live pilot](docs/evaluation.md#phase-4-paired-review-pilot)
measured 3/5 to 4/5 exact hits and 5/5 to 1/5 false alarms, with median
latency rising from 3.27 to 32.46 seconds. Both arms guessed on both missing
helpers. Offline tests check response parsing and paired inputs. The small
sample leaves the effect of extra output fields open. Next compare matched
judgment schemas on fresh examples with independent adjudication.

### Phase 4 cross-repository transfer pilot

A developer admits uppercase CSV names by lowercasing the suffix before
comparison. Python retrieved the lowercase rule for the patch, but local
Qwen returned an invalid reply. The [48 live reviews](docs/evaluation.md#live-transfer-results)
yielded 23 invalid responses. All three exact hits involved the same API
name error. Isolated Ruff identified all three unique undefined names.
Keep model findings advisory. The temporary Git fixtures cover small Python
edits and lack independent human adjudication or runtime evidence. Next obtain
blind second labels and assess fresh externally authored changes. Whether
requirement retrieval improves semantic judgment remains open.

### Phase 4 bounded helper evaluation

When a developer approves scale.py, guided Qwen can discover that scale(0)
divides by zero. The [live paired run](docs/evaluation.md#bounded-helper-selection)
found 4/6 exact choices guided and 3/6 neutral. Neutral skipped all four needed
reads. Guided made two unnecessary reads. Keep the current opt-in prompt and
three-turn limit. Scope each helper server to the selected path. Six scripted
denials passed across both response formats. One small pass leaves reliability
open. Next repeat on independent fixtures and measure grounded citations.

### Phase 4 CI and distribution checks

When a developer changes the Vue dashboard, Vite writes dashboard.js and
the other assets. The source archive previously omitted this build output.
Include it explicitly and check the installed wheel outside the checkout.
Local Python 3.14 passed 223 tests with one optional Inspector skip. Node 24
passed three tests and built the UI. The installed commands and assets passed
locally. Hosted Linux evidence for Python 3.11 through 3.14 is pending.
Next inspect the first authorized Actions run. Review the lockfile audit
findings separately. Live model quality and runtime isolation remain local.

### Phase 4 structured response diagnosis

When a developer makes an equivalent access edit, Qwen can report a defect
at line zero. The strict parser rejects the location. The [local replay](docs/evaluation.md#qwen-structured-response-diagnostics)
found 10 zero-line and seven out-of-range alerts among the 17 invalid results.
Historical raw answers are unavailable. Simpler generation matched the
baseline. Enforcing legal line choices flagged all 16 safe edits and all four
fresh controls. Keep the production reviewer unchanged. Offline tests exercise
diagnostics and scoring. Next check safe judgments and justified abstentions
on independently labeled edits before reconsidering output constraints.

### Phase 4 local model size pilot

When a developer adds a discount instead of subtracting it, 7B identified
the regression and 3B cited a nonexistent line. The [live pilot](docs/evaluation.md#m3-model-size-pilot)
found 1/4 exact hits at 3B and 2/4 at 7B with all safe responses invalid.
3B used less memory and answered faster. Keep 7B pending evidence. One
battery-powered pass leaves order and swap effects open. Await approval
before testing all 32 historical changes and 12 frozen new changes.

### Phase 4 size pilot failure analysis

When a developer rewrites discount subtraction equivalently, neither local
model returned a usable safe verdict. The [controlled replay](docs/evaluation.md#qwen-size-pilot-failure-diagnosis)
reproduced eight zero-line alerts and three impossible locations. The original
schema helped 7B parse successfully. Doubling the cap changed no decision.
Keep the 96-token reference for comparison. Offline tests cover classification
and paired scoring. Missing original text limits causal conclusions. Check
explicit safe decisions on separate development controls before fresh inference.

### Phase 4 verdict-first development check

A developer reverses the operands of an equivalent integer cutoff. Both
explicit reviews claimed a behavior change on the right line. The
[live comparison](docs/evaluation.md#verdict-first-on-fresh-development-edits)
raised usable responses from 2 to 7 for 3B and 5 to 8 for 7B out of nine each.
Neither abstained on missing helpers. Keep the production prompt and model.
Offline tests cover nullable fields and actual changed rows. A single author
reviewed the explanations. Next isolate verdict-only behavior on new controls
and seek independent labels before scaling.

### Phase 4 comparison observations

A developer changes a gate to exclude its lower endpoint. The standalone
[integer predicate check](docs/evaluation.md#phase-4-integer-comparison-pilot)
reports the exact value and both outcomes. Offline checks matched 7/7 changes
with witnesses, 8/8 equivalences and 9/9 unsupported pairs on newly authored
inputs. Keep this opt-in and separate from Ruff and AI. No model or runtime
trial was involved. Exact integer types remain an assumption. Next investigate
whether reviewers can reliably pair predicates and establish integer types
before considering any normal review integration.

### Phase 4 dashboard design resources

When a developer renames a variable and misses one reference, keep the Ruff
line and the model's unverified explanation distinguishable. Three local
[Codex skills](docs/frontend-skills.md) are available for later dashboard
work. Inspection confirmed the Vue catalog and component review references.
Visual work awaits a separate request. Next check the current review panel
with long synthetic diagnostics and keyboard navigation. Which evidence is
hardest to locate remains open.

### Phase 4 dashboard design audit

When a developer renames a guard input incorrectly, patch row 6 can correspond
to source line 2. The [frontend plan](docs/frontend-audit.md) prioritizes true
source locations and separate tool and model evidence. Source inspection and
two existing screenshots establish the layout risks. Three Node tests passed
with simulated responses and storage. Browser behavior and visual acceptance
remain open. The API supplies no individual verified verdict. Next review
the four proposed screens with the developer before any implementation.

### Phase 4 · Vue review workspace

A developer changes the divisor to an unbound name on line 2. The dashboard
keeps the existing preview fingerprint and uses Ruff's new-file location to
focus that line in the patch. [Dashboard navigation](frontend/README.md#dashboard-navigation)
keeps tool evidence separate from unverified model suggestions in the
workspace, history and exports. One local repository is available per server.
Keep Vue, Pinia, the production API and the build contract. The evidence guide
explains CLI outcomes. Live health and per-claim verdicts remain unavailable.

- Local integration used the built dashboard, trusted local Python server,
  disposable example workspaces and Chromium. A Ruff F821 link reached new
  line 2. With the model endpoint deliberately unavailable the static result
  survived and the report displayed Partial. Stale input blocked the run.
  Browser checks covered references, history comparison, deletion, Markdown
  download, navigation, reduced motion and widths from 320 to 1440.
- Offline checks passed 12 Node tests including simulated API and storage,
  the production build, 294 Python tests with one optional Inspector skip,
  Ruff and Git whitespace checks. No inference or runtime validation ran.
- Next check keyboard and screen reader use on a long diff in Safari. Does
  the new evidence grouping help a developer distinguish a rule from impact?

### Phase 4 · Dashboard browser QA

- Removed the decorative waiting illustration, raised preview errors above
  the mobile editor, darkened secondary text and limited long list titles to
  two lines. Escape now brings the originating finding back into view.
- Live local Chromium against Python, 320–1440 px. An undefined name on
  line 2 produced Ruff F821. A separate local 7B response remained unverified.
  With Ollama disconnected the report retained diagnostics and showed Partial.
  Checked navigation, history, Markdown download, keyboard wrapping, empty
  references, oversized preview recovery UI and scrolling a 1,028-row diff.
- Browser fixtures stressed long prose and diagnostics. Inconclusive and
  failed validation are guide definitions only. No runtime checks ran.
  Node 12 passed, build passed, Python 294 passed with optional Inspector
  skipped, Ruff and whitespace checks passed.
- Next verify Safari with VoiceOver. Can users identify similarly named
  files in the narrow native picker before running a review?
