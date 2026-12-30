<script setup>
import { computed } from "vue";
import { useReviewStore } from "../stores/review.js";
import { useHistoryStore } from "../stores/history.js";
import Icon from "./Icon.vue";
import { scope } from "../services/evidence.js";
const review = useReviewStore(),
  history = useHistoryStore();
defineEmits(["open"]);
const recent = computed(() =>
  [...history.rows].sort((a, b) => b.time - a.time).slice(0, 5),
);
const latest = computed(() => review.latest || recent.value[0]);
</script>
<template>
  <div class="page">
    <div class="heading">
      <h1>Overview</h1>
      <a class="button primary" href="#/review"
        >{{ review.latest || review.busy ? "Resume review" : "Open review" }}
        <Icon name="next"
      /></a>
    </div>
    <div class="paper overviewGrid">
      <section class="block">
        <h2>Selected repository</h2>
        <h3 class="repoTitle">
          <Icon name="folder" />{{ review.root || "No workspace loaded" }}
        </h3>
        <p>
          {{ review.files.length }} Python files available ·
          {{ review.latest ? "Report available" : review.phase }}
        </p>
        <a href="#/review" class="linkText"
          >{{ review.path || "Choose a file" }} →</a
        >
        <p v-if="review.error" class="issue">{{ review.error }}</p>
      </section>
      <section class="block">
        <h2>Local model</h2>
        <h3 class="repoTitle mono">
          {{ review.model || "Configuration unavailable" }}
        </h3>
        <p>
          Ollama · {{ review.lastModel }}
          {{
            review.lastResponse
              ? new Date(review.lastResponse).toLocaleTimeString()
              : ""
          }}
        </p>
        <a href="#/settings" class="linkText">Connection details →</a>
      </section>
    </div>
    <section class="paper block">
      <div class="subhead">
        <h2>Review activity</h2>
        <a href="#/history">View history →</a>
      </div>
      <p v-if="history.error" class="issue">{{ history.error }}</p>
      <p v-else>
        {{ history.rows.length }} of 20 saved in this browser. The list shows
        the latest saved reports by review time.
      </p>
      <button
        v-for="r in recent"
        :key="r.id"
        class="historyRow"
        @click="$emit('open', r.id)"
      >
        <Icon name="file" /><strong :title="r.path">{{ r.path }}</strong
        ><span>{{ scope(r) }}</span
        ><time>{{ new Date(r.time).toLocaleString() }}</time
        ><Icon name="next" />
      </button>
      <p v-if="!recent.length && !history.error" class="emptyNote">
        No saved reviews yet. Use Save locally on a completed review to keep a
        report here.
      </p>
    </section>
    <section class="paper block">
      <h2>Recent findings</h2>
      <template v-if="latest">
        <p>
          {{ latest.path }} ·
          {{ review.latest ? "Current review" : "Latest saved report" }} ·
          {{ scope(latest) }}
        </p>
        <div class="raw" v-if="latest.staticReport">
          {{ latest.staticReport }}
        </div>
        <p v-else>Static evidence unavailable.</p>
        <a v-if="review.latest" href="#/review" class="linkText"
          >Open current review →</a
        >
        <button v-else @click="$emit('open', latest.id)">Open report</button>
      </template>
      <p v-else>Ruff observations will appear here after a review.</p>
    </section>
  </div>
</template>
