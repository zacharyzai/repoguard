<script setup>
import { computed, ref, onUnmounted } from "vue";
import { useReviewStore } from "../stores/review.js";
import { useHistoryStore } from "../stores/history.js";
import { markdown } from "../services/evidence.js";
import Icon from "./Icon.vue";
const props = defineProps({
  row: { type: Object, required: true },
  live: Boolean,
});
const review = useReviewStore(),
  history = useHistoryStore();
const saved = computed(() =>
  history.rows.some((row) => row.id === props.row.id),
);
const notice = ref(""),
  failure = ref(false);
let timer;
function notify(text, error = false) {
  clearTimeout(timer);
  failure.value = error;
  notice.value = text;
  if (!error) timer = setTimeout(() => (notice.value = ""), 2400);
}
onUnmounted(() => clearTimeout(timer));
async function copy() {
  try {
    await navigator.clipboard.writeText(markdown(props.row));
    notify("Report copied");
  } catch {
    notify("Clipboard unavailable. Download the report instead.", true);
  }
}
function save() {
  if (
    !confirm(
      "Save in this browser? This report can quote private code. Anyone using this profile can read it. Only 20 reviews are kept." +
        (history.rows.length >= 20
          ? " Saving will replace the oldest report."
          : ""),
    )
  )
    return;
  try {
    history.save(review.workspace, props.row);
    notify("Saved locally");
  } catch {
    notify("Local storage unavailable or full. Download instead.", true);
  }
}
function download() {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([markdown(props.row)], { type: "text/markdown" }),
  );
  link.download = "repoguard-review.md";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 5000);
}
</script>
<template>
  <div class="exports">
    <button @click="copy"><Icon name="copy" />Copy report</button>
    <button v-if="live" :disabled="saved" @click="save">
      <Icon :name="saved ? 'check' : 'save'" />{{
        saved ? "Saved" : "Save locally"
      }}
    </button>
    <button @click="download"><Icon name="download" />Download .md</button>
    <span role="status" :class="{ issue: failure }"
      ><span v-if="notice" class="ack">{{ notice }}</span></span
    >
  </div>
</template>
