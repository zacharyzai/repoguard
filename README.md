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
