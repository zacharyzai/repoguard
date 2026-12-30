<script setup>
import { ref } from "vue";
import { useReviewStore } from "../stores/review.js";
import { useHistoryStore } from "../stores/history.js";
import Icon from "./Icon.vue";
const review = useReviewStore(),
  history = useHistoryStore(),
  open = ref(false);
function toggle(event) {
  const references = event.target.checked;
  event.target.checked = review.references;
  if (review.mayReplace(history.rows)) {
    open.value = references;
    review.preview({ references });
  }
}
</script>
<template>
  <section class="refs paper">
    <div class="sectionBar">
      <button
        aria-controls="passages"
        :aria-expanded="open"
        @click="open = !open"
      >
        <Icon name="book" />Project references
        <span v-if="review.references" class="count">{{
          review.passages.length
        }}</span
        ><Icon name="down" />
      </button>
      <label class="switcher"
        >Include in review
        <input
          type="checkbox"
          id="refs"
          role="switch"
          :disabled="review.busy"
          :checked="review.references"
          @change="toggle"
      /></label>
    </div>
    <div class="reveal" :class="{ shown: open }" :inert="!open">
      <div>
        <div id="passages">
          <p v-if="!review.references">
            Enable project references to preview matching documentation before
            you run a review.
          </p>
          <p v-else-if="review.phase === 'Loading'">
            Looking for matching rules…
          </p>
          <p v-else-if="!review.snapshot">Preview required.</p>
          <p v-else-if="!review.passages.length">
            No matching passages fit alongside the selected code.
          </p>
          <div v-for="record in review.passages" :key="record.source">
            <b class="mono">{{ record.source }}</b>
            <p>{{ record.text }}</p>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
