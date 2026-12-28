<script setup>
import { computed } from "vue";
import { store, openDialog } from "../store/index.js";
import { deleteBlock } from "../composables/useArticleActions.js";

const props = defineProps({
  block: { type: Object, required: true },
  active: { type: Boolean, default: false },
});

const blockIssues = computed(() =>
  store.issues.filter((i) => i.block_id === props.block.block_id),
);
const blockErrors = computed(() =>
  blockIssues.value.filter((i) => i.severity === "error"),
);
const blockWarnings = computed(() =>
  blockIssues.value.filter((i) => i.severity === "warning"),
);
const equations = computed(() =>
  (props.block.eq_ids || [])
    .map((id) => store.article?.equations?.[id])
    .filter(Boolean),
);

function select() {
  store.activeBlockId = props.block.block_id;
}

async function onDelete() {
  if (!confirm(`Удалить блок ${props.block.block_id}?`)) return;
  await deleteBlock(props.block.block_id);
}
</script>

<template>
  <div
    class="card block-card"
    :class="{
      'has-error': blockErrors.length,
      'has-warning': !blockErrors.length && blockWarnings.length,
      active,
    }"
    @click="select"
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
    <div v-if="block.summary" class="card-note">{{ block.summary }}</div>

    <div v-if="equations.length" class="block-eqs">
      <div
        v-for="eq in equations"
        :key="eq.eq_id"
        class="block-eq"
        @click.stop="openDialog({ type: 'equation-edit', eq })"
      >
        <span class="eq-id">{{ eq.eq_id }}</span>
        <span class="eq-latex-mini">{{ eq.latex }}</span>
      </div>
    </div>

    <div class="card-actions">
      <button @click.stop="openDialog({ type: 'block-edit', block })">Изменить</button>
      <button @click.stop="onDelete">Удалить</button>
    </div>
  </div>
</template>
