# RepoGuard AI

A local Python code reviewer that shows the edit, the project rule, the
model's interpretation and the evidence for an individual finding.

[Try the demo](#demo-one-typo-two-reviews) · [Architecture](docs/architecture.md) ·
[Evaluation](docs/evaluation.md) · [Roadmap](ROADMAP.md)

A developer renames a variable in a guard and leaves its parameter unchanged.
Qwen describes the guard as preserved. Ruff flags the new name on line 2.
**Which part of the review can a developer trust?**

A plausible explanation can hide a missed bug or a harmful fix. RepoGuard
keeps the original suggestion separate from the result of an independent
check. A developer can inspect the exact input, see which rules were supplied
and decide which claims still need investigation.

![RepoGuard dashboard showing a saved one-line change and the retrieved whitespace rule before inference](docs/images/diff.png)

## How it works

```mermaid
flowchart TD
    U["CLI or Vue dashboard"] --> P["Python selects a file or Git diff"]
    P --> M["Local MCP server · read-only tools"]
    M --> S["Permitted source or diff"]
    S -->|optional| R["Rank local Markdown passages"]
    S --> L["Ruff F, B, S via isolated stdin"]
    S -->|after the static check| A["Ollama adapter"]
    L -->|tool-detected| T
    R -->|text and line references| A
    A --> Q["Local Qwen"]
    Q -->|model-suspected| T["Report with separate origins"]
    Q -->|whole-file CLI with --validate| F["Structured findings"]
    S -->|same whole-file text| V["Python validator"]
    F --> V
    L -->|reuse exact file evidence| V
    V -->|approved division fixture only| C["Isolated pytest probe"]
    L --> J["JSON report by finding ID"]
    C --> J
    V -->|unsupported or pending| J
```

- **Inspect changes.** Python selects a read-only Model Context Protocol
  (MCP) tool. Review a working file or compare it with HEAD, the last commit.
- **Retrieve project rules.** Optional retrieval-augmented generation (RAG)
  finds relevant Markdown by keyword and supplies text with line references.
  Preview the evidence without loading a model.
- **Review locally.** The CLI and browser show unverified suggestions. The
  dashboard lets you inspect the diff, compare saved reviews and export Markdown.
- **Validate individual claims.** Whole-file CLI validation matches Ruff
  diagnostics by rule, name and line. One optional pytest scenario requires
  separate approval. RepoGuard never applies a generated fix.

**Stack:** Python 3.11+, Git, MCP over standard input/output, the Ollama Python
SDK, Qwen2.5-Coder 7B, Ruff and pytest. The optional UI uses Vue 3, JavaScript,
Pinia, Bootstrap and Vite with a loopback Python HTTP server.

## Install

Use macOS or Linux. From a trusted checkout with Git and Python 3.11+ installed,
create the development environment. It includes Ruff and pytest.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
```

Install [Ollama](https://ollama.com/) and start its local service. If the desktop
app already runs the service, skip `ollama serve`. Otherwise run it in another
terminal. Download the default model once.

```sh
ollama pull qwen2.5-coder:7b
ollama list
```

Keep `OLLAMA_HOST` on loopback and use a local `REPOGUARD_MODEL` to keep source
on the machine. Inspection and retrieval work with Ollama off. After setup,
normal local review needs no paid service or cloud account.

### Quick start in this checkout

```sh
python -m app.mcp.client . examples/buggy_code.py
repoguard --retrieve app/config.py
repoguard --context examples/buggy_code.py
repoguard --validate examples/buggy_code.py
```

The example divides by a literal zero. If the model flags it, the default
static check for undefined names cannot establish what happens at runtime.
Expect a suspected finding pending approval, or a different model response.
An empty findings list only means the model supplied no candidates.

### Review all saved Python edits

Run `repoguard --changed` from anywhere inside a Git working tree with a HEAD
commit. For example, stage a change from `x / 2` to `x / 3`, then save
`x / 0` in the same file. RepoGuard compares the committed divisor 2 with
the saved divisor 0. The intermediate 3 disappears from that comparison.

```sh
repoguard --changed --retrieve
repoguard --changed --context
```

The first command previews matching references per changed file with Ollama
off. The second asks local Ollama to review each diff with its own references.
Omit `--context` for a plain review. Python picks paths from Git metadata and
requests bounded diffs over one read-only MCP session. The model sees one diff
at a time. Findings stay unverified. Whole-file validation remains separate.

The CLI reports new, deleted, oversized and inaccessible Python paths with
reasons. Renames appear as a deletion and an addition. Ignored untracked files
and non-Python paths are excluded. An empty diff gets no model request. The
summary counts completed, skipped and failed paths. An incomplete review
exits 1 so a partial report is visible to scripts. Avoid editing files or
moving HEAD during the run because reads happen sequentially.

### Read the evidence before the AI review

A developer changes `return price` to `return cost` on line 2 but leaves the
parameter named `price`. Python first sends the file to Ruff over stdin.
Ruff parses the text without importing the file. Qwen receives a separate review
request with the source or patch and any selected references. Its answer can
disagree with the tool. A typical report excerpt might look like this:

```text
[tool-detected] 2:12 F821 Undefined name `cost`
[model-suspected] UNVERIFIED
The edit may prevent the checkout from displaying a price.
```

The first line gives the current row, column, rule and diagnostic. The impact
still needs investigation. The CLI and dashboard separate Ruff observations
from the entire AI response. With `--validate`, inspect `tool_findings` even
when the model's `findings` array is empty. Each candidate keeps its origin
through validation. A match only verifies the narrow predicate in its scope.

Ruff checks Pyflakes (F), Bugbear (B) and security (S) rules in isolated mode.
An assertion warning, for example, can be expected in a test. Diff reviews
compare complete files and report unmatched diagnostics relative to HEAD.
Editing the flagged line can make an existing warning appear new. An unavailable
baseline leaves current findings unclassified. A tool failure appears in the
report. Even a clean scan can miss a runtime failure such as division by zero.
Use `--retrieve` to preview references without linting or calling Ollama.

### Follow a call into an approved helper

A developer changes `billing.py` to delegate a calculation to
`pricing.unit_price(total, quantity)`. The caller promises zero for an empty
order. The missing detail is whether the helper handles zero. From the Git
root, allow RepoGuard to consult that one file if the local model requests it.

```sh
ollama show qwen2.5-coder:7b
repoguard --agent --allow-read pricing.py billing.py
```

The filenames above belong to a synthetic example. To reproduce it, activate
the installed environment and create the two text files in a temporary folder.
The only Git operation is initialization. The Python snippets are never run.

```sh
demo=$(mktemp -d)
git init -q "$demo"
(
  cd "$demo" || exit 1
  cat > billing.py <<'PY'
from pricing import unit_price


def invoice(total, quantity):
    """Zero quantity must return 0. Review the helper before judging this case."""
    return unit_price(total, quantity)
PY
  cat > pricing.py <<'PY'
def unit_price(total, quantity):
    return total / quantity
PY
  repoguard --agent --allow-read pricing.py billing.py
)
```

1. Python checks the target with Ruff, checks local Ollama for tool support
   and tells the model which helper names you approved. It sends helper
   contents only after a permitted request.
2. Qwen can finish immediately or request one approved Python file at a time.
   Python checks the exact name, asks the existing MCP server to read the
   saved text and includes it as untrusted data on the next turn.
3. The CLI prints successful reads and turn numbers. If the helper divides by
   quantity without a guard, inspect the model's zero-quantity warning against
   the cited expression. The trace establishes which file RepoGuard read.
   The explanation is still **UNVERIFIED**.

Use one or two `--allow-read` flags with Git-root-relative paths. Only approve
working files you intend to share, including any ignored files. The three-turn
limit includes the final response. A repeated, unauthorized or failed request
stops the review. The tool cannot list the repository, run a command, apply a
repair or execute a test. The mode requires a local, tool-capable Ollama model.
It accepts `--diff` and `--context` for one target. Batch, retrieval preview and
validation stay separate. See the [read policy](docs/architecture.md#bounded-helper-reads).

### Dashboard

Install Node.js 22.12+ for the first build. From the project root run

```sh
npm --prefix frontend ci
npm --prefix frontend run build
repoguard-dashboard
```

Open [127.0.0.1:8765](http://127.0.0.1:8765/). Select a Python file, choose the
whole file or Git diff, enable references and run a review. Stop with Ctrl+C.
After building, only the last command is needed. See the
[frontend guide](frontend/README.md) for component and store responsibilities.

## Demo: one typo, two reviews

[Create the tiny Git workspace](docs/demo.md) to follow along, or read the
screenshots above and below. A developer changes the expression in the guard
from `code` to `source` on line 2. The parameter is still named `code`.

1. **Inspect.** Run `python -m app.mcp.client --diff . review.py`. MCP returns
   the removed and added lines. The function signature still says `review(code)`.
2. **Retrieve.** Run `repoguard --retrieve --diff review.py`. The deleted
   expression helps find [the project's requirement](docs/validation-rules.md#L3).
   It tells us what the check should accomplish.
3. **Review the edit.** Run `repoguard --context --diff review.py`, or start
   `repoguard-dashboard` here and select Git diff with references enabled.
   Python sends the diff and matching rule to local Ollama.
4. **Check the saved file.** Run `repoguard --context --validate review.py`.
   This second request reads the entire current file and asks for structured
   candidates. When Qwen supplies the undefined-name candidate, Ruff checks
   the same text without importing it. Inspect `findings`, `validation` and
   `methods.ruff` in the JSON report. Use `cd -` to return to the checkout.

### What happened in the live demo

In the dashboard, local Qwen described the guard as preserved and raised a
naming concern. It also suggested that stripping spaces could miss an all-spaces
input. Python removes every space from that string. The immediate failure is
the unbound variable in the expression.

[![Live Qwen review marked UNVERIFIED beside the Git diff and rule it cited](docs/images/review.png)](docs/images/review.png)

The separate whole-file run produced two suggestions. This condensed view
paraphrases their claims and shows the IDs assigned by Python.

```json
[
  {"id":"F1","kind":"undefined-name","line":2,"symbol":"source","claim":"The variable 'source' is used but not defined."},
  {"id":"F2","kind":"other","line":2,"symbol":"model_review","claim":"The function 'model_review' is called but not defined in the provided code."}
]
```

Ruff independently checked the first suggestion. You can inspect the second
by looking at the helper on line 7.

| ID | AI suggestion | Independent result |
| --- | --- | --- |
| F1 | `source` is undefined on line 2. | **Verified** for Ruff F821 on that name and line. |
| F2 | `model_review` is missing. | **Suspected**. No supported check for this candidate. The definition is visible below the caller. |

The two calls had different inputs and output formats. The demo illustrates
where evidence helps. It cannot measure a prompt improvement.

## Evaluation snapshot

| Evidence | Observed result | Interpretation |
| --- | --- | --- |
| Trusted checks | 96 Python tests including MCP Inspector, 3 frontend tests | Includes mocks and real tool checks. |
| Offline retrieval | Precision@1 1.000, precision@3 0.411, recall@3 0.983 | 30 answerable development queries. Median 2.540 ms including loading. |
| Live plain diff vs. with references | Each detected 1/1 regression. False alarms were 1/2 and 2/2 respectively. | Three hand-scored patches. Mean calls took 98.72 s and 89.97 s. |
| Live structured prompt comparison | Each prompt detected 0/2 regressions and flagged 0/3 safe edits. | All 18 responses were inconclusive or invalid. Median latency ranged from 11.58 to 14.82 s. |
| [Paired change benchmark](docs/evaluation.md#paired-change-benchmark) | Ruff caught 8/16 labeled bugs, Qwen 5/16 and their union 11/16. They flagged 1, 3 and 3 of 16 safe edits, respectively. | Qwen gave 17 invalid replies, including 13 on safe edits. The model used an experimental JSON prompt. |

The [evaluation guide](docs/evaluation.md) explains the denominators, model
failures and rerun commands. These small runs do not establish accuracy on
other projects or an improvement from adding documentation.

Run `python -B -m evaluations.benchmark_changes` for Ruff alone or add
`--live` for the local model comparison. The benchmark reads synthetic
patches as text. See the [recorded per-edit results](evaluations/change_run.jsonl)
for the predictions and elapsed times used in the table.

## Limits and next steps

- Python only. A diff can omit a helper, a keyword search can miss a rule,
  and a real citation can accompany an incorrect explanation.
- Static verification covers a narrow F821 match. The division probe needs
  explicit approval and a trusted local image. [Two live runs](docs/evaluation.md#phase-4-isolation-audit)
  distinguished the zero divisor from the clean control for input 10.
  [Execution boundary and approval](docs/architecture.md#approved-runtime-check).
- Visible Git-ignored files and approved Markdown may contain secrets. Review
  only material you intend to share with the configured endpoint. Saved browser
  reports can contain private source. An untrusted prompt can still mislead Qwen.
- [Next in validation](ROADMAP.md): assess how to retain independent isolation
  and cleanup evidence. Generated patches and tests stay outside the execution path.

## Optional pre-commit warning

From the root of a Git project, run the following with the absolute path to a
trusted, separately installed RepoGuard environment (installed with pip install
-e . in that trusted checkout).

```sh
/absolute/path/to/repoguard/.venv/bin/python -I -B -m app.staged
```

If you stage `return soruce.strip()` and fix it only in your editor, the
command still reports the staged typo as `tool-detected F821` with its path
and line. Stage the correction and run again. Exit 0 means quiet, 1 means
warnings and 2 means the scan was incomplete. Run from the repository root.
The ordinary `--changed` review reads the working copy.

To opt in, put this in an unused local Git pre-commit hook (normally
`.git/hooks/pre-commit`), replace the absolute path and make it executable
with `chmod +x .git/hooks/pre-commit`. Preserve any existing hook.

```sh
#!/bin/sh
"/absolute/path/to/repoguard/.venv/bin/python" -I -B -m app.staged
case $? in
  0|1) ;;
  *) echo "RepoGuard scan incomplete" >&2 ;;
