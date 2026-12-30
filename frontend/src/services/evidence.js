// Only server diagnostics can supply locations. Model text stays inert.
export const unavailable =
  "Model review unavailable. Check the local Ollama service.";

export function observations(ruff) {
  if (!Array.isArray(ruff?.findings)) return null;
  const findings = ruff.findings.map(({ rule, line, column, message }) => ({
    rule,
    line,
    column,
    message,
  }));
  // Limit persisted evidence to the diagnostics already included in the text report.
  return {
    findings,
    error: ruff.error || "",
    compared: Boolean(ruff.head_sha256),
  };
}

export function scope(row) {
  return row.diff ? "Git diff" : "Whole file";
}

export function freshness(row, review) {
  if (row.path !== review.path || row.diff !== review.diff || !review.snapshot)
    return "Not compared";
  return row.snapshot === review.snapshot ? "Matches preview" : "Stale preview";
}

export function markdown(row) {
  return [
    "# RepoGuard review",
    "Status: UNVERIFIED",
    row.path,
    row.diff ? "Changes since HEAD" : "Whole file",
    row.model,
    "References supplied: " + (row.paths.join(", ") || "none"),
    row.staticReport || "",
    "## Model-suspected · UNVERIFIED",
    row.findings,
  ].join("\n\n");
}

// The server sends a unified patch. Validate hunk lengths before linking Ruff rows.
export function sourceRows(source, diff) {
  if (!source) return [];
  const lines = source.replace(/\n$/, "").split("\n");
  if (!diff)
    return lines.map((text, i) => ({ text, now: i + 1, type: "context" }));
  const raw = () => lines.map((text) => ({ text, type: "raw" }));
  let old = 0,
    now = 0,
    removed = 0,
    added = 0,
    hunks = 0;
  const rows = [];
  for (const text of lines) {
    const header = /^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@/.exec(text);
    if (header) {
      if (removed || added) return raw();
      if (hunks && (Number(header[1]) < old || Number(header[3]) < now))
        return raw();
      old = Number(header[1]);
      removed = Number(header[2] ?? 1);
      now = Number(header[3]);
      added = Number(header[4] ?? 1);
      if (
        ![old, removed, now, added].every(Number.isSafeInteger) ||
        (added && !now) ||
        (removed && !old)
      )
        return raw();
      hunks++;
      rows.push({ text, type: "hunk" });
    } else if (!hunks || text.startsWith("\\ No newline")) {
      rows.push({ text, type: "meta" });
    } else if (text.startsWith("+") && added > 0) {
      rows.push({ text: text.slice(1), now: now++, type: "add" });
      added--;
    } else if (text.startsWith("-") && removed > 0) {
      rows.push({ text: text.slice(1), old: old++, type: "del" });
      removed--;
    } else if (text.startsWith(" ") && removed > 0 && added > 0) {
      rows.push({
        text: text.slice(1),
        old: old++,
        now: now++,
        type: "context",
      });
      added--;
      removed--;
    } else return raw();
  }
  return hunks && !removed && !added ? rows : raw();
}

const tokens =
  /(#.*|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|\b[A-Za-z_]\w*\b|\b\d+(?:\.\d+)?\b)/g;
const keywords = new Set(
  "def return if else elif class import from raise async await for in try except with as not and or pass while finally lambda yield assert break continue match case".split(
    " ",
  ),
);
export function highlight(line) {
  let position = 0;
  return line.split(tokens).map((text, index) => {
    position += text.length;
    let type = "";
    if (index % 2) {
      if (text[0] === "#") type = "comment";
      else if (/^["']/.test(text)) type = "string";
      else if (/^\d|^(?:None|True|False)$/.test(text)) type = "number";
      else if (keywords.has(text)) type = "keyword";
      else if (line[position] === "(") type = "fn";
    }
    return { text, type };
  });
}
