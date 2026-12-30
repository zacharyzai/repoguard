<script setup>
import { ref, computed, watch, nextTick } from "vue";
import { useReviewStore } from "../stores/review.js";
import { useHistoryStore } from "../stores/history.js";
import Icon from "./Icon.vue";
const review = useReviewStore(),
  history = useHistoryStore();
const query = ref(""),
  list = ref(null);
const matches = computed(() =>
  review.files.filter((p) =>
    p.toLowerCase().includes(query.value.trim().toLowerCase()),
  ),
);
function select(path) {
  if (path !== review.path && review.mayReplace(history.rows))
    review.preview({ path });
}
watch(
  () => review.path,
  async () => {
    query.value = "";
    await nextTick();
    list.value
      ?.querySelector("[aria-current]")
      ?.scrollIntoView({ block: "nearest" });
  },
);
</script>
<template>
  <section class="browser">
    <div class="eyeline">
      Python files <span>{{ review.files.length }}</span>
    </div>
    <label class="filter"
      ><Icon name="search" /><input
        type="search"
        placeholder="Filter files…"
        v-model="query"
        aria-label="Filter Python files"
    /></label>
    <div class="filelist" ref="list">
      <button
        v-for="path in matches"
        :key="path"
        :title="path"
        :disabled="review.busy"
        :aria-current="path === review.path ? 'true' : undefined"
        @click="select(path)"
      >
        <Icon name="file" /><span
          ><b>{{ path.split("/").pop() }}</b
          ><small v-if="path.includes('/')">{{
            path.slice(0, path.lastIndexOf("/"))
          }}</small></span
        >
      </button>
      <p v-if="!matches.length">
        {{
          query
            ? "No matching files."
            : review.busy
              ? "Loading…"
              : "No files loaded."
        }}
      </p>
    </div>
  </section>
</template>
