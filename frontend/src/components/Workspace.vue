<script setup>
import { ref, watch } from "vue";
import { useReviewStore } from "../stores/review.js";
import ReviewToolbar from "./ReviewToolbar.vue";
import ReviewPanel from "./ReviewPanel.vue";
import CodePreview from "./CodePreview.vue";
import ProjectReferences from "./ProjectReferences.vue";
const review = useReviewStore();
const editor = ref(null),
  fallback = ref("");
watch(
  () => review.latest,
  () => (fallback.value = ""),
);
function jump(line, back) {
  fallback.value = editor.value.locate(line, back)
    ? ""
    : "Line " +
      line +
      " is outside this preview. Open the source separately to check it.";
}
</script>
<template>
  <ReviewToolbar />
  <div class="jumpLinks">
    <a href="#code" @click.prevent="$refs.code.focus()">Code</a
    ><a href="#results" @click.prevent="$refs.results.focus()">Findings</a
    ><a href="#docs" @click.prevent="$refs.docs.focus()">References</a>
  </div>
  <div class="workspace">
    <div class="codeSide" ref="code" tabindex="-1" id="code">
      <CodePreview ref="editor" />
      <div tabindex="-1" id="docs" ref="docs"><ProjectReferences /></div>
    </div>
    <div tabindex="-1" id="results" ref="results">
      <p role="status" class="issue" v-if="fallback">{{ fallback }}</p>
      <ReviewPanel @locate="jump" />
    </div>
  </div>
</template>
