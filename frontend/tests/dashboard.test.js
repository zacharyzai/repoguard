import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";
import { createPinia, setActivePinia } from "pinia";
import { useReviewStore } from "../src/stores/review.js";
import { useHistoryStore } from "../src/stores/history.js";

const repo = {
  root: "test",
  workspace: "demo",
  model: "local",
  files: ["app/main.py", "examples/buggy_code.py"],
};

beforeEach(() => {
  setActivePinia(createPinia());
});

test("the reviewed preview and the selected file stay together", async (t) => {
  const calls = [];
  t.mock.method(globalThis, "fetch", async (url, options) => {
    calls.push([url, JSON.parse(options.body || "{}")]);
    const data = {
      "/api/files": repo,
      "/api/preview": {
        code: "return x / 0",
        snapshot: "hash",
        references: [],
      },
      "/api/review": {
        findings: "Check the divisor.",
        status: "UNVERIFIED",
        static_report: "[tool-detected] 1:8 F821 Undefined name `x`",
      },
    };
    return Response.json(data[url]);
  });

  const review = useReviewStore();
  await review.refresh();
  assert.equal(review.path, "examples/buggy_code.py");
  assert.equal(review.phase, "Ready");
  await review.run();
  assert.equal(review.latest.findings, "Check the divisor.");
  assert.equal(
    review.latest.staticReport,
    "[tool-detected] 1:8 F821 Undefined name `x`",
  );
  assert.equal(review.phase, "UNVERIFIED");
  assert.deepEqual(calls[2], [
    "/api/review",
    {
      path: "examples/buggy_code.py",
      diff: false,
      references: false,
      snapshot: "hash",
    },
  ]);

  const loading = review.preview({
    path: "app/main.py",
    diff: true,
    references: true,
  });
  assert.equal(review.latest, null);
  assert.equal(review.snapshot, "");
  assert.equal(review.busy, true);
  await loading;
  assert.deepEqual(calls[3], [
    "/api/preview",
    {
      path: "app/main.py",
      diff: true,
      references: true,
      snapshot: "",
    },
  ]);
});

test("a clean diff and denied preview both stop the review", async (t) => {
  const fetchMock = t.mock.method(globalThis, "fetch", async () =>
    Response.json({ code: "" }),
  );
  const review = useReviewStore();
  review.workspace = "demo";
  review.path = "demo.py";
  await review.preview({ diff: true });
  assert.equal(review.phase, "Unchanged");
  await review.run();

  fetchMock.mock.mockImplementation(async () =>
    Response.json({ error: "Denied" }, { status: 400 }),
  );
  await review.preview();
  await review.run();
  assert.equal(review.phase, "Paused");
  assert.equal(review.error, "Denied");
  assert.equal(fetchMock.mock.callCount(), 2);
});

test("saved reviews keep the previous dashboard format and 20-item limit", () => {
  const storage = new Map();
  globalThis.localStorage = {
    getItem: (key) => storage.get(key),
    setItem: (key, value) => storage.set(key, value),
    removeItem: (key) => storage.delete(key),
  };
  const row = {
    id: "first",
    path: "demo.py",
    time: 42,
    findings: "Division by zero",
    paths: [],
    model: "Qwen",
    snapshot: "hash",
    diff: false,
  };
  storage.set("repoguard:v1:demo", JSON.stringify([row]));
  const history = useHistoryStore();
  history.load("demo");
  assert.equal(history.rows[0].findings, row.findings);
  for (let i = 1; i <= 21; i++) history.save("demo", { ...row, id: String(i) });
  assert.equal(history.rows.length, 20);
  assert.equal(history.rows[0].id, "21");
  history.remove("demo", "21");
  assert.equal(history.rows.length, 19);
  history.load("other");
  assert.equal(history.rows.length, 0);
});

test("offline inference keeps static locations but no source in saved evidence", async (t) => {
  const { unavailable } = await import("../src/services/evidence.js");
  const review = useReviewStore();
  review.$patch({
    path: "invoice.py",
    code: "return cost",
    snapshot: "one",
    model: "local",
    workspace: "demo",
  });
  const finding = {
    rule: "F821",
    message: "Undefined name",
    line: 1,
    column: 8,
  };
  t.mock.method(globalThis, "fetch", async () =>
    Response.json({
      ruff: {
        error: null,
        findings: [finding],
        sha256: "one",
        head_sha256: "head",
      },
      static_report: "Ruff F821",
      findings: unavailable,
      status: "UNVERIFIED",
    }),
  );
  await review.run();
  assert.equal(review.lastModel, "Unavailable");
  assert.equal(review.phase, "UNVERIFIED");
  assert.equal(review.latest.evidence.compared, true);
  assert.deepEqual(review.latest.evidence.findings[0], finding);
  assert.equal(Object.hasOwn(review.latest, "code"), false);
  assert.equal(Object.hasOwn(review.latest, "passages"), false);
});

test("a rejected source snapshot requires a new preview", async (t) => {
  const review = useReviewStore();
  review.$patch({ snapshot: "outdated", path: "invoice.py" });
  const requests = t.mock.method(globalThis, "fetch", async () =>
    Response.json(
      { error: "File or references changed. Refresh the preview and retry." },
      { status: 400 },
    ),
  );
  await review.run();
  assert.equal(review.snapshot, "");
  assert.equal(review.latest, null);
  await review.run();
  assert.equal(requests.mock.callCount(), 1);
});

test("a non-JSON server response leaves an actionable error", async (t) => {
  const review = useReviewStore();
  t.mock.method(
    globalThis,
    "fetch",
    async () => new Response("private response", { status: 503 }),
  );
  await review.refresh();
  assert.equal(review.phase, "Paused");
  assert.match(review.error, /local server/);
  assert.doesNotMatch(review.error, /private response/);
});
