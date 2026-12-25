"use strict";
const $ = id => document.getElementById(id);
const file = $("file"), run = $("run"), refs = $("refs"), source = $("source");
const report = $("report"), article = report.querySelector("article");
let diff = false, snapshot = "", markdown = "", busy = false;
let workspace = "", latest = null;

function element(tag, value, className = "") {
  const el = document.createElement(tag);
  el.className = className;
  el.textContent = value;
  return el;
}

async function api(path, body) {
  const response = await fetch("/api/" + path, body ? {
    method: "POST", headers: {"Content-Type":"application/json"},
    body: JSON.stringify(body)
  } : {});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error);
  return data;
}

function settings() {
  return {path:file.value, diff, references:refs.checked, snapshot};
}

function lock(active) {
  busy = active;
  $("history").disabled = active || !workspace;
  for (const id of ["file","whole","diff","refresh","refs"]) $(id).disabled = active;
  run.disabled = active || !snapshot;
  run.querySelector("span").textContent = active && snapshot ? "Reviewing…" : "Run review";
}

function state(status, title, hint) {
  $("status").textContent = status;
  $("status").className = status === "UNVERIFIED" ? "warn" : "";
  report.hidden = true;
  $("empty").hidden = false;
  $("message").textContent = title;
  $("hint").textContent = hint;
  $("notice").textContent = "";
  markdown = "";
  latest = null;
}

