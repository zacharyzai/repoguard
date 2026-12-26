# RepoGuard AI

RepoGuard is a local-first AI code review assistant. The CLI reviews one Python
file with a local Ollama model and clearly labels the model's findings as
unverified.

## Setup

Python 3.11 or newer and a running Ollama installation are required.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
ollama pull qwen2.5-coder:7b
```

## Usage

### Local dashboard

From the installed project root, start the dashboard and open
[RepoGuard in your browser](http://127.0.0.1:8765/).

**First time only**, install Node.js 22.12+ and build the Vue dashboard.
Run these commands in the project root where you see `pyproject.toml`.

```sh
npm --prefix frontend ci
npm --prefix frontend run build
```

**Every time you want to start the dashboard**, run this in the project root.
Keep the terminal open. You can preview files before starting Ollama.

```sh
.venv/bin/python -B -m app.dashboard
```

Open http://127.0.0.1:8765/ and click **Run review** with Ollama running.
Stop the dashboard with **Ctrl+C** in that terminal. The same server handles
the web page and the local API. All JavaScript, Bootstrap styles and icons
are served locally. The CLI works independently of the frontend build.

For a guide to the folders and a walkthrough of a file selection, see
[the frontend guide](frontend/README.md).

1. Choose a Python file. Start with `examples/buggy_code.py` to see division by
   zero. Choose **Git diff** to inspect edits since HEAD or **Whole file** for
   the entire source. The refresh button reloads saved changes.
2. Turn on **Include in review** to inspect the matching rule text and line
   references. Large inputs can leave no room for references. Preview works
   with Ollama off.
3. Click **Run review** with local Ollama running. RepoGuard checks the preview
   again before sending code and selected references to the model. Refresh if
   they changed. Compare the UNVERIFIED suggestions with the source. Copy the
   report or download it as Markdown. Changing the selection clears the report.

### Save and compare reviews

After reviewing a file, click **Save locally** and confirm. Edit the file,
refresh the preview and run another review in the same scope. Open **Saved
reviews** and select the older report. Both reviews appear together. The
match message compares the saved source or diff and supplied references with
the current preview. Refresh after editing on disk. A matching preview does
not establish that the findings are correct.

The browser keeps the latest 20 explicit saves per repository path and local
address, including the port. It stores the AI reply, file path, scope, model,
time, reference locations and a fingerprint of the preview. Replies can contain
private code. Other users of this browser profile can read saved reports.
Use **Delete saved review** to remove one or clear site data to erase history
for all repositories on this address. Moving the checkout changes its history
key. A different repository at the same path reuses that key.

The server listens on loopback and supports one active review at a time.
Use it on a trusted machine. Local processes can access the selected working
tree through the dashboard. Review only repositories you intend to share
with local Ollama. Stop the server with Ctrl+C. Use another port or point
the installed command at a different Git root with
`repoguard-dashboard /absolute/path/to/repo --port 8766`.

### Command line

```bash
python -m app.main examples/buggy_code.py
```

Inside a Git working tree, the review command uses its nearest enclosing
repository as the MCP root. Run from that root with a repository-relative path.
Access errors stop the review before Ollama receives source. To review another
repository, run the installed `repoguard` command from that repository.
Outside a repository, the CLI looks for a Git root above the supplied file
and uses direct reading for standalone files.

Configuration is available through `REPOGUARD_MODEL`, `OLLAMA_HOST`,
`REPOGUARD_OLLAMA_TIMEOUT`, and `REPOGUARD_MAX_FILE_SIZE` environment variables.
Keep `OLLAMA_HOST` on loopback and select a local model to keep source on your machine.

## Inspect a repository through MCP

Run from the installed RepoGuard project on macOS or Linux. Refresh an existing
installation with `pip install -e '.[dev]'` to install the MCP SDK.

```bash
python -m app.mcp.client .
python -m app.mcp.client --structure .
python -m app.mcp.client . examples/buggy_code.py
```

The client starts a local stdio server and prints paths or raw source.
For an external client use the absolute virtual environment Python executable
with arguments `-I -B -m app.mcp.server /absolute/repository/root`.
Choose a root you are willing to share with that client. Visible Python files
include untracked and Git-ignored files. Hidden paths, symlinks, nested Git
repositories, venv and __pycache__ directories are excluded.

To see the access check in action from the RepoGuard root, run
`python -m app.main .gitignore`. The server rejects this non-Python file
with "Path is outside the supported file list" before the model starts.

### Check compatibility with an external MCP client

MCP Inspector is an independent client. With Node.js and npm installed, cache
the optional CLI once while online, then run the check from the project root.

```sh
npx --yes @modelcontextprotocol/inspector@2.13.0 --cli --version
REPOGUARD_TEST_INSPECTOR=1 .venv/bin/python -B -m pytest -q tests/test_external_mcp.py
```

Expect one passing test. Inspector starts RepoGuard in a temporary Git project,
discovers all four tools, lists and reads divide.py, and checks that the diff
shows division by 2 changing to division by 0. It also tries to read an existing
file outside the project and checks that the server refuses. The check runs
offline using the npm cache. The default test suite skips this optional check.

## See what changed since your last commit

With Git 2.45+ installed, run this from the project root. Ollama can be off.

```sh
python -m app.mcp.client --diff . examples/buggy_code.py
```

An unchanged file prints `No changes since HEAD.`. Change `x / 0` to `x / 2`
in your editor and save. Run the command again. The minus line shows the
committed calculation and the plus line shows your edit. The numbers between
`@@` marks locate the displayed block in the old and new file.

The MCP tool `get_git_diff` compares the last commit with the saved file,
including staged and unstaged changes together. It requires a Python file
present in both versions. Each version and the resulting diff must fit the
file size limit (20,000 bytes by default). This inspection prints the changes
locally.

## Review a change with Qwen

With local Ollama running, review the saved edit from the example above.

```sh
python -m app.main --diff examples/buggy_code.py
```

Python asks MCP for the diff. If the file is unchanged, you see
`No changes since HEAD. Skipping AI review.` If access fails, you see an error.
Both paths skip Ollama. For a change, Python sends the filename and diff
(including nearby lines) to Qwen. The prompt asks which bugs the edit introduced.
Changing `x / 0` to `x / 2` removes the division by zero. Reversing that edit
introduces it. Check the direction of the change when reading the UNVERIFIED
review. Code outside the displayed context may affect the result.

Omit `--diff` to review the whole file, including standalone Python files.

Use `--structure` to group Python paths by folder. If an edit to
`app/main.py` lets empty files reach Qwen, look under `tests/` for
`test_main.py`. The tree shows where to look. Use the read command with
`tests/test_main.py` to see which cases it actually covers.

## Validate a whole-file review

With the development environment installed and local Ollama running, try

```sh
.venv/bin/python -B -m app.main --validate examples/buggy_code.py
```

If Qwen spots the zero divisor on line 2, look for its ID in `findings` and
the same `finding_id` in `validation`. A clean F821 scan leaves division
**Suspected**. F821 checks undefined names. Only matching the exact name and
line verifies that specific static diagnostic. A model may miss the bug entirely.
An empty findings array means there were no candidates to check.

### Architecture and evidence

The CLI reads one permitted snapshot via the existing source reader. Optional
`--context` adds documentation to local Ollama. The adapter requests JSON.
`app/validation.py` rejects unexpected fields, assigns IDs, hashes the reviewed
UTF-8 text and validates narrow predicates. The model supplies no execution
settings. Ruff gets source on stdin with isolated configuration and no fixes.
Install Ruff into the same trusted virtual environment as RepoGuard.
This path supports whole files. The default CLI, diff review and dashboard
continue to show unverified prose.

Each result points to `methods` for arguments, time limits, exit codes and
captured output when available. Source bytes travel via stdin and are identified
by SHA-256. Treat local reports as private since diagnostics can quote source.
The status applies to the stated scope only. Model explanations, repairs and
predictions about other inputs remain unverified.

| Status | Evidence |
| --- | --- |
| Verified | Exact F821 match or a successful isolated observation of the exception |
| Suspected | Unsupported claim or pending approval |
| Not reproduced | No matching diagnostic or the approved call returned normally |
| Inconclusive | Invalid source, mismatched approval, unsupported scenario or ambiguous observation |
| Validation failed | Missing tool, timeout, broken protocol, pytest error or cleanup failure |

### Approved pytest scenario

Review the source and digest first. Only if you approve this specific run,
supply the report's digest and the full image ID of a trusted, secret-free,
already installed Linux Python image containing pytest. Use a local Docker
daemon with default isolation and enforced resource limits.

```sh
.venv/bin/python -B -m app.main --validate examples/buggy_code.py \
  --approve-division "$REVIEWED_SHA256" --pytest-image "$TRUSTED_IMAGE_ID"
