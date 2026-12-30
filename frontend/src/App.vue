<script setup>
import { computed, onMounted, onUnmounted, ref, watch, nextTick } from "vue";
import { useReviewStore } from "./stores/review.js";
import { useHistoryStore } from "./stores/history.js";
import Icon from "./components/Icon.vue";
import Overview from "./components/Overview.vue";
import Workspace from "./components/Workspace.vue";
import Settings from "./components/Settings.vue";
import SavedReviews from "./components/SavedReviews.vue";
import FileBrowser from "./components/FileBrowser.vue";

const review = useReviewStore(),
  history = useHistoryStore();
const routes = {
  overview: "Overview",
  review: "Code review",
  history: "History",
  settings: "Settings",
};
function current() {
  const name = location.hash.slice(2);
  return location.hash.startsWith("#/") && Object.hasOwn(routes, name)
    ? name
    : "review";
}
const page = ref(current());
const reportId = ref("");
const main = ref(null);
function change() {
  page.value = current();
  window.scrollTo(0, 0);
  document.title = routes[page.value] + " · RepoGuard";
  nextTick(() => main.value?.focus({ preventScroll: true }));
}
function openReport(id) {
  reportId.value = id;
  location.hash = "/history";
}
function refreshHistory() {
  if (review.workspace) history.load(review.workspace);
}
watch(() => review.workspace, refreshHistory);
const state = computed(() =>
  review.phase === "Reviewing" ? "Reviewing" : review.lastModel,
);
onMounted(() => {
  change();
  review.refresh();
  window.addEventListener("hashchange", change);
  window.addEventListener("storage", refreshHistory);
});
onUnmounted(() => {
  window.removeEventListener("hashchange", change);
  window.removeEventListener("storage", refreshHistory);
});
</script>
<template>
  <a href="#main" class="skip" @click.prevent="main.focus()">Skip to content</a>
  <div class="shell">
    <aside class="rail">
      <a href="#/review" class="brand" aria-label="RepoGuard code review">
        <svg viewBox="0 0 32 35" aria-hidden="true">
          <path fill="#242920" d="M16 0 30 5v11q0 11-14 18Q2 27 2 16V5z" />
          <path
            stroke="#c1d987"
            stroke-linecap="round"
            stroke-linejoin="round"
            fill="none"
            stroke-width="2.4"
            d="m13 11-5 5 5 5m6-10 5 5-5 5"
          />
        </svg>
        RepoGuard</a
      >
      <nav aria-label="Main">
        <a
          v-for="(title, key) in routes"
          :key="key"
          :href="'#/' + key"
          :aria-current="page === key ? 'page' : undefined"
          @click="reportId = ''"
        >
          <Icon :name="key" />{{ title
          }}<span
            v-if="key === 'history' && history.rows.length"
            class="count"
            >{{ history.rows.length }}</span
          ></a
        >
      </nav>
      <FileBrowser v-show="page === 'review'" />
      <div class="footnote"><Icon name="lock" />Local workspace</div>
    </aside>
    <div class="stage">
      <header class="mast">
        <div class="crumb">
          <Icon name="folder" /><b :title="review.root">{{
            review.root || "Workspace"
          }}</b
          ><span>/</span>{{ routes[page] }}
        </div>
        <a
          href="#/settings"
          class="connection"
          :aria-label="
            'Ollama · ' +
            state +
            '. Based on reviews in this tab. See connection details.'
          "
          :title="'Last review in this tab. No live health check.'"
          ><i
            :class="{
              failed: state === 'Unavailable',
              responded: state === 'Response received',
            }"
          ></i
          >Ollama <span>· {{ state }}</span></a
        >
      </header>
      <main id="main" tabindex="-1" ref="main">
        <div v-show="page === 'review'"><Workspace /></div>
        <Overview v-if="page === 'overview'" @open="openReport" />
        <SavedReviews v-if="page === 'history'" v-model="reportId" />
        <Settings v-if="page === 'settings'" />
      </main>
    </div>
  </div>
</template>