function showCode(code) {
  const lines = code.replace(/\n$/, "").split("\n");
  $("lines").textContent = lines.length + (lines.length === 1 ? " line" : " lines");
  source.replaceChildren();
  lines.forEach((line, index) => {
    const row = element("span", "", "line");
    row.dataset.n = index + 1;
    if (diff) {
      row.textContent = line;
      if (line.startsWith("+")) row.classList.add("add");
      if (line.startsWith("-")) row.classList.add("del");
      if (line.startsWith("@@")) row.classList.add("hunk");
    } else {
      const tokens = /(#.*|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|\b(?:def|return|if|else|elif|class|import|from|raise|async|await|for|in|try|except|with|as|not|and|or)\b|\b\d+\b|\b\w+(?=\())/g;
      for (const [i, part] of line.split(tokens).entries()) {
        if (i % 2 === 0) row.append(part);
        else {
          const kind = part.startsWith("#") ? "comment" : /^["'\d]/.test(part)
            ? "literal" : line.includes(part + "(") ? "fn" : "keyword";
          row.append(element("span", part, kind));
        }
      }
    }
    source.append(row);
  });
  source.scrollTop = source.scrollLeft = 0;
}

async function preview(refresh = false) {
  if (busy) return;
  snapshot = "";
  lock(true);
  $("whole").setAttribute("aria-pressed", String(!diff));
  $("diff").setAttribute("aria-pressed", String(diff));
  state("Loading", "Preparing preview…", "Reading through MCP");
  source.textContent = "Loading…";
  $("lines").textContent = "";
  $("passages").textContent = refs.checked ? "Finding references…" :
    "Turn on references to find matching project rules.";
  try {
    if (refresh) {
      const data = await api("files");
      if (workspace && workspace !== data.workspace) {
        throw new Error("Repository changed. Reload this page.");
      }
      workspace = data.workspace;
      updateCount();
      $("root").textContent = data.root;
      $("model").textContent = data.model;
      const selected = file.value || "examples/buggy_code.py";
      file.replaceChildren(...data.files.map(path => new Option(path, path)));
      if (data.files.includes(selected)) file.value = selected;
    }
    $("title").textContent = file.value.split("/").pop() || "Source";
    if (!file.value) throw new Error("No supported Python files in this repository.");
    const data = await api("preview", settings());
    if (!data.code.trim()) {
      source.textContent = "No changes since HEAD.";
      $("passages").textContent = "No changes to match.";
      state("Unchanged", "No changes to review", "Choose Whole file to review this file.");
      return;
    }
    showCode(data.code);
    snapshot = data.snapshot;
    if (refs.checked) {
      $("passages").textContent = "No matching references within budget.";
      if (data.references.length) $("passages").replaceChildren();
      for (const record of data.references) {
        const block = element("div", "");
        block.append(element("b", record.source), record.text);
        $("passages").append(block);
      }
    }
    state("Ready", "Ready to review", "Run a review to see potential bugs, suggested tests, and recommendations.");
  } catch (e) {
    source.textContent = "Preview unavailable.";
    $("passages").textContent = "No references loaded.";
    state("Paused", "Couldn’t load preview", e.message);
  } finally { lock(false); }
}

// Only create known elements. Keep raw HTML and links from the model inert.
function inline(parent, line) {
  for (const part of line.split(/(\*\*[^*]+\*\*|\x60[^\x60]+\x60)/g)) {
    if (part.startsWith("**")) parent.append(element("strong", part.slice(2,-2)));
    else if (part.startsWith("\x60")) parent.append(element("code", part.slice(1,-1)));
    else parent.append(part);
  }
}

function renderReport(reply, article = report.querySelector("article")) {
  article.replaceChildren();
  let block = null;
  for (const line of reply.split("\n")) {
    if (line.trim().startsWith("\x60\x60\x60")) {
      if (block) block = null;
      else { block = element("pre", ""); article.append(block); }
    } else if (block) block.append(line + "\n");
    else if (/^(#{1,5}\s+|\d+\.\s+(\*\*|[A-Z][^.!?]{0,40}$))/.test(line)) {
      const heading = element("h3", "");
      inline(heading, line.replace(/^#+\s*/, ""));
      article.append(heading);
    } else {
      inline(article, line.replace(/^\s*[-*] /, "• "));
      article.append("\n");
    }
  }
}

run.onclick = async () => {
  if (busy || !snapshot) return;
  lock(true);
  const start = Date.now();
  state("Reviewing", "Review in progress", "Checking the preview before local analysis…");
  const timer = setInterval(() => {
    $("hint").textContent = "Waiting for local Ollama · " + Math.floor((Date.now()-start)/1000) + "s";
  }, 1000);
  try {
    const result = await api("review", settings());
    state(result.status, "", "");
    $("empty").hidden = true;
    report.hidden = false;
    renderReport(result.findings);
    const paths = [...$("passages").querySelectorAll("b")].map(b => b.textContent);
    latest = {
      ...settings(), id: crypto.randomUUID(), time: Date.now(), paths,
      model: $("model").textContent, findings: result.findings
    };
    $("keep").disabled = false;
    $("keep").textContent = "Save locally";
    markdown = ["# RepoGuard review", "Status: UNVERIFIED", file.value,
      diff ? "Changes since HEAD" : "Whole file", $("model").textContent,
      "References supplied: " + (paths.join(", ") || "none"), result.findings].join("\n\n");
  } catch (e) {
    state("Error", "Review stopped", e.message);
  } finally {
    clearInterval(timer);
    lock(false);
  }
};

// A report can quote source. Write only after an explicit save.
const historyKey = () => "repoguard:v1:" + workspace;

function savedReviews() {
  const rows = JSON.parse(localStorage.getItem(historyKey()) || "[]");
  if (!Array.isArray(rows) || !rows.every(row =>
    row && ["id","path","model","findings","snapshot"].every(k => typeof row[k] === "string")
    && Number.isFinite(row.time) && typeof row.diff === "boolean"
    && Array.isArray(row.paths) && row.paths.every(path => typeof path === "string")
  )) throw new Error("Invalid history");
  return rows;
}

function updateCount() {
  try { $("count").textContent = savedReviews().length; }
  catch { $("count").textContent = "–"; }
}

function storeReviews(rows) {
  if (rows.length) localStorage.setItem(historyKey(), JSON.stringify(rows));
  else localStorage.removeItem(historyKey());
  updateCount();
}

$("keep").onclick = () => {
  if (!latest || busy) return;
  const consent = "Save this review in this browser? It may quote private code. " +
    "Anyone using this profile can read it. Only the latest 20 saved reviews are kept.";
  if (!confirm(consent)) return;
  try {
    const others = savedReviews().filter(row => row.id !== latest.id);
    storeReviews([latest, ...others.slice(0, 19)]);
    $("keep").textContent = "Saved";
    $("keep").disabled = true;
    $("notice").textContent = "";
  } catch {
    $("notice").textContent = "Browser storage unavailable or full. Download the report instead.";
  }
};

function describe(row) {
  return [new Date(row.time).toLocaleString(), row.diff ? "Git diff" : "Whole file",
    row.model, row.paths.length + (row.paths.length === 1 ? " reference" : " references")].join(" · ");
}

function openSaved(row) {
  $("savedList").hidden = true;
  $("comparison").hidden = false;
  $("historyNotice").textContent = "";
  $("reviewPath").textContent = row.path;
  $("metadata").textContent = describe(row) + (row.paths.length ? " · " + row.paths.join(", ") : "");
  const sameFile = row.path === file.value && row.diff === diff;
  const matched = sameFile && snapshot && row.snapshot === snapshot;
  const compare = sameFile && latest && row.id !== latest.id;
  $("match").textContent = !sameFile
    ? "Select the same file and review scope to compare with a new review."
    : !snapshot ? "No preview to compare."
    : matched ? "Source and references match the current preview."
    : "Source or references differ from the current preview.";
  renderReport(row.findings, $("old"));
  $("currentPane").hidden = !compare;
  if (compare) {
    $("currentMeta").textContent = describe(latest) + (latest.paths.length ? " · " + latest.paths.join(", ") : "");
    renderReport(latest.findings, $("current"));
  } else $("current").replaceChildren();
  $("remove").onclick = () => {
    if (!confirm("Delete this review from this browser?")) return;
    try {
      storeReviews(savedReviews().filter(other => other.id !== row.id));
      if (latest?.id === row.id) {
        $("keep").textContent = "Save locally";
        $("keep").disabled = false;
      }
      listSaved();
    } catch { $("historyNotice").textContent = "Could not delete the review."; }
  };
  $("library").scrollTop = 0;
  $("back").focus();
}

function listSaved() {
  $("comparison").hidden = true;
  $("savedList").hidden = false;
  $("savedList").replaceChildren();
  $("historyNotice").textContent = "";
  try {
    const rows = savedReviews();
    if (!rows.length) $("savedList").textContent = "No reviews saved yet.";
    for (const row of rows) {
      const button = element("button", "");
      button.append(element("strong", row.path), element("small", describe(row)));
      button.onclick = () => openSaved(row);
      $("savedList").append(button);
    }
  } catch { $("historyNotice").textContent = "Unable to read saved reviews in this browser."; }
  updateCount();
}

$("history").onclick = () => { listSaved(); $("library").showModal(); };
$("closeHistory").onclick = () => $("library").close();
$("library").onclose = () => {
  $("old").replaceChildren();
  $("current").replaceChildren();
  $("remove").onclick = null;
};
$("back").onclick = listSaved;
window.addEventListener("storage", updateCount);

$("copy").onclick = async () => {
  try {
    await navigator.clipboard.writeText(markdown);
    $("copy").querySelector("span").textContent = "Copied";
    setTimeout(() => { $("copy").querySelector("span").textContent = "Copy report"; }, 1800);
  } catch { $("notice").textContent = "Clipboard unavailable. Download the report instead."; }
};
$("save").onclick = () => {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([markdown], {type:"text/markdown"}));
  link.download = "repoguard-review.md";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 5000);
};
$("whole").onclick = () => { diff = false; preview(); };
$("diff").onclick = () => { diff = true; preview(); };
$("refresh").onclick = () => preview(true);
file.onchange = refs.onchange = () => preview();
preview(true);
