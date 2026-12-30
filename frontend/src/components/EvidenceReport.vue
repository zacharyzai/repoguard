<script setup>
import { computed, ref } from "vue";
import ReviewText from "./ReviewText.vue";
import Icon from "./Icon.vue";
import { unavailable } from "../services/evidence.js";
const props = defineProps({
  row: { type: Object, required: true },
  linkable: Boolean,
});
defineEmits(["locate"]);
const hits = computed(() => props.row.evidence?.findings);
const expanded = ref(new Set([0]));
function toggle(index) {
  if (expanded.value.has(index)) expanded.value.delete(index);
  else expanded.value.add(index);
}
</script>
<template>
  <div class="detailReport">
    <section class="toolBlock">
      <div class="subhead">
        <h3>Ruff</h3>
        <span class="tag tool">Tool-detected</span>
      </div>
      <p v-if="row.evidence?.error" class="issue" role="alert">
        Incomplete check · {{ row.evidence.error }}. Current results only.
      </p>
      <p v-if="hits && !hits.length && !row.evidence.error">
        {{
          row.diff
            ? "No new Ruff diagnostics vs HEAD."
            : "No Ruff diagnostics for the configured rules."
        }}
      </p>
      <p v-else-if="hits?.length && row.diff && !row.evidence.error">
        New diagnostics vs HEAD
      </p>
      <div v-for="(finding, index) in hits" :key="index" class="finding">
        <button
          class="summaryRow"
          :aria-expanded="expanded.has(index)"
          @click="toggle(index)"
        >
          <b class="mono">{{ finding.rule }}</b
          ><span>{{ finding.message }}</span
          ><Icon name="down" />
        </button>
        <div
          class="reveal"
          :class="{ shown: expanded.has(index) }"
          :inert="!expanded.has(index)"
        >
          <div>
            <div class="location">
              <button
                v-if="linkable"
                @click="$emit('locate', finding.line, $event.currentTarget)"
              >
                Line {{ finding.line }}, column {{ finding.column }}
                <Icon name="next" />
              </button>
              <span v-else
                >Line {{ finding.line }}, column {{ finding.column }}</span
              >
            </div>
          </div>
        </div>
      </div>
      <div v-if="!hits" class="raw">
        {{ row.staticReport || "No static evidence recorded." }}
      </div>
    </section>
    <section class="modelBlock">
      <div class="subhead">
        <h3>Model review</h3>
        <span v-if="row.findings !== unavailable" class="tag suspect"
          >Model-suspected</span
        >
      </div>
      <p v-if="row.findings === unavailable" class="issue">
        {{ row.findings }}
      </p>
      <template v-else>
        <small class="mono">{{ row.model }} · Unverified</small>
        <ReviewText :findings="row.findings" />
      </template>
    </section>
  </div>
</template>
