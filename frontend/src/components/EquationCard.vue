<script setup>
import { openDialog } from "../store/index.js";
import { deleteEquation } from "../composables/useArticleActions.js";

const props = defineProps({
  eq: { type: Object, required: true },
});

async function onDelete() {
  if (!confirm(`Удалить уравнение ${props.eq.eq_id}?`)) return;
  await deleteEquation(props.eq.eq_id);
}
</script>

<template>
  <div class="card equation-card">
    <div class="card-head">
      <span class="eq-id">{{ eq.eq_id }}</span>
      <span class="eq-block">в {{ eq.block_id || "—" }}</span>
    </div>
    <div class="eq-latex">{{ eq.latex }}</div>
    <div v-if="eq.symbols?.length" class="card-meta">
      <span>symbols: {{ eq.symbols.join(", ") }}</span>
    </div>
    <div v-if="eq.derived_from?.length" class="card-meta">
      <span>from: {{ eq.derived_from.join(", ") }}</span>
    </div>
    <div v-if="eq.tags?.length" class="card-meta">
      <span>tags: {{ eq.tags.join(", ") }}</span>
    </div>
    <div v-if="eq.note" class="card-note">{{ eq.note }}</div>
    <div class="card-actions">
      <button @click="openDialog({ type: 'equation-edit', eq })">Изменить</button>
      <button @click="onDelete">Удалить</button>
    </div>
  </div>
</template>
