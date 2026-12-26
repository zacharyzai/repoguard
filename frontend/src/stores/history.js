import { defineStore } from "pinia";
import { readHistory, writeHistory } from "../services/history.js";

export const useHistoryStore = defineStore("history", {
  state: () => ({ rows: [], error: "" }),

  actions: {
    load(workspace) {
      try {
        this.rows = readHistory(workspace);
        this.error = "";
      } catch {
        this.rows = [];
        this.error = "Couldn’t read this browser’s saved reviews.";
      }
    },

    save(workspace, review) {
      const others = readHistory(workspace).filter(
        (row) => row.id !== review.id,
      );
      writeHistory(workspace, [review, ...others.slice(0, 19)]);
      this.load(workspace);
    },

    remove(workspace, id) {
      const remaining = readHistory(workspace).filter((row) => row.id !== id);
      writeHistory(workspace, remaining);
      this.load(workspace);
    },
  },
});
