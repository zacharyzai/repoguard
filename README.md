# RepoGuard AI

RepoGuard is a local-first AI code review assistant. Phase 1 reviews one Python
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

Configuration is available through `REPOGUARD_MODEL`, `OLLAMA_HOST`,
`REPOGUARD_OLLAMA_TIMEOUT`, and `REPOGUARD_MAX_FILE_SIZE` environment variables.
Keep `OLLAMA_HOST` on loopback and select a local model to keep source on your machine.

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
