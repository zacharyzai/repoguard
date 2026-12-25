"use strict";
const $ = id => document.getElementById(id);
const file = $("file"), run = $("run"), refs = $("refs"), source = $("source");
const report = $("report"), article = report.querySelector("article");
let diff = false, snapshot = "", markdown = "", busy = false;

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

function renderReport(reply) {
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
