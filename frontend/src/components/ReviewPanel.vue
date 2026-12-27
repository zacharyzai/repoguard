<script setup>
import { computed, onUnmounted, ref, watch } from "vue";
import { useReviewStore } from "../stores/review.js";
import { useHistoryStore } from "../stores/history.js";
import ReviewArt from "./ReviewArt.vue";
import ReviewText from "./ReviewText.vue";

const review = useReviewStore();
const history = useHistoryStore();
const notice = ref("");
const elapsed = ref(0);
const copied = ref(false);
const saved = computed(() =>
  history.rows.some((row) => row.id === review.latest?.id),
);
let clock, resetCopy;

watch(
  () => review.phase,
  (phase) => {
    notice.value = "";
    copied.value = false;
    clearInterval(clock);
    if (phase === "Reviewing") {
      elapsed.value = 0;
      const start = Date.now();
      clock = setInterval(() => {
        elapsed.value = Math.floor((Date.now() - start) / 1000);
      }, 1000);
    }
  },
);
onUnmounted(() => {
  clearInterval(clock);
  clearTimeout(resetCopy);
});

const message = computed(() => {
  switch (review.phase) {
    case "Loading":
      return ["Preparing preview…", "Reading your file locally."];
    case "Reviewing":
      return [
        "Review in progress",
        "Waiting for local Ollama · " + elapsed.value + "s",
      ];
    case "Paused":
      return ["Couldn’t load preview", review.error];
    case "Error":
      return ["Review stopped", review.error];
    case "Unchanged":
      return [
        "No changes to review",
        "Choose Whole file to check the entire file.",
      ];
    default:
      return [
        "Ready to review",
        "Click Run review to see possible bugs, suggested tests, and ways to fix them.",
      ];
  }
});

const markdown = computed(() => {
  const row = review.latest;
  if (!row) return "";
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
});

async function copyReport() {
  try {
    await navigator.clipboard.writeText(markdown.value);
    copied.value = true;
    resetCopy = setTimeout(() => {
      copied.value = false;
    }, 1800);
  } catch {
    notice.value = "Clipboard unavailable. Download the report instead.";
  }
}

function saveLocally() {
  if (
    !confirm(
      "Save this review in this browser? It may quote private code. " +
        "Anyone using this profile can read it. Only the latest 20 saved reviews are kept.",
    )
  )
    return;
  try {
    history.save(review.workspace, review.latest);
    notice.value = "";
  } catch {
    notice.value =
      "Browser storage unavailable or full. Download the report instead.";
  }
}

function downloadReport() {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([markdown.value], { type: "text/markdown" }),
  );
  link.download = "repoguard-review.md";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 5000);
}
</script>

<template>
  <section class="results" :aria-busy="review.busy">
    <div class="panelhead">
      <svg><use href="#spark" /></svg>
      <h2>Code review</h2>
      <span id="status" role="status" :class="{ warn: review.latest }">{{
        review.phase
      }}</span>
    </div>
    <div v-if="review.latest" id="report">
      <div v-if="review.latest.staticReport" class="mb-3 pb-2 border-bottom">
        <strong>Tool-detected · Ruff</strong>
        <div class="text-break" style="white-space: pre-wrap">
          {{ review.latest.staticReport }}
        </div>
      </div>
      <p>Model-suspected · Check each AI finding against the code.</p>
      <ReviewText :findings="review.latest.findings" />
      <button id="copy" @click="copyReport">
        <svg><use href="#icon-copy" /></svg>
        <span>{{ copied ? "Copied" : "Copy report" }}</span>
      </button>
      <button id="keep" :disabled="saved" @click="saveLocally">
        {{ saved ? "Saved" : "Save locally" }}
      </button>
      <button id="save" @click="downloadReport">Download .md</button>
      <div id="notice" role="status">{{ notice }}</div>
    </div>
    <div v-else id="empty" class="empty">
      <ReviewArt />
      <h3 id="message">{{ message[0] }}</h3>
      <p id="hint">{{ message[1] }}</p>
    </div>
    <div class="model">
      Ollama <span id="model">{{ review.model }}</span>
    </div>
  </section>
</template>