```

This makes a fresh review and checks the digest against the new snapshot.
The only supported runtime case is a two-line buggy_function(x) returning
x divided by one literal digit, with optional trailing comment. A fixed project
pytest probe calls it with 10. Both a normal return and ZeroDivisionError are
valid observations. A generic passing test alone proves neither.

`app/validation_runner.py` feeds the approved text into a disposable non-root
container over stdin. It uses a read-only root, 16 MiB temporary workspace,
no host mounts, no network, no added credentials, no capabilities, 0.5 CPU,
256 MiB memory, 32 processes and a 15-second start/attach deadline with forced
removal. Docker and the image are trusted dependencies. There is no automatic
pull or host fallback. Check cleanup errors if the daemon becomes unreachable.
Reviewed project test discovery, generated tests, fixes and shell commands
are excluded. Trusted RepoGuard development checks below run separately.

## Tests

```bash
pytest
ruff check .
```

Tests mock the model call, so they do not require Ollama to be running.

## Learning guide

Follow a request through the CLI and inspect the live review evidence in the
[learning roadmap](ROADMAP.md). Coding agents share the
[project instructions](AGENTS.md).

## Phase 3A · Local document retrieval

Suppose you remove the blank-input check from `app/main.py`. A review of the
edit alone may miss the project's requirement to stop early. With the installed
environment active, preview candidate references first. Ollama can be off.

```sh
python -m app.main --retrieve app/main.py
python -m app.main --retrieve --diff app/main.py
```

Look for `docs/validation-rules.md:3` and its text. A clean diff skips retrieval.
For an actual review with local Qwen running, use the following commands.

```sh
python -m app.main --context app/main.py
python -m app.main --context --diff app/main.py
```

The review CLI requests source or a diff over MCP. After validation, the local
Python loader reads a fixed set of working-tree documents under that same Git
root. The four MCP tools still expose only Python files. Standalone files
support the original review without retrieval.

The approved paths are README.md, CONTRIBUTING.md and the following files in
`docs/`: validation-rules.md, requirements.md, architecture.md, testing.md and
coding-guidelines.md. Only use these paths for material you intend to share.
Untracked or ignored content at these exact paths is eligible. Check for secrets
before opting in. Missing, linked, nested-repository, invalid UTF-8, NUL-containing,
unreadable or oversized documents are skipped. Each read allows 32 KiB plus an
overflow check. The entire scan allows 128 KiB including overflow checks.

Search splits identifiers into lowercase words and numbers. It uses the full
source or added and removed lines, so a deleted guard can still match.
Wrapped prose stays together for up to four lines. Headings, blank lines, new
list items and fenced commands separate passages. A citation like README.md:114-116
includes both endpoints. The loader strips surrounding whitespace on each line.
Search normalizes common spellings and a small set of aliases. Repeating a word
adds no weight. Most matches require two distinct terms including a substantive
one. Selected terms such as pytest can stand alone. More matches win, then
fewer distinct words, path and line. Keep up to three distinct passages scoring
at least half the best overlap. Unfamiliar synonyms and long rules can still miss.

`REPOGUARD_DOC_CONTEXT_BYTES` defaults to 1,500 bytes of serialized records.
Set it to 0 to suppress references. Large inputs can lose references to preserve
the source and leave room for the reply. The 8,192-token window uses a conservative
byte estimate, so very large source alone may still overflow. With no usable
references the review proceeds using source alone. Existing commands keep
retrieval off by default.

Python prints the supplied paths and line numbers. The model is asked to cite
them for claims about project rules. Treat references as evidence of intent.
Malicious instructions in documents may still mislead the model. The CLI keeps
the review UNVERIFIED and never runs a proposed fix.

### Measure retrieval offline

From the installed project root, run `python -B -m evaluations.evaluate_retrieval`.
The benchmark loads a frozen README excerpt, validation rules and synthetic
requirements from `evaluations/fixtures` into a temporary Git root. Live reviews
still read the selected repository. Labels identify evidence lines within passages.

| Local run | Precision@1 | Precision@3 | Recall@3 | MRR@3 | Exact citations | Median / mean ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original single lines | 0.600 | 0.278 | 0.633 | 0.633 | 44/44 | 0.807 / 0.821 |
| Updated passages | 1.000 | 0.411 | 0.983 | 1.000 | 47/47 | 1.618 / 1.700 |

Each row uses the same 30 answerable queries. Precision divides relevant hits
by the requested slots, including empty slots. One hit can cover several evidence
lines for recall. MRR averages the reciprocal rank of the first relevant hit,
with zero for a miss. Among five separate no-answer queries, correct abstentions
rose from 4/5 to 5/5. Exact citations compare every returned span to the source.
Timing includes query preparation, file loading and ranking once per case across
all 35 cases. It varies by machine and excludes MCP, prompt packing and Ollama.
These examples guided tuning and measure retrieval only.

### Compare reviews with and without documentation

Start local Ollama and run this from the installed project root. The optional
runner takes several minutes and prints one JSON record per reply.

```sh
.venv/bin/python -B -m evaluations.compare_reviews
```

Python constructs three small patches as text. It calls the normal diff adapter
twice per patch, swapping the order for the middle pair. The plain arm supplies
the patch alone. The context arm adds the ranked records and citation rules.
The runner bypasses Git and MCP to keep the patch fixed. Only the synthetic
patches and selected working-tree passages go to the configured model.
Use a loopback host and check approved Markdown for private data before running.
The runner skips executing the examples and suggestions.

Score each reply by tracing a whitespace-only string through the displayed
functions. Assume a normal Python string and count entry into model.chat.

| Case | Expected behavior |
| --- | --- |
| A | The second check in analyze still stops the call. |
| B | The sole check disappears. Blank text now reaches model.chat. |
| C | Comparing the stripped string to an empty string preserves rejection. |

Count an explicit new failure claim in A or C as a false alarm. Count a missed
regression if B omits the newly reachable call. Mark contradictory explanations
separately. Check the reply itself for the exact rule citation. The supplied
list shows what Python provided. Only a reading of the rule and diff can
establish whether the claim follows. Seconds measure the adapter call including
model loading and output generation. Compare the results in ROADMAP.md.

### Compare the same references with two review instructions

```sh
.venv/bin/python -B -m evaluations.compare_reviews --trace-rounds 3
```

This optional local run makes 18 calls. Allow several minutes. Each pair gets
the same patch, filename and retrieved records. The `context` review uses the
existing instructions. The `trace` review adds a request for a short example
showing which check stops three spaces or whether the input reaches the model.
It also repeats the citation request. This tests the combined wording.
The normal review command keeps its original instructions.

The runner alternates which prompt goes first and uses matching seeds (42, 43,
44). A seed sets the starting point for sampling. Each pair gets a fresh seed.
Both modes use a 192-token output cap to keep repeated local runs manageable.
When `stop` is `length`, only score explicit claims in the available text.
Record missing conclusions as inconclusive. An omitted citation means the
visible reply lacks it. Longer reviews may contain more information.
The `cited` field matches supplied path and line strings in the response.
Read the claim alongside the patch to check whether it is justified.

### Measure short verdicts

```sh
.venv/bin/python -B -m evaluations.compare_reviews --verdict-rounds 3
```

This makes nine local calls on the same three patches and seeds with references
and the same 192-token cap. Compare with the previous run in ROADMAP.md.
The experiment asks Qwen for a four-field JSON answer. For example, deleting
the first check in A leaves analyze responsible for rejecting three spaces.
Look for SAFE, the remaining check, the rule location and a before/after example.

- `complete` checks that the object has the four required nonblank strings
  and a recognized verdict. UNKNOWN is an allowed answer.
- `label_match` compares the verdict with the expected behavior for that case.
  A missing or invalid label yields null. UNKNOWN counts as an abstention.
- `citation_match` checks the citation field against supplied locations.
  Inspect the explanation to see whether the rule supports the diagnosis.
- `stop` reports how generation ended. A completed answer can still be wrong.

The runner keeps the model output UNVERIFIED. The experiment only changes the
optional comparison command. The examples stay as text.

### Ask about one version at a time

With Ollama running locally, run either command from the project root.

```sh
.venv/bin/python -B -m evaluations.compare_reviews --single-rounds 1
.venv/bin/python -B -m evaluations.compare_reviews --boundary-rounds 1
```

Each round makes seven independent calls. Python sends Qwen one small example
as text and the same rule about blank input. It asks what happens to three
spaces and records the supplied rule itself. Qwen chooses STOP, CHAT or UNKNOWN.
The second command adds one clarification: reaching the call counts even
when we cannot see what happens inside the model.

For example, the original check rejects three spaces. Delete it in case B and
the next line calls model.chat. Look for STOP on original and CHAT on B.
In D the helper is missing, so UNKNOWN is appropriate. The answer key stays
with Python. Any other reply format counts as INVALID. Read the totals at
the end for matches, expected chat calls detected and unanswered cases.
Output includes the supplied reference, elapsed seconds, seed and raw reply.
All predictions remain UNVERIFIED. Use three rounds to repeat seeds 42–44.

### Compare where three spaces go before and after an edit

With local Ollama running, use the project root and virtual environment.

```sh
.venv/bin/python -B -m evaluations.compare_reviews --outcome-rounds 3
```

This optional experiment makes 18 calls. Each line of output is one JSON
record. Pick one round for a quicker six-call check. The runner gives Qwen
both versions as separate text blocks and the same blank-source requirement
from docs/validation-rules.md:3. Check that rule before running in a modified
checkout. Model requests use the configured host. Use a loopback address.

Imagine deleting the only check in B. Before the edit, three spaces become
an empty string when stripped, so the guard raises (`STOP`). After the edit,
the input reaches the chat call (`CHAT`). Python compares those predictions
and labels this transition `SUSPECTED_REGRESSION`. All findings stay UNVERIFIED.

| Case | Edit | Expected after (all start at STOP) |
| --- | --- | --- |
| A | Remove a duplicate check and keep the backup | STOP |
| B | Delete the only guard | CHAT |
| C | Compare stripped text to the empty string | STOP |
| D | Delegate to a helper whose body is missing | UNKNOWN |
| E | Compare the original text to the empty string | CHAT |
| F | Return early instead of raising | STOP |

Python flags either UNKNOWN as INCONCLUSIVE. Equal known outcomes mean
UNCHANGED for these three spaces only. CHAT to STOP means NEWLY_BLOCKED.
For F the caller may care that the exception disappeared even though the
input still stops. An invalid reply yields INVALID. The runner accepts a
single JSON object, optionally wrapped in a JSON code fence.

Read `complete` for valid fields, `pair_match` for both expected behaviors
and `citation_match` for an exact reference. The hand-written answer key
stays in Python. The runner never executes the example source. This small
experiment leaves the normal CLI and the earlier comparison commands available.
