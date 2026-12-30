import { observations, unavailable } from "../services/evidence.js";
import { defineStore } from "pinia";
import { listFiles, previewFile, runReview } from "../services/api.js";

export const useReviewStore = defineStore("review", {
  state: () => ({
    root: "",
    workspace: "",
    files: [],
    model: "",
    path: "",
    diff: false,
    references: false,
    code: "",
    passages: [],
    snapshot: "",
    phase: "Idle",
    error: "",
    latest: null,
    lastModel: "Unchecked",
    lastResponse: null,
    wrap: false,
  }),

  getters: {
    busy: (state) => ["Loading", "Reviewing"].includes(state.phase),
    settings: (state) => ({
      path: state.path,
      diff: state.diff,
      references: state.references,
      snapshot: state.snapshot,
    }),
  },

  actions: {
    // Space for unsaved work is scoped to the active preview.
    mayReplace(saved) {
      return (
        !this.latest ||
        saved.some((row) => row.id === this.latest.id) ||
        confirm(
          "Replace the unsaved review? Cancel to save or download it first.",
        )
      );
    },
    // A new preview invalidates the previous model response immediately.
    async preview(changes = {}, refresh = false) {
      if (this.busy) return;
      this.$patch({
        phase: "Loading",
        latest: null,
        snapshot: "",
        error: "",
        code: "",
        passages: [],
        ...changes,
      });
      try {
        if (refresh || !this.workspace) await this.loadFiles();
        if (!this.path) throw new Error("No supported Python files here.");
        const data = await previewFile(this.settings);
        if (!data.code.trim()) {
          this.phase = "Unchanged";
          return;
        }
        this.code = data.code;
        this.snapshot = data.snapshot;
        this.passages = data.references;
        this.phase = "Ready";
      } catch (error) {
        this.error = error.message;
        this.phase = "Paused";
      }
    },

    async loadFiles() {
      const data = await listFiles();
      if (this.workspace && this.workspace !== data.workspace) {
        throw new Error("The repository changed. Reload this page.");
      }
      this.workspace = data.workspace;
      this.root = data.root;
      this.model = data.model;
      this.files = data.files;
      const preferred = this.path || "examples/buggy_code.py";
      this.path = this.files.includes(preferred)
        ? preferred
        : this.files[0] || "";
    },

    refresh() {
      return this.preview({}, true);
    },

    async run() {
      if (this.busy || !this.snapshot) return;
      this.phase = "Reviewing";
      this.latest = null;
      this.error = "";
      try {
        const result = await runReview(this.settings);
        this.lastResponse = Date.now();
        this.lastModel =
          result.findings === unavailable ? "Unavailable" : "Response received";
        this.latest = {
          evidence: observations(result.ruff),
          ...this.settings,
          id: crypto.randomUUID(),
          time: Date.now(),
          paths: this.passages.map((item) => item.source),
          model: this.model,
          findings: result.findings,
          staticReport: result.static_report,
        };
        this.phase = "UNVERIFIED";
      } catch (error) {
        // A rejected snapshot needs a fresh preview before another review.
        if (error.message?.includes("Refresh the preview")) this.snapshot = "";
        this.phase = "Error";
        this.error = error.message;
      }
    },
  },
});
