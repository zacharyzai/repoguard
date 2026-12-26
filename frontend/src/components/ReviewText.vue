<script setup>
import { computed } from "vue";

const props = defineProps({ findings: { type: String, required: true } });

// Parse a small set of formatting markers. Vue escapes every piece as text.
const blocks = computed(() => {
  const result = [];
  let code = null;
  for (const line of props.findings.split("\n")) {
    if (line.trim().startsWith("```")) {
      if (code) code = null;
      else {
        code = { type: "pre", parts: [] };
        result.push(code);
      }
    } else if (code) {
      code.parts.push({ text: line + "\n" });
    } else {
      const heading = /^(#{1,5}\s+|\d+\.\s+(\*\*|[A-Z][^.!?]{0,40}$))/.test(
        line,
      );
      const value = heading
        ? line.replace(/^#+\s*/, "")
        : line.replace(/^\s*[-*] /, "• ");
      const parts = value.split(/(\*\*[^*]+\*\*|`[^`]+`)/g).map((part) => {
        if (part.startsWith("**"))
          return { tag: "strong", text: part.slice(2, -2) };
        if (part.startsWith("`"))
          return { tag: "code", text: part.slice(1, -1) };
        return { text: part };
      });
      result.push({ type: heading ? "h3" : "div", parts });
    }
  }
  return result;
});
</script>

<template>
  <article>
    <component v-for="(block, index) in blocks" :key="index" :is="block.type">
      <component
        v-for="(part, i) in block.parts"
        :key="i"
        :is="part.tag || 'span'"
        >{{ part.text }}</component
      >
    </component>
  </article>
</template>
