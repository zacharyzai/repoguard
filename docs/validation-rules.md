# Repository validation rules

- Empty or whitespace-only Python files must be rejected before AI analysis (code.strip).
- Reject files larger than MAX_FILE_SIZE before review (default 20,000 bytes).
- Only Python (.py) source files are supported. Reject other file types.
- Repository access errors must stop processing before source reaches Ollama.
- Reject symlinks and paths outside the supported file list, including traversal.
- Python source must decode as valid UTF-8 text.
- Skip AI review when the Git diff contains no changes since HEAD.
