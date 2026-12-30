// Retain the original dashboard's key and record format across upgrades.
function key(workspace) {
  if (!workspace) throw new Error("No workspace selected.");
  return "repoguard:v1:" + workspace;
}

function validReview(row) {
  return (
    row &&
    ["id", "path", "model", "findings", "snapshot"].every(
      (field) => typeof row[field] === "string",
    ) &&
    Number.isFinite(row.time) &&
    (row.staticReport === undefined || typeof row.staticReport === "string") &&
    typeof row.diff === "boolean" &&
    Array.isArray(row.paths) &&
    row.paths.every((path) => typeof path === "string")
  );
}

export function readHistory(workspace) {
  const rows = JSON.parse(localStorage.getItem(key(workspace)) || "[]");
  if (!Array.isArray(rows) || !rows.every(validReview)) {
    throw new Error("Invalid saved reviews.");
  }
  return rows.map((row) => {
    const value = row.evidence;
    if (
      value &&
      typeof value.compared === "boolean" &&
      typeof value.error === "string" &&
      Array.isArray(value.findings) &&
      value.findings.every(
        (f) =>
          f &&
          typeof f.rule === "string" &&
          typeof f.message === "string" &&
          Number.isSafeInteger(f.line) &&
          f.line > 0 &&
          Number.isSafeInteger(f.column) &&
          f.column > 0,
      )
    )
      return row;
    const legacy = { ...row };
    delete legacy.evidence;
    return legacy;
  });
}

export function writeHistory(workspace, rows) {
  if (rows.length) localStorage.setItem(key(workspace), JSON.stringify(rows));
  else localStorage.removeItem(key(workspace));
}
