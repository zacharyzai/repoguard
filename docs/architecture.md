# Architecture and trust boundaries

[Run the example](../README.md#demo-one-typo-two-reviews) ·
[How we score a review](evaluation.md) · [Decisions](../ROADMAP.md)

Changing one identifier in a guard can break the function before the rule
about blank input even matters. RepoGuard separates three questions. What
changed? What did the author intend? What evidence supports the reported bug?

## One edit across two requests

```mermaid
sequenceDiagram
    actor Dev as Developer
    participant P as Python
    participant M as MCP server
    participant R as Markdown reader
    participant Q as Local Ollama
    participant V as Validator
    Dev->>P: Preview Git diff with references
    P->>M: get_git_diff(review.py, checks=true)
    M->>M: Run Ruff on HEAD and working text
    M-->>P: Patch, hashes and static observations
    P->>R: Search additions and removals
    R-->>P: Blank input rule, physical line 3
    P-->>Dev: Diff, references and preview fingerprint
    Dev->>P: Run review
    P->>M: Refresh checked diff
    M-->>P: Recomputed patch and evidence
    P->>P: Compare preview fingerprint
    P->>Q: Diff and untrusted reference text
    Q-->>P: Unverified prose
    P-->>Dev: Separate tool observations and model suspicions
    Dev->>P: CLI --validate --context review.py
    P->>M: read_file(review.py)
    M-->>P: Current whole file
    P->>R: Search current text
    R-->>P: Bounded passages, possibly empty
    P->>V: Run Ruff on the whole file first
    V-->>P: Diagnostics and reviewed digest
    P->>Q: File, references and response schema
    Q-->>P: Candidate findings
    P->>V: Identical file text and parsed candidates
    V->>V: Reuse the pre-inference diagnostics for this digest
    V-->>Dev: JSON with per-finding evidence via CLI
```

The CLI takes a fresh snapshot. A dashboard preview hash guards against stale
UI requests. A CLI report's SHA-256 identifies the UTF-8 text used for its
checks. Compare the source again if a developer saved another edit between runs.

## Who chooses the tools?

[The CLI](../app/main.py) and [dashboard server](../app/dashboard.py) choose the
operation. [The MCP client](../app/mcp/client.py) starts an isolated-mode Python
subprocess over standard input/output, performs the MCP handshake and calls a
named tool. Python isolated mode reduces import-path surprises. The subprocess
runs with the user's permissions. Its access policy comes from
[the repository implementation](../app/mcp/repository_tools.py).

| Tool | Input | Returned evidence |
| --- | --- | --- |
| `list_files` | Fixed repository root | Eligible Python paths |
| `get_repository_structure` | Same root | Tree grouped by folder without source bodies |
| `read_file` | Repository-relative path | Bounded UTF-8 text |
| `get_git_diff` | Path tracked at HEAD | Unified diff, including staged and unstaged edits |

The server checks membership and refuses hidden components, links, traversal
and nested Git repositories. Each eligible version and the diff must fit the
size limit. Git supplies raw committed objects. Python builds the diff without
invoking repository diff drivers. A clean diff skips inference. A standalone
CLI file outside a Git workspace uses a separate direct reader with fewer
repository checks. References and Git comparisons need a Git workspace.

For an external MCP client, configure the absolute installed Python executable
with arguments `-I -B -m app.mcp.server /absolute/git/root`. Anyone controlling
that client can request eligible source under the selected root, including
visible ignored or untracked Python files. Inspect the root before sharing it.
Ollama receives selected text and has no MCP client or command interface.

## Bounded helper reads

The normal reviewer uses one request. In the opt-in CLI mode, the developer
grants access by name, Python controls the conversation and the local model
chooses whether to ask for a read. MCP is the Model Context Protocol, the
local channel between Python and the repository reader. A model request is
data for Python to check. No repository tool is installed inside the model.

```mermaid
sequenceDiagram
    actor U as Developer
    participant P as Python controller
    participant O as Local Ollama
    participant M as Local MCP
    U->>P: Select billing.py and approve pricing.py
    P->>M: Read target or request checked diff
    M-->>P: Bounded text and diff evidence when selected
    P->>P: Complete Ruff preflight
    P->>O: Check advertised capabilities
    O-->>P: tools supported
    P->>O: Target, optional rules, approved names and read schema
    opt Missing evidence affects the verdict
        O-->>P: Request read_file for pricing.py
        P->>P: Check exact path, arguments and limits
        P->>M: read_file with the approved path
        M-->>P: Current helper text or denial
        P->>O: Append untrusted tool result on the next turn
    end
    O-->>P: Final review prose
    P-->>U: Read trace and unverified suspicions
```

The [controller](../app/review_loop.py) offers only `read_file`. It fixes
the root and dispatches through the existing isolated MCP client. Each read
uses the working tree at request time. Hidden components, traversal, nested
repositories, symlinks, unsupported files and oversized reads remain subject
to the normal server restrictions. Operator-approved names can include
visible untracked or ignored files. Only the permitted names are announced.
An optional reference search still has its own independent Markdown policy.

The [Ollama adapter](../app/llm/ollama_client.py) checks loopback and advertised
tools before sending source. The client disables environment proxies and HTTP
redirects. Use a trusted local daemon and local model. The adapter accepts a
single native call or an entire JSON message of the form
`{"name":"read_file","arguments":{"path":"pricing.py"}}`. It rejects extra
arguments and multiple calls. Plain text or Markdown mentioning a tool cannot
trigger a read. Python rebuilds accepted calls from known fields, discards
intermediate prose and sends JSON tool data with angle brackets escaped.
The policy still applies if a comment attempts to override it.

**Budget.** The three chat calls include the final answer. A capability query
does not run inference. The third turn and any turn after the approved list
is exhausted offer no tools. Each path can be read once. The adapter checks
the serialized messages and tool schema against 6,144 UTF-8 bytes per request
with an 8,192-token model window and 1,024-token output cap. This conservative
proxy can reject otherwise eligible files. Oversize data stops the next call
without silently trimming source. Network and tool failures stop the loop.

The trace records the turn, requested relative path and byte count after a
successful read. It omits contents and private reasoning. The helper may change
between reads. Prompt injection can still influence which approved paths are
selected or what the model says. The result establishes access, not correctness.
There is no agent access to Ruff configuration, the validation probe or Git
commands. Dashboard and ordinary review requests offer no model-directed tools.

## Retrieval and inference

1. [The loader](../app/rag/document_loader.py) reads up to seven explicit
   Markdown paths under the same root. It allows 32 KiB per document and
   128 KiB total including overflow checks. It skips unsafe paths, malformed
   UTF-8, NUL bytes and oversized documents. See `DOCUMENTS` for the exact
   allowlist. This architecture guide and the README are eligible. The
   experiment log, evaluation guide and benchmark corpus are outside that list.
2. [The ranker](../app/rag/retriever.py) considers the whole file or both sides
   of changed lines inside diff hunks. Deleted text can identify a missing
   guard. It splits identifiers, normalizes a small alias set and counts unique
   shared terms. Short specific terms may match alone. Most matches need two
   terms. Ties prefer fewer distinct terms, then path and line.
3. Wrapped passages span up to four contiguous physical lines. Blank lines,
   headings and new list items separate passages. The top three distinct
   qualifying results carry inclusive line references. Changes to live Markdown
   can change results. The frozen evaluation corpus stays separate.
4. [The context builder](../app/rag/context_builder.py) serializes complete
   records as JSON lines. It drops records that exceed the byte budget, keeping
   source intact. With no suitable records the ordinary review proceeds without
   them. `--retrieve` stops here. Keyword overlap can miss unfamiliar terms.
5. [The adapter](../app/llm/ollama_client.py) sends instructions separately from
   user data. Source, paths, references and output remain untrusted. The prompt
   asks Qwen to cite supplied requirements. A rule describes intended behavior.
   The code determines whether a path is reachable. Prompt-injection resistance
   has yet to be measured.

| Setting | Default | Effect |
| --- | --- | --- |
| `REPOGUARD_MODEL` | `qwen2.5-coder:7b` | Local Ollama model tag |
| `OLLAMA_HOST` | `http://localhost:11434` | Changing this can send code off-device |
| `REPOGUARD_OLLAMA_TIMEOUT` | 120 seconds | Client request timeout |
| `REPOGUARD_MAX_FILE_SIZE` | 20,000 bytes | Python input limit |
| `REPOGUARD_DOC_CONTEXT_BYTES` | 1,500 bytes | Serialized references, zero disables them |

The adapter uses an 8,192-token context window. Bytes are a rough proxy for the
model's tokens. A permitted input can still leave too little room for a reply.

## Static evidence before inference

For a whole file, Python runs Ruff once on the same UTF-8 text that will
reach Ollama. For a diff, the CLI, batch reviewer and dashboard ask MCP for
`get_git_diff` with `checks=true`. This opts into a JSON envelope containing
the same bounded patch plus the Ruff report. Ordinary MCP clients still receive
the plain patch by default. The server lints the two complete texts already
used to produce the patch. Neither historical file bodies nor Ruff output
are appended to Ollama's request. This keeps the two observations independent.

The [checker](../app/validation.py) uses isolated JSON mode on stdin with
F, B and S enabled, a ten-second timeout per invocation, no cache and no fixes.
It ignores inline suppressions. Paths, arguments and tests cannot come from
a model reply. An incomplete tool check is displayed separately from a clean one.

Consider deleting a definition above an unchanged use. Ruff can flag the use
outside the patch. Python aligns unchanged blocks from HEAD to their current
rows and matches by column, rule and message. It consumes each previous hit
once, so an extra identical occurrence can still appear. This is a textual
approximation. Rewrites and repeated blocks can make correspondence ambiguous.
An unreadable baseline result or invalid HEAD syntax disables newness claims.
The dashboard fingerprints both full versions for checked diffs in addition
to the preview text, path, mode and references.

## What a verified finding means

[Validation](../app/validation.py) accepts at most ten candidates with
`kind`, `line`, `symbol` and `claim`. Invalid fields or unexpected keys abort
the request. Python assigns IDs. The validator checks a specific predicate
chosen from supported kinds. It ignores the prose when deciding the result.

For the [demo](../README.md#demo-one-typo-two-reviews), the report connects
`F1` to the Ruff method. The diagnostic uses a synthetic stdin filename.
The report's path and digest link that diagnostic to the actual reviewed text.
Ruff runs with isolated configuration, ignores inline suppressions and reads
stdin without importing the module. A diagnostic exit and a tool error have
different meanings.

| State | How to read it |
| --- | --- |
| Verified | The rule, line and identifier match F821, or an approved probe observed the specific exception. |
| Suspected | The type lacks a check or awaits permission. |
| Not reproduced | A completed check missed the target or the probe returned normally for this input. |
| Inconclusive | The source failed parsing, a digest or scenario did not match, or observations were ambiguous. |
| Validation failed | A dependency, tool invocation, timeout, protocol or cleanup failed. |

An F821 match leaves the claimed impact, the reachability of the line and any
proposed repair open. The validator runs checks on supplied candidates. If
Qwen returns an empty array, the report has no model findings to evaluate.
Inspect the method records for arguments, time limits, output and errors.
They may include sensitive diagnostics.

## Approved runtime check

The [runner](../app/validation_runner.py) accepts only the two-line division
example with a single literal digit as divisor, an optional trailing comment
and the supported finding location. It checks a digest approved by the user.
The fixed pytest probe calls the example function with 10. A zero-division
exception and a normal return emit different markers. A passing process alone
cannot distinguish them.

**Prerequisites:** a trusted local Docker daemon on the fixed Unix socket and
an already installed, trusted Linux image with Python and pytest, free of secrets.
The [live audit](evaluation.md#phase-4-isolation-audit) checked two approved
fixtures in separate containers and verified removal by ID. The auditor inspected
configuration before starting each process. These extra checks are external
to the runner. Startup, timeout and cleanup faults used simulated responses.

First inspect the whole-file report and the function. If you explicitly approve
the run, set the two variables to the digest you reviewed and the immutable
local image ID, then run from the checkout

```sh
repoguard --validate examples/buggy_code.py \
  --approve-division "$REVIEWED_SHA256" --pytest-image "$TRUSTED_IMAGE_ID"
```

The CLI asks for fresh candidates. A matching candidate and approved source
shape must still pass the gates. A new review can produce different findings.

- Python supplies text over stdin, a fixed test and a fixed entry point.
  There are no repository bind mounts, host credentials, image pulls or
  generated test slots. The runner disables pytest plugin autoloading.
- The container request sets a non-root UID, read-only root, a 16 MiB temporary
  workspace, no network, dropped capabilities and no new privileges. Limits
  request half a CPU, 256 MiB memory, 32 processes and 15 seconds for the
  attached run. Forced removal is attempted even on failure.
- The host trusts its Docker daemon and image to enforce these settings.
  A failed cleanup requires inspection. There is no host fallback. This narrow
  path cannot safely validate arbitrary repositories, generated tests or repairs.

## Dashboard data lifecycle

The bundled Vue UI talks to a loopback-only Python server. A preview fingerprint
covers path, mode, text and serialized references. The server rechecks it before
review, permits one active review and returns unverified prose. Reports are
saved explicitly to browser storage, up to 20 per workspace on that origin.
Changing port or repository path changes the visible history. Another checkout
at the same path can reuse the key. Delete sensitive reports or clear site data.
Local processes and other users of the browser profile are part of the trust
boundary. See the [frontend walkthrough](../frontend/README.md).

### Recovering an interrupted division check

When a developer approves the digest for buggy_function(10), the runner saves
the random container name, image ID and digest in a private temporary file
matching `repoguard-validation-*` before create. The JSON audit records each
command's duration and outcome. Environment settings describe requested limits.
The runner checks image identity and requires Docker to report an exited
process with code zero and no out-of-memory kill before interpreting markers.

After a crash, first establish that the run has stopped. On the fixed socket,
list candidates with `docker --host unix:///var/run/docker.sock container ls -a --no-trunc --filter label=com.repoguard.validation.run`.
Inspect the exact saved name and match its name, image ID and run label
(the random suffix) against the private record. Remove only that inspected
full 64-character ID with `docker --host unix:///var/run/docker.sock rm --force --volumes FULL_ID`.
Confirm a successful empty listing filtered by that ID. A delayed create can
appear later. Recheck after the daemon settles. Missing records, identity
conflicts and lookup failures require manual investigation. Temporary files
can expire and a hard kill can interrupt cleanup.

## Phase 4 cross-repository evaluation

A developer changes the CSV selector to lowercase each name before checking
the suffix. A file named b.CSV now passes. The local benchmark supplies either
the complete changed file or Git's patch against the baseline. With retrieval
enabled, Python ranks passages from that fixture alone and packs up to two
references. The lowercase-only rule lets the reviewer explain why admitting
b.CSV matters. Without that rule a reviewer may reasonably lack the intent.

The [runner](../evaluations/cross_review.py) creates three temporary Git
working trees from fixed filenames. Each subject.py.txt becomes subject.py.
Git compares inert snapshots using no-index, with external diff and text
conversion disabled. Each change starts from the same project baseline.
Ruff parses the snapshot through isolated stdin and compares baseline
diagnostics for diffs. The local adapter receives one source representation,
an optional reference block and the fixed evaluation instructions. It returns
a proposed category, location and citation. Python checks structure, then an
offline scorer compares with preassigned labels. Only deterministic diagnostics
support static claims. Model output stays data throughout.

The evaluation covers single-file Python edits in tiny repositories with
approved Markdown paths. JavaScript, TypeScript, Java, Rust and other languages,
mixed-language builds, monorepos, framework wiring, migrations, binary inputs
and multi-file dependency resolution are outside this evidence. The API uses
Flask-style response tuples. It has no HTTP server. File selection operates
on names in memory. The financial utility uses integer cents.

### Helper session permissions and measurement

A developer approves fees.py and scale.py for a review of scale(fee(1)).
Python checks exact membership and consumes each accepted name once. For
fees.py the client starts a fresh isolated interpreter with a fixed server
module, repository root and a single helper argument. That process exposes
only read_file. It rejects even scale.py in this session. The ordinary
repository reader still checks file type, components, size and symlinks.
The next approved request gets its own scoped process. Qwen receives JSON
source data and can infer that subtracting one leaves a zero divisor.
A developer can verify that explanation at both return statements.

General operator inspection uses the separate default server mode. Python
chooses which mode starts. The agent has no parameter for changing modes.
The opt-in experiment observes the original Ollama reply before Python
normalizes a tool exchange. This preserves the distinction between a native
function call and a JSON request even though both produce identical messages
after a successful read. The experiment changes prompt text only in its own
standalone process. See the [scoring protocol](../evaluations/helper_rubric.md).
