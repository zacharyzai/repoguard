import os

MODEL_NAME = os.getenv(
    "REPOGUARD_MODEL",
    "qwen2.5-coder:7b"
)

OLLAMA_HOST = os.getenv(
    "OLLAMA_HOST",
    "http://localhost:11434"
)

MAX_FILE_SIZE = 20_000
