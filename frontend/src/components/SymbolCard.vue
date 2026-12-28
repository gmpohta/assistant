<script setup>
import { computed } from "vue";
import { store, openDialog } from "../store/index.js";
import { deleteSymbol } from "../composables/useArticleActions.js";

const props = defineProps({
  sym: { type: Object, required: true },
  active: { type: Boolean, default: false },
});

const canon = computed(
  () => props.sym.forms.find((f) => f.is_canonical) || props.sym.forms[0] || null,
);
const extra = computed(() => Math.max(0, props.sym.forms.length - 1));

function select() {
  store.activeSymbolKey = props.sym.key;
}

async function onDelete() {
  if (!confirm(`Удалить символ ${props.sym.key}?`)) return;
  await deleteSymbol(props.sym.key);
}
</script>

<template>
  <div class="card symbol-card" :class="{ active }" @click="select">
    <div class="card-head">
      <span class="sym-latex">{{ canon?.latex || "" }}</span>
      <span v-if="extra > 0" class="badge badge-forms">+{{ extra }}</span>
      <span class="sym-key">{{ sym.key }}</span>
    </div>
    <div class="card-forms">
      <span v-for="f in sym.forms" :key="f.latex" class="form-chip">
        {{ f.latex }}
        <span v-if="f.is_canonical" class="chip-kind">canonical</span>
      </span>
    </div>
    <div v-if="sym.tags?.length" class="card-meta">
      <span>tags: {{ sym.tags.join(", ") }}</span>
    </div>
    <div class="card-meta">
      <span>used in: {{ (sym.used_in || []).join(", ") || "—" }}</span>
    </div>
    <div v-if="sym.meaning" class="card-note">{{ sym.meaning }}</div>
    <div class="card-actions">
      <button @click.stop="openDialog({ type: 'symbol-edit', sym })">Изменить</button>
      <button @click.stop="onDelete">Удалить</button>
    </div>
  </div>
</template>
