<script setup>
import { useReviewStore } from "../stores/review.js";
import { useHistoryStore } from "../stores/history.js";
import Icon from "./Icon.vue";
const review = useReviewStore(),
  history = useHistoryStore();
function select(event) {
  const path = event.target.value;
  event.target.value = review.path;
  if (review.mayReplace(history.rows)) review.preview({ path });
}
function scope(diff) {
  if (diff !== review.diff && review.mayReplace(history.rows))
    review.preview({ diff });
}
</script>
<template>
  <div class="toolbar">
    <h1 :title="review.path">
      <small v-if="review.path.includes('/')">{{
        review.path.slice(0, review.path.lastIndexOf("/") + 1)
      }}</small
      >{{ review.path.split("/").pop() || "Code review" }}
    </h1>
    <select
      id="file"
      aria-label="Python file"
      :disabled="review.busy"
      :value="review.path"
      @change="select"
    >
      <option v-if="!review.files.length" value="">No Python files</option>
      <option v-for="path in review.files" :key="path" :value="path">
        {{ path }}
      </option>
    </select>
    <div class="segment" role="group" aria-label="Review scope">
      <button
        id="whole"
        :disabled="review.busy"
        :aria-pressed="!review.diff"
        @click="scope(false)"
      >
        Whole file
      </button>
      <button
        id="diff"
        :disabled="review.busy"
        :aria-pressed="review.diff"
        title="Saved changes since HEAD"
        @click="scope(true)"
      >
        Git diff
      </button>
    </div>
    <button
      id="refresh"
      class="square"
      :disabled="review.busy"
      title="Reload files and preview"
      aria-label="Refresh preview"
      @click="review.mayReplace(history.rows) && review.refresh()"
    >
      <Icon name="refresh" />
    </button>
    <button
      id="run"
      class="primary"
      :disabled="review.busy || !review.snapshot"
      @click="review.mayReplace(history.rows) && review.run()"
    >
      <Icon name="run" />{{
        review.phase === "Reviewing" ? "Reviewing…" : "Run review"
      }}
    </button>
  </div>
</template>
