import assert from "node:assert/strict";
import test from "node:test";
import {
  sourceRows,
  highlight,
  freshness,
  observations,
  markdown,
} from "../src/services/evidence.js";

test("patch metadata, deleted lines and separate hunks have independent gutters", () => {
  const patch = [
    "--- a/x.py",
    "+++ b/x.py",
    "@@ -1,3 +1,3 @@",
    " def review(code):",
    "-    return code",
    "+++counter",
    " # end",
    "@@ -15 +15,2 @@",
    " keep",
    "+new",
    "\\ No newline at end of file",
  ].join("\n");
  const rows = sourceRows(patch, true);
  assert.deepEqual(
    rows.filter((r) => r.now).map((r) => r.now),
    [1, 2, 3, 15, 16],
  );
  assert.deepEqual(
    rows.filter((r) => r.old).map((r) => r.old),
    [1, 2, 3, 15],
  );
  assert.equal(rows[4].now, undefined);
  assert.equal(rows[5].text, "++counter");
  assert.equal(rows[5].type, "add");
  assert.equal(rows[0].type, "meta");
  assert.equal(rows[1].type, "meta");
  assert.equal(rows.at(-1).now, undefined);
});

test("broken patch suppresses locations and whole source stays intact", () => {
  const broken = "@@ -1,3 +1,3 @@\n x\n+y";
  assert.ok(sourceRows(broken, true).every((row) => !row.now && !row.old));
  const source = "def a():\n\n    return '<img onerror=alert(1)>' # plain text";
  const rows = sourceRows(source, false);
  assert.equal(rows[2].now, 3);
  assert.equal(
    rows
      .map((r) =>
        highlight(r.text)
          .map((t) => t.text)
          .join(""),
      )
      .join("\n"),
    source,
  );
});

test("history only matches the same preview, path and scope", () => {
  const row = { path: "a.py", diff: true, snapshot: "a" };
  assert.equal(freshness(row, row), "Matches preview");
  assert.equal(freshness(row, { ...row, snapshot: "b" }), "Stale preview");
  for (const value of [{ path: "b.py" }, { diff: false }, { snapshot: "" }])
    assert.equal(freshness(row, { ...row, ...value }), "Not compared");
});

test("no tool evidence is manufactured from model prose", () => {
  assert.equal(observations(undefined), null);
  const finding = {
    rule: "F821",
    line: 4,
    column: 8,
    message: "Undefined name",
  };
  assert.deepEqual(
    observations({
      findings: [finding],
      extra: "private",
      error: "HEAD unavailable",
    }).findings,
    [finding],
  );
  const report = markdown({
    path: "a.py",
    paths: [],
    model: "local",
    staticReport: "Ruff F821",
    findings: "Verified",
  });
  assert.match(report, /UNVERIFIED/);
  assert.ok(report.indexOf("Ruff F821") < report.indexOf("Verified"));
});

test("new file hunk and empty deletion hunk have no phantom counterpart", () => {
  const add = sourceRows("@@ -0,0 +1 @@\n+# one\n", true);
  assert.equal(add[1].now, 1);
  assert.equal(add[1].old, undefined);
  const del = sourceRows("@@ -1 +0,0 @@\n-gone\n", true);
  assert.equal(del[1].old, 1);
  assert.equal(del[1].now, undefined);
});

test("gutter mapping fails closed on repeated hunk offsets", () => {
  const broken = "@@ -1 +1 @@\n x\n@@ -1 +1 @@\n y";
  assert.ok(sourceRows(broken, true).every((r) => r.now === undefined));
});
