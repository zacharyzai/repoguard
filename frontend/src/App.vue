<script setup>
import { onMounted, onUnmounted, ref, watch } from "vue";
import { useReviewStore } from "./stores/review.js";
import { useHistoryStore } from "./stores/history.js";
import IconSymbols from "./components/IconSymbols.vue";
import ReviewToolbar from "./components/ReviewToolbar.vue";
import CodePreview from "./components/CodePreview.vue";
import ProjectReferences from "./components/ProjectReferences.vue";
import ReviewPanel from "./components/ReviewPanel.vue";
import SavedReviews from "./components/SavedReviews.vue";

const review = useReviewStore();
const history = useHistoryStore();
const library = ref(null);

function refreshHistory() {
  if (review.workspace) history.load(review.workspace);
}

watch(() => review.workspace, refreshHistory);
onMounted(() => {
  review.refresh();
  window.addEventListener("storage", refreshHistory);
});
onUnmounted(() => window.removeEventListener("storage", refreshHistory));
</script>

<template>
  <IconSymbols />
  <header>
    <div class="wrap bar">
      <div class="brand">
        <svg><use href="#shield" /></svg>RepoGuard
      </div>
      <span class="repo"
        ><svg><use href="#git" /></svg><b>{{ review.root }}</b></span
      >
      <span class="local"><i></i> Local workspace</span>
    </div>
  </header>
  <main class="wrap">
    <div class="pageTitle">
      <h1>Code review</h1>
      <button
        id="history"
        :disabled="review.busy || !review.workspace"
        @click="library.open()"
      >
        Saved reviews
        <span id="count">{{ history.error ? "–" : history.rows.length }}</span>
      </button>
    </div>
    <p class="subtitle">
      Choose a Python file, check the preview, then run your review.
    </p>
    <ReviewToolbar />
    <div class="row gy-3">
      <div class="left col-12 col-md-6 d-flex flex-column">
        <CodePreview />
        <ProjectReferences />
      </div>
      <div class="col-12 col-md-6">
        <ReviewPanel />
      </div>
    </div>
    <footer>
      <svg><use href="#shield" /></svg>Local review only. RepoGuard reads your
      code without running it.
    </footer>
  </main>
  <SavedReviews ref="library" />
</template>
