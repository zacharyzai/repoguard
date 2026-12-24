# RepoGuard AI learning roadmap

**Active phase 2 · Repository inspection.** The user approved moving forward.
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
untested. No model participated in inspection. Before starting Phase 3, confirm
the retrieval plan with the user. The first decision is which local documentation
would help explain an edit and how much fits alongside the diff.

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
