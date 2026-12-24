"""Environment-based configuration for RepoGuard."""

import os

MODEL_NAME = os.getenv("REPOGUARD_MODEL", "qwen2.5-coder:7b")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_TIMEOUT_SECONDS = float(os.getenv("REPOGUARD_OLLAMA_TIMEOUT", "120"))
MAX_FILE_SIZE = int(os.getenv("REPOGUARD_MAX_FILE_SIZE", "20000"))
DOC_CONTEXT_BYTES = int(os.getenv("REPOGUARD_DOC_CONTEXT_BYTES", "1500"))
