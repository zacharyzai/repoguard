<script setup>
import { computed } from "vue";
import { useReviewStore } from "../stores/review.js";

const review = useReviewStore();
const lines = computed(() => review.code.replace(/\n$/, "").split("\n"));

// Each token stays plain text, even when a file contains HTML.
function highlight(line) {
  const pattern =
    /(#.*|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|\b(?:def|return|if|else|elif|class|import|from|raise|async|await|for|in|try|except|with|as|not|and|or)\b|\b\d+\b|\b\w+(?=\())/g;
  return line.split(pattern).map((text, index) => {
    let kind = "";
    if (index % 2) {
      if (text.startsWith("#")) kind = "comment";
      else if (/^["'\d]/.test(text)) kind = "literal";
      else kind = line.includes(text + "(") ? "fn" : "keyword";
    }
    return { text, kind };
  });
}

function diffColor(line) {
  if (line.startsWith("+")) return "add";
  if (line.startsWith("-")) return "del";
  if (line.startsWith("@@")) return "hunk";
}
</script>

<template>
  <section class="editor">
    <div class="panelhead">
      <svg><use href="#icon-file" /></svg>
      <h2 id="title">{{ review.path.split("/").pop() || "Source" }}</h2>
      <span id="lines" v-if="review.code"
        >{{ lines.length }} {{ lines.length === 1 ? "line" : "lines" }}</span
      >
    </div>
    <div
      id="source"
      :key="review.snapshot"
      tabindex="0"
      aria-label="Code preview"
    >
      <template v-if="review.code">
        <div
          v-for="(line, index) in lines"
          :key="index"
          class="line"
          :data-n="index + 1"
          :class="review.diff && diffColor(line)"
        >
          <template v-if="review.diff">{{ line }}</template>
          <template v-else>
            <span
              v-for="(part, i) in highlight(line)"
              :key="i"
              :class="part.kind"
              >{{ part.text }}</span
            >
          </template>
        </div>
      </template>
      <span v-else-if="review.phase === 'Loading'">Loading…</span>
      <span v-else-if="review.phase === 'Unchanged'"
        >No changes since HEAD.</span
      >
      <span v-else>Preview unavailable.</span>
    </div>
  </section>
</template>
