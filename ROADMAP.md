# RepoGuard AI learning roadmap

**Active phase 1 · Local review.** Implementation and smoke test complete.
Next, explain the failed repair below in your own words. Ask for explicit
confirmation before moving to Phase 2.

## Follow one review

With the development environment installed and local Ollama running, try

```sh
source .venv/bin/activate
python -m app.main examples/buggy_code.py
```

1. Python packaging declares the runtime and development dependencies.
   The CLI accepts one file, checks that it exists and has a Python suffix,
   checks the default 20,000-byte limit and decodes UTF-8. It reads the example
   as text. Predict whether a whitespace-only file reaches the chat API.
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

## Evidence and exercise

The earlier run and the repeat run both passed 9 tests and Ruff. The earlier
Git whitespace check passed. Mocks check file handling, CLI behavior, request
construction and empty responses. The prompt asks the model to ignore embedded
instructions. Resistance to prompt injection remains unmeasured.

On 2026-12-24 the local qwen2.5-coder:7b review took 111.57 seconds end to end.
It identified division by zero in buggy_function but omitted the precise
reference (`examples/buggy_code.py`, line 2). The comment names the exception,
so this run gives limited evidence of independent detection.

**Exercise.** Trace the proposed repair for x = 10 and x = 0 on paper.
It checks whether x is zero and still returns x / 0 for nonzero inputs.
Which operand controls the failure? What requirement would you need before
choosing a replacement denominator? The generated tests and repair were never
executed. Keep the finding unverified.

**Interview question.** How would you measure bug detection separately from
repair correctness when the model can identify a defect and repeat it in a fix?
Record your answer here after discussing it.

## Future demonstrations

- **2 · MCP** — Inspect a local Git repository through a read-only MCP client
  and server. Demonstrate a permitted read and rejection of a path outside the root.
- **3 · Retrieval** — Compare text search results with expected documentation
  references. Use missed references and local resource costs to decide whether
  to add embeddings.
- **4 · Evaluation** — Compare labeled buggy and correct cases over repeated
  runs. Report detection, false positives, test usefulness, latency and
  consistency. Require user approval and isolation for untrusted execution.
- **5 · Portfolio** — Publish a reproducible demo, architecture diagram,
  evaluation results and a failure analysis with before-and-after measurements.
  Tie résumé claims to recorded results.
