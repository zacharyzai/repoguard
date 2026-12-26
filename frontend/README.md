# RepoGuard dashboard

Open a terminal in the project root. With the Python environment installed and
Node 22.12 or newer available, run:

```sh
npm --prefix frontend ci
npm --prefix frontend run build
.venv/bin/python -B -m app.dashboard
```

Open [the dashboard](http://127.0.0.1:8765/). Once built, only the Python
command is needed to start it again. Ollama is needed for **Run review**.
Use Ctrl+C to stop the server.

## Follow the division-by-zero example

When you choose `examples/buggy_code.py`, the preview shows `x / 0`. The browser
can show it even before you ask Qwen for advice. Follow that click in this order.

1. **Vue** splits the screen into components. Each component owns a small part
   of the page. Start in [App.vue](src/App.vue) to see how they fit together.
   [ReviewToolbar.vue](src/components/ReviewToolbar.vue) handles the selection.
2. **Pinia** shares data across components. The [review store](src/stores/review.js)
   holds the chosen path, source, references and current report. Its preview
   action clears the previous report and requests fresh code. This prevents
   an old division-by-zero warning from appearing beside a different file.
3. [api.js](src/services/api.js) sends a request to Python. MCP checks which
   paths can be read. Python returns the source and a fingerprint, a short
   identifier for the preview. [CodePreview.vue](src/components/CodePreview.vue)
   displays numbered lines. [ProjectReferences.vue](src/components/ProjectReferences.vue)
   displays matching documentation when you opt in.
4. You click **Run review**. Python rechecks the fingerprint before sending
   the selected input to local Ollama. [ReviewPanel.vue](src/components/ReviewPanel.vue)
   shows the reply. [ReviewText.vue](src/components/ReviewText.vue) renders
   simple formatting and treats HTML as text. Inspect the denominator yourself
   before accepting a suggested repair. AI findings stay UNVERIFIED.
5. You choose **Save locally**. The [history store](src/stores/history.js)
   keeps the newest 20 and [history.js](src/services/history.js) reads and
   writes browser storage. [SavedReviews.vue](src/components/SavedReviews.vue)
   lets you compare reports after changing the divisor.

## Where to edit

- `src/main.js` starts Vue and Pinia and loads Bootstrap and our styles.
- `src/components/` contains the panels and artwork. In a Vue file, the
  script defines behavior and the template describes what appears on screen.
- `src/stores/` contains shared state and actions. Keep panel-only details
  such as the copy button timer inside the relevant component.
- `src/services/` handles HTTP and browser storage.
- `src/styles/` contains the shared colors, workspace, history and mobile
  rules. Bootstrap's responsive grid places the preview and findings beside
  each other on wider screens and stacks them on phones.
- `tests/` uses Node's built-in test runner and simulated browser services.

## Development

Keep Python running. In a second terminal run `npm --prefix frontend run dev`.
Vite watches the files, compiles Vue into JavaScript, and writes the result
to `app/web/dist/`. Refresh the browser after the build finishes. This keeps
the API and page on the same local address, including the saved-review key.
The watch command does not start a second server.

Use `npm --prefix frontend test` to check the stores. Run
`npm --prefix frontend run build` before building a Python wheel. Git ignores
the compiled output. Edit the Vue source and keep the npm lockfile with it.
