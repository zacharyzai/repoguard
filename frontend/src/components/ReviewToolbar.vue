<script setup>
import { useReviewStore } from "../stores/review.js";
const review = useReviewStore();
</script>

<template>
  <div class="toolbar">
    <label class="picker">
      <svg><use href="#icon-file" /></svg>
      <select
        id="file"
        aria-label="Python file"
        :disabled="review.busy"
        :value="review.path"
        @change="review.preview({ path: $event.target.value })"
      >
        <option v-for="path in review.files" :key="path" :value="path">
          {{ path }}
        </option>
      </select>
    </label>
    <div class="modes" role="group" aria-label="Review scope">
      <button
        id="whole"
        :disabled="review.busy"
        :aria-pressed="!review.diff"
        @click="review.preview({ diff: false })"
      >
        Whole file
      </button>
      <button
        id="diff"
        :disabled="review.busy"
        :aria-pressed="review.diff"
        @click="review.preview({ diff: true })"
      >
        Git diff
      </button>
    </div>
    <button
      id="refresh"
      :disabled="review.busy"
      title="Reload files and preview"
      aria-label="Refresh preview"
      @click="review.refresh()"
    >
      <svg><use href="#icon-refresh" /></svg>
    </button>
    <button
      id="run"
      :disabled="review.busy || !review.snapshot"
      @click="review.run()"
    >
      <span
        v-if="review.phase === 'Reviewing'"
        class="spinner-border spinner-border-sm"
      ></span>
      <svg v-else><use href="#spark" /></svg>
      {{ review.phase === "Reviewing" ? "Reviewing…" : "Run review" }}
    </button>
  </div>
  <p class="scope-note">
    {{
      review.diff
        ? "Git diff shows saved changes since your last commit. Green lines were added and red lines were removed."
        : "Whole file includes every line, even if you haven’t made any changes."
    }}
  </p>
</template>
