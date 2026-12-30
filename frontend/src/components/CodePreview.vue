<script setup>
import { computed, ref, watch, onUnmounted } from "vue";
import { useReviewStore } from "../stores/review.js";
import { sourceRows, highlight } from "../services/evidence.js";
import Icon from "./Icon.vue";
const review = useReviewStore();
const rows = computed(() => sourceRows(review.code, review.diff));
const source = ref(null),
  current = ref(null),
  copied = ref("");
const expanded = ref(false);
let timer;
onUnmounted(() => clearTimeout(timer));
const stats = computed(() => {
  if (!review.diff)
    return rows.value.length + (rows.value.length === 1 ? " line" : " lines");
  if (rows.value[0]?.type === "raw") return "Raw patch";
  return (
    "+" +
    rows.value.filter((r) => r.type === "add").length +
    "   −" +
    rows.value.filter((r) => r.type === "del").length
  );
});
watch(
  () => review.snapshot,
  () => {
    current.value = null;
    copied.value = "";
  },
);
async function copy() {
  clearTimeout(timer);
  try {
    await navigator.clipboard.writeText(review.code);
    copied.value = "Copied";
  } catch {
    copied.value = "Copy failed";
  }
  timer = setTimeout(() => (copied.value = ""), 2000);
}
function locate(line, back) {
  const row = source.value?.querySelector('[data-new="' + line + '"]');
  if (!row) return false;
  current.value = line;
  row.focus({ preventScroll: true });
  row.scrollIntoView({ block: "nearest" });
  row.onkeydown = (event) => {
    if (event.key !== "Escape") return;
    back.focus({ preventScroll: true });
    back.scrollIntoView({ block: "center", inline: "nearest" });
  };
  return true;
}
defineExpose({ locate });
</script>
<template>
  <section class="editor" :class="{ expanded }" aria-labelledby="codeTitle">
    <header class="editorHead">
      <Icon name="code" />
      <h2 id="codeTitle">{{ review.diff ? "Git diff" : "Source code" }}</h2>
      <span class="tally">{{ review.code ? stats : "" }}</span>
      <div class="end">
        <span role="status" class="copied">{{ copied }}</span>
        <button
          :aria-pressed="review.wrap"
          aria-label="Wrap long lines"
          title="Wrap long lines"
          @click="review.wrap = !review.wrap"
        >
          <Icon name="wrap" />
        </button>
        <button
          :disabled="!review.code"
          title="Copy source or patch"
          aria-label="Copy source or patch"
          @click="copy"
        >
          <Icon :name="copied === 'Copied' ? 'check' : 'copy'" />
        </button>
        <button
          :aria-label="expanded ? 'Restore editor' : 'Expand editor'"
          :title="expanded ? 'Restore editor' : 'Expand editor'"
          @click="expanded = !expanded"
        >
          <Icon :name="expanded ? 'close' : 'fit'" />
        </button>
      </div>
    </header>
    <div
      ref="source"
      id="source"
      tabindex="0"
      role="region"
      :key="review.snapshot"
      :aria-label="review.diff ? 'Unified diff' : 'Python source'"
      :class="{ wrapCode: review.wrap, patch: review.diff }"
    >
      <div class="codeBody" v-if="rows.length">
        <div
          class="sourceLine"
          v-for="(row, index) in rows"
          :key="index"
          :class="[row.type, { focused: row.now === current }]"
          :data-new="row.now"
          :tabindex="row.now ? -1 : undefined"
        >
          <span v-if="review.diff" class="numberCell"
            ><span v-if="row.old" class="visually-hidden">Old line </span
            >{{ row.old }}</span
          >
          <span class="numberCell"
            ><span class="visually-hidden" v-if="review.diff && row.now"
              >New line </span
            >{{ row.now }}</span
          >
          <span class="prefix">{{
            row.type === "add" ? "+" : row.type === "del" ? "−" : ""
          }}</span>
          <code
            v-if="
              row.type === 'hunk' || row.type === 'meta' || row.type === 'raw'
            "
            >{{ row.text }}</code
          >
          <code v-else
            ><span
              v-for="(token, i) in highlight(row.text)"
              :key="i"
              :class="token.type"
              >{{ token.text }}</span
            ></code
          >
        </div>
      </div>
      <p v-else>
        {{
          review.phase === "Loading"
            ? "Reading preview…"
            : review.phase === "Unchanged"
              ? "No changes since HEAD."
              : "Preview unavailable."
        }}
      </p>
    </div>
    <footer class="editorFoot">
      <span><i class="pyMark"></i>Python</span>
      <span v-if="review.diff">Changes since HEAD</span>
      <span v-else>UTF-8</span>
      <span class="end mono">{{
        review.snapshot ? "Preview " + review.snapshot.slice(0, 7) : ""
      }}</span>
    </footer>
  </section>
</template>
