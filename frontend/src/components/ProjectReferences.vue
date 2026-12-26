<script setup>
import { useReviewStore } from "../stores/review.js";
const review = useReviewStore();
</script>

<template>
  <section>
    <div class="panelhead">
      <svg><use href="#book" /></svg>
      <h2>Project references</h2>
      <label class="toggle"
        >Include in review
        <input
          type="checkbox"
          id="refs"
          role="switch"
          :disabled="review.busy"
          :checked="review.references"
          @change="review.preview({ references: $event.target.checked })"
        />
      </label>
    </div>
    <div id="passages">
      <p v-if="!review.references">
        Turn this on to include matching rules from your project docs.
      </p>
      <p v-else-if="review.phase === 'Loading'">Looking for project rules…</p>
      <p v-else-if="!review.snapshot">No references loaded.</p>
      <p v-else-if="!review.passages.length">
        No matching rules fit alongside this code.
      </p>
      <div v-for="record in review.passages" :key="record.source">
        <b>{{ record.source }}</b
        >{{ record.text }}
      </div>
    </div>
  </section>
</template>
