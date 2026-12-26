# RepoGuard AI roadmap

**Current work: Phase 4 · deterministic validation.** The CLI can link narrow
checks to model findings. The first live milestone is a repeatable, approved
container run with both a failing example and a clean control.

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
| 4 · Validation | Opt-in whole-file JSON, exact Ruff F821 matching and one approval-gated pytest probe | Real Ruff checks and a local model review exercised static validation. Container behavior was simulated in tests. |

## Next within Phase 4

The [live walkthrough](docs/demo.md) follows a name change from a dashboard
diff to a separate CLI report. Qwen cited the intended rule and overlooked a
definition. Ruff supplied independent evidence for one identifier on line 2.
The [evaluation record](docs/evaluation.md) keeps this demonstration separate
from the older hand-labeled runs. The fixed retrieval corpus protects benchmark
labels when docs change. Recheck live prompt references after editing this
project's README or architecture guide.

1. **Exercise the isolation boundary.** With explicit approval and a trusted
   local image, compare the approved two-line division fixture with a nonzero
   control. Record image ID, source digest, observed output, resource limits and
   removal. Check that a stale digest prevents startup. The last local check
   found the Docker daemon unavailable.
2. **Check what the evidence proves.** Compare the two reports for input 10.
   Require a successful process and the expected observation. A timeout, missing
   dependency or cleanup error must remain a failure. Decide whether the single
   input is useful enough to justify another narrowly reviewed scenario.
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
