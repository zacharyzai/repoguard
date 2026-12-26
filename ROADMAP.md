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
addition. Independent reviews cannot establish cross-file behavior. The next
proposal, pending approval, is to run Ruff before model inference and keep its
diagnostics separate from model suggestions.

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

1. Decide how to retain per-run configuration, timing and removal evidence
   before relying on the CLI alone. A creation timeout can leave a container
   with no ID available to the caller. The audit observed normal cleanup only.
2. Decide whether this one input justifies further runtime work. Other source
   shapes and generated tests remain outside this approval.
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
