# Reproduce the dashboard edit

Follow [installation](../README.md#install) first. From the installed project
root with the virtual environment active, create a disposable Git workspace
with a single Python file and one rule. These commands create a baseline commit
in the temporary workspace only. The guard changes after the commit.

```sh
demo=$(mktemp -d)
mkdir "$demo/docs"
cp docs/validation-rules.md "$demo/docs/"
cd "$demo"
git init -q
cat > review.py <<'PY'
def review(code):
    if not code.strip():
        raise ValueError("Empty source")
    return model_review(code)


def model_review(code):
    return {"source": code}
PY
git add review.py docs/validation-rules.md
git -c user.name=Demo -c user.email=demo@example.invalid commit -qm "Record working guard"
sed 's/not code.strip()/not source.strip()/' review.py > edited.py
mv edited.py review.py
```

The current directory is now the demo repository. Confirm the diff and supplied
rule before starting Ollama.

```sh
python -m app.mcp.client --diff . review.py
repoguard --retrieve --diff review.py
```

Expect a one-line edit in the guard and the rule on line 3. With Ollama running,
use `repoguard-dashboard` from this directory. Choose Git diff, enable references
and start the review. Open [the captured browser report](images/review.png) to
compare with the recorded run. Stop the server with Ctrl+C.

For the command-line comparison run

```sh
repoguard --context --diff review.py
repoguard --context --validate review.py
```

Compare the function parameter with the identifier used in the new expression.
Check the helper declaration on line 7. If a candidate is missing, the relevant
validator may never run. The [observed findings](../README.md#what-happened-in-the-live-demo)
show the two IDs in our live example. Use `cd -` to return to the project root.
The temporary workspace can be discarded after the demonstration.
