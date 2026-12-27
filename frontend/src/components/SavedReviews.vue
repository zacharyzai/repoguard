<script setup>
import { computed, ref } from "vue";
import { useReviewStore } from "../stores/review.js";
import { useHistoryStore } from "../stores/history.js";
import ReviewText from "./ReviewText.vue";

const review = useReviewStore();
const history = useHistoryStore();
const dialog = ref(null);
const selectedId = ref("");
const selected = computed(() =>
  history.rows.find((row) => row.id === selectedId.value),
);
const sameScope = computed(
  () =>
    selected.value?.path === review.path && selected.value.diff === review.diff,
);
const comparison = computed(() => {
  if (!sameScope.value)
    return "Choose the same file and review scope to compare reports.";
  if (!review.snapshot) return "No preview to compare.";
  return selected.value.snapshot === review.snapshot
    ? "Source and references match the current preview."
    : "Source or references differ from the current preview.";
});

const reports = computed(() => {
  const items = [{ label: "Saved", row: selected.value }];
  if (
    sameScope.value &&
    review.latest &&
    selected.value.id !== review.latest.id
  ) {
    items.push({ label: "Current", row: review.latest });
  }
  return items;
});

function describe(row) {
  return [
    new Date(row.time).toLocaleString(),
    row.diff ? "Git diff" : "Whole file",
    row.model,
    row.paths.length + (row.paths.length === 1 ? " reference" : " references"),
  ].join(" · ");
}

function open() {
  history.load(review.workspace);
  selectedId.value = "";
  dialog.value.showModal();
}

function remove() {
  if (!confirm("Delete this review from this browser?")) return;
  try {
    history.remove(review.workspace, selectedId.value);
    selectedId.value = "";
  } catch {
    history.error = "Couldn’t delete this review.";
  }
}

defineExpose({ open });
</script>

<template>
  <dialog id="library" ref="dialog" aria-labelledby="historyTitle">
    <div class="panelhead">
      <h2 id="historyTitle">Saved reviews</h2>
      <button id="closeHistory" @click="dialog.close()">Close</button>
    </div>
    <div class="historyBody">
      <p>
        Saved in this browser for this repository. Reviews can quote private
        code. You can keep up to 20 reviews.
      </p>
      <div v-if="!selected" id="savedList">
        <p v-if="!history.rows.length && !history.error" class="mt-3">
          No reviews saved yet.
        </p>
        <button
          v-for="row in history.rows"
          :key="row.id"
          @click="
            selectedId = row.id;
            dialog.scrollTop = 0;
          "
        >
          <strong>{{ row.path }}</strong>
          <small>{{ describe(row) }}</small>
        </button>
      </div>
      <div v-else id="comparison">
        <button id="back" @click="selectedId = ''">← All saved reviews</button>
        <h3 id="reviewPath">{{ selected.path }}</h3>
        <p id="match">{{ comparison }}</p>
        <div class="compareGrid">
          <section v-for="item in reports" :key="item.row.id">
            <h3>{{ item.label }} · UNVERIFIED</h3>
            <p class="small">
              {{ describe(item.row) }} {{ item.row.paths.join(", ") }}
            </p>
            <div
              v-if="item.row.staticReport"
              class="text-break mb-2"
              style="white-space: pre-wrap"
            >
              {{ item.row.staticReport }}
            </div>
            <strong>Model-suspected · UNVERIFIED</strong>
            <ReviewText :findings="item.row.findings" />
          </section>
        </div>
        <button id="remove" @click="remove">Delete saved review</button>
      </div>
      <p role="status" id="historyNotice">{{ history.error }}</p>
    </div>
  </dialog>
</template>
