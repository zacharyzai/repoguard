<script setup>
import { computed, ref, nextTick, watch } from "vue";
import { useReviewStore } from "../stores/review.js";
import { useHistoryStore } from "../stores/history.js";
import { scope, freshness } from "../services/evidence.js";
import ReportActions from "./ReportActions.vue";
import EvidenceReport from "./EvidenceReport.vue";
import Icon from "./Icon.vue";
const id = defineModel({ type: String, required: true });
const history = useHistoryStore(),
  review = useReviewStore();
const query = ref(""),
  filter = ref("all"),
  compare = ref(false),
  notice = ref(""),
  heading = ref(null),
  search = ref(null);
const items = computed(() =>
  history.rows.filter(
    (r) =>
      (filter.value === "all" || r.diff === (filter.value === "diff")) &&
      [r.path, r.model, r.staticReport, r.findings, ...r.paths]
        .join(" ")
        .toLowerCase()
        .includes(query.value.trim().toLowerCase()),
  ),
);
const row = computed(() => history.rows.find((item) => item.id === id.value));
const comparable = computed(
  () =>
    review.latest &&
    row.value?.path === review.latest.path &&
    row.value.diff === review.latest.diff &&
    id.value !== review.latest.id,
);
function select(key) {
  id.value = key;
  notice.value = "";
  compare.value = false;
  nextTick(() => (key ? heading : search).value?.focus());
}
watch(row, (next, previous) => {
  if (!next && previous) {
    select("");
    notice.value = "This report is no longer saved.";
  }
});
function remove() {
  if (!confirm("Delete this review from this browser?")) return;
  try {
    history.remove(review.workspace, id.value);
    select("");
  } catch {
    notice.value = "Couldn’t delete this review. Check browser storage.";
  }
}
</script>
<template>
  <div class="page">
    <div class="heading">
      <h1>Review history</h1>
      <a href="#/review" class="button">Back to review</a>
    </div>
    <p>
      Saved in this browser for this repository ·
      {{ history.error ? "Unavailable" : history.rows.length + " of 20" }}.
      Reports can quote private code.
    </p>
    <p role="status" class="issue">{{ history.error || notice }}</p>
    <template v-if="!row">
      <div class="filters">
        <label class="filter"
          ><Icon name="search" /><input
            type="search"
            aria-label="Search reviews"
            placeholder="Search files, findings or models…"
            v-model="query"
            ref="search"
        /></label>
        <select aria-label="Filter by scope" v-model="filter">
          <option value="all">All scopes</option>
          <option value="whole">Whole file</option>
          <option value="diff">Git diff</option>
        </select>
      </div>
      <section class="paper">
        <h2 class="sectionBar">
          Saved reports <span class="count">{{ items.length }}</span>
        </h2>
        <button
          class="historyRow"
          v-for="item in items"
          :key="item.id"
          @click="select(item.id)"
        >
          <Icon name="file" /><span
            ><strong :title="item.path">{{ item.path }}</strong
            ><small
              >{{ scope(item) }} · {{ item.model }} ·
              {{ item.paths.length }} references</small
            ></span
          >
          <span
            >{{
              item.evidence
                ? item.evidence.findings.length +
                  (item.evidence.findings.length === 1
                    ? " Ruff diagnostic"
                    : " Ruff diagnostics")
                : "Open report"
            }}<small>{{ freshness(item, review) }}</small></span
          >
          <time>{{ new Date(item.time).toLocaleString() }}</time
          ><Icon name="next" />
        </button>
        <div class="emptyNote" v-if="!items.length && !history.error">
          <p>
            {{
              history.rows.length
                ? "No matching reviews."
                : "No reports saved yet. Use Save locally after a review."
            }}
          </p>
          <button
            v-if="history.rows.length"
            @click="
              filter = 'all';
              query = '';
            "
          >
            Clear filters
          </button>
          <a v-else href="#/review">Open code review →</a>
        </div>
      </section>
    </template>
    <template v-else>
      <div class="filters">
        <button @click="select('')">← All saved reviews</button>
        <button
          v-if="comparable"
          :aria-pressed="compare"
          @click="compare = !compare"
        >
          Compare with current
        </button>
        <button class="end danger" @click="remove">Delete saved review</button>
      </div>
      <h2 ref="heading" tabindex="-1" class="reportPath">{{ row.path }}</h2>
      <p :class="{ issue: freshness(row, review) === 'Stale preview' }">
        {{ freshness(row, review) }} ·
        {{
          row.path !== review.path || row.diff !== review.diff
            ? "Select the same file and scope to compare."
            : !review.snapshot
              ? "No preview available."
              : row.snapshot === review.snapshot
                ? "Source and references match the loaded preview."
                : "Source or references differ from the loaded preview."
        }}
        Refresh the preview to check disk changes.
      </p>
      <div class="reports">
        <section
          class="paper"
          v-for="item in compare && comparable ? [row, review.latest] : [row]"
          :key="item.id"
        >
          <div class="sectionBar">
            <h2>
              {{ item.id === row.id ? "Saved" : "Current" }} · {{ scope(item) }}
            </h2>
            <span class="end">Unverified</span>
          </div>
          <div class="metadata">
            {{ new Date(item.time).toLocaleString() }} · {{ item.model
            }}<br />References: {{ item.paths.join(", ") || "None recorded" }}
          </div>
          <ReportActions :row="item" />
          <EvidenceReport :row="item" />
        </section>
      </div>
    </template>
  </div>
</template>