esac
exit 0
```

This always permits the commit. Git supplies staged Python blobs to local
Ruff through RepoGuard. No model or project tests run. New files and renames
receive a full scan. Deleted files are omitted. Hidden paths, venv folders,
__pycache__ folders, nonregular files, invalid syntax, binary or non-UTF-8
input and oversized files (default 20,000 bytes per version) can leave the
scan incomplete. A name already flagged anywhere in the old file is suppressed
even if another use is new. See [screening results](docs/evaluation.md#staged-warnings).

## Continuous integration

[GitHub Actions](.github/workflows/ci.yml) runs on pushes, pull requests and
manual dispatch with read-only repository access. Ubuntu runs the full pytest
suite and Ruff on Python 3.11 through 3.14. Tests include temporary Git
repositories, local MCP subprocesses, simulated model replies and simulated
Docker failures. The optional Inspector test skips unless explicitly enabled.

A separate job uses Node 24 and the committed npm lockfile. It tests the
dashboard and builds production assets before Python 3.11 builds a source
archive and a wheel from that archive. For example, if a dashboard change
drops dashboard.js from the package, reading the installed asset outside the
checkout fails CI. Both installed commands must also display help.

From a trusted clean checkout with Git and Node 24, repeat for each Python
version by selecting its interpreter when creating a fresh virtual environment.

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pip check
python -B -m pytest -q
ruff check .
npm --prefix frontend ci
npm --prefix frontend test
npm --prefix frontend run build
python -m pip install build
python -m build
python -m venv .venv/smoke
.venv/smoke/bin/python -m pip install dist/*.whl
.venv/smoke/bin/python -m pip check
(
  source .venv/smoke/bin/activate
  cd /tmp
  repoguard --help
  repoguard-dashboard --help
  python -I - <<'PY'
from importlib.resources import files

assets = files("app").joinpath("web", "dist")
for name in ("index.html", "dashboard.js", "style.css"):
    if not assets.joinpath(name).read_bytes():
        raise SystemExit(f"Empty dashboard asset: {name}")
PY
)
```

Live Ollama reviews, explicitly approved isolated Docker validation and the
external MCP Inspector require separate local runs. CI establishes packaging
and tested software behavior. Model quality, runtime isolation and browser
interaction need their own evidence.
