<script setup>
import { computed, onUnmounted, ref, watch } from "vue";
import { useReviewStore } from "../stores/review.js";
import { unavailable } from "../services/evidence.js";
import Icon from "./Icon.vue";
import ReviewArt from "./ReviewArt.vue";
import EvidenceReport from "./EvidenceReport.vue";
import EvidenceKey from "./EvidenceKey.vue";
import ReportActions from "./ReportActions.vue";
defineEmits(["locate"]);
const review = useReviewStore();
const elapsed = ref(0);
let clock;
watch(
  () => review.phase,
  (phase) => {
    clearInterval(clock);
    if (phase === "Reviewing") {
      elapsed.value = 0;
      const start = Date.now();
      clock = setInterval(
        () => (elapsed.value = Math.floor((Date.now() - start) / 1000)),
        1000,
      );
    }
  },
  { immediate: true },
);
onUnmounted(() => clearInterval(clock));
const issue = computed(() => ["Error", "Paused"].includes(review.phase));
const partial = computed(
  () =>
    review.latest?.findings === unavailable || !!review.latest?.evidence?.error,
);
const state = computed(() =>
  review.latest ? (partial.value ? "Partial" : "Complete") : review.phase,
);
const title = computed(
  () =>
    ({
      Loading: "Preparing preview…",
      Paused: "Preview unavailable",
      Error: "Review stopped",
      Reviewing: "Reviewing locally",
      Unchanged: "No changes since HEAD",
    })[review.phase] || "Ready for review",
);
const ruff = computed(() => review.latest?.evidence);
const active = computed(() => review.phase === "Reviewing");
</script>
<template>
  <section class="paper results" aria-labelledby="findings">
    <div class="sectionBar">
      <Icon name="pulse" />
      <h2 id="findings">Findings</h2>
      <span
        class="phase end"
        :class="{
          issue,
          completed: review.latest && !partial,
          partial,
          waiting: active,
        }"
        role="status"
        ><i></i>{{ state }}</span
      >
    </div>
    <div v-if="!review.latest" class="standby" :key="title">
      <ReviewArt v-if="!issue" />
      <Icon v-else name="info" />
      <h3>{{ title }}</h3>
      <p v-if="issue" role="alert">{{ review.error }}</p>
      <p v-else-if="active">
        Waiting for the review response ·
        <span class="mono" aria-live="off">{{ elapsed }}s</span>
      </p>
      <p v-else-if="review.phase === 'Unchanged'">
        Switch to Whole file to review the saved source.
      </p>
      <p v-else-if="review.phase === 'Loading'">Reading the selected file.</p>
      <p v-else>
        Run a review to see Ruff diagnostics and model suggestions for this
        {{ review.diff ? "diff" : "file" }}.
      </p>
      <button v-if="issue" @click="review.refresh()">
        <Icon name="refresh" />Refresh preview
      </button>
      <button
        v-if="review.phase === 'Unchanged'"
        @click="review.preview({ diff: false })"
      >
        Show whole file
      </button>
    </div>
    <template v-else>
      <ReportActions :row="review.latest" :key="review.latest.id" live />
      <EvidenceReport
        :row="review.latest"
        :key="review.latest.id"
        linkable
        @locate="(line, back) => $emit('locate', line, back)"
      />
    </template>
    <section class="evidence">
      <div class="subhead">
        <h3>Validation evidence</h3>
        <EvidenceKey />
      </div>
      <div class="evidenceRow">
        <Icon name="code" />Ruff
        <span class="end" :class="{ issue: ruff?.error }">{{
          ruff?.error
            ? "Incomplete"
            : ruff
              ? ruff.findings.length +
                (ruff.findings.length === 1 ? " diagnostic" : " diagnostics")
              : review.latest
                ? "See report"
                : active
                  ? "Pending"
                  : "Not run"
        }}</span>
      </div>
      <div class="evidenceRow">
        <Icon name="box" />Runtime validation <span class="end">CLI only</span>
      </div>
      <div v-if="review.latest" class="evidenceRow">
        <Icon name="info" />Model claims
        <span class="end">{{
          review.latest.findings === unavailable ? "Unavailable" : "Unverified"
        }}</span>
      </div>
    </section>
  </section>
</template>
