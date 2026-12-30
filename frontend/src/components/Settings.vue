<script setup>
import { useReviewStore } from "../stores/review.js";
import { useHistoryStore } from "../stores/history.js";
const review = useReviewStore(),
  history = useHistoryStore();
function changeRefs(event) {
  const references = event.target.checked;
  event.target.checked = review.references;
  if (review.mayReplace(history.rows)) review.preview({ references });
}
</script>
<template>
  <div class="page settings">
    <h1>Settings</h1>
    <section class="paper block">
      <h2>Local configuration</h2>
      <dl>
        <dt>Current model</dt>
        <dd class="mono">{{ review.model || "Unavailable" }}</dd>
        <dt>Ollama connection</dt>
        <dd>
          {{ review.lastModel }}
          {{
            review.lastResponse
              ? new Date(review.lastResponse).toLocaleString()
              : ""
          }}
          <p>
            Status reflects the last review in this tab. RepoGuard has no live
            health check.
          </p>
        </dd>
        <dt>Processing</dt>
        <dd>Local Ollama · Loopback only</dd>
      </dl>
    </section>
    <section class="paper block">
      <h2>Repository access</h2>
      <dl>
        <dt>Selected repository</dt>
        <dd>{{ review.root || "Unavailable" }}</dd>
        <dt>Review scope</dt>
        <dd>
          One Python file or its Git diff against HEAD. Change repositories by
          restarting the dashboard in the intended workspace.
        </dd>
        <dt>Saved reports</dt>
        <dd>
          {{
            history.error ||
            history.rows.length + " of 20 saved in this browser."
          }}
          <a href="#/history">Manage history</a>
          <p>Reports may contain private code. Saving asks for confirmation.</p>
        </dd>
      </dl>
    </section>
    <section class="paper block">
      <h2>Review preferences</h2>
      <p>
        These choices reset on reload. Changing references refreshes your
        preview.
      </p>
      <label
        ><input
          type="checkbox"
          :disabled="review.busy"
          :checked="review.references"
          @change="changeRefs"
        />Include matching project references</label
      >
      <label
        ><input type="checkbox" v-model="review.wrap" />Wrap long lines in the
        source viewer</label
      >
    </section>
  </div>
</template>
