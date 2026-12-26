<script setup>
import { computed } from "vue";

const props = defineProps({
  block: { type: Object, required: true },
  issues: { type: Array, default: () => [] },
  active: { type: Boolean, default: false },
});
defineEmits(["select"]);

const blockErrors = computed(() =>
  props.issues.filter(
    (i) => i.block_id === props.block.block_id && i.severity === "error",
  ),
);
const blockWarnings = computed(() =>
  props.issues.filter(
    (i) => i.block_id === props.block.block_id && i.severity === "warning",
  ),
);
</script>

<template>
  <div
    class="card block-card"
    :class="{
      'has-error': blockErrors.length,
      'has-warning': !blockErrors.length && blockWarnings.length,
      active,
    }"
    @click="$emit('select', block.block_id)"
  >
    <div class="card-head">
      <span class="block-id">{{ block.block_id }}</span>
      <span class="block-title">{{ block.title || "—" }}</span>
      <span v-if="blockErrors.length" class="dot dot-red"></span>
      <span v-else-if="blockWarnings.length" class="dot dot-yellow"></span>
    </div>
    <div class="card-meta">
      <span>order {{ block.order }}</span>
      <span>eq: {{ (block.eq_ids || []).length }}</span>
      <span>sym: {{ (block.symbol_keys || []).length }}</span>
    </div>
  </div>
</template>
