<script setup>
import { computed } from "vue";

const props = defineProps({
  sym: { type: Object, required: true },
  active: { type: Boolean, default: false },
});
defineEmits(["edit", "delete", "add-form", "remove-form"]);

const canon = computed(
  () => props.sym.forms.find((f) => f.is_canonical) || props.sym.forms[0] || null,
);
const extra = computed(() => Math.max(0, props.sym.forms.length - 1));
</script>

<template>
  <div class="card symbol-card" :class="{ active }">
    <div class="card-head">
      <span class="sym-latex">{{ canon?.latex || "" }}</span>
      <span v-if="extra > 0" class="badge badge-forms">+{{ extra }}</span>
      <span class="sym-key">{{ sym.key }}</span>
    </div>
    <div class="card-forms">
      <span v-for="f in sym.forms" :key="f.latex" class="form-chip">
        {{ f.latex }}
        <span v-if="f.is_canonical" class="chip-kind">canonical</span>
        <button title="Удалить форму" @click="$emit('remove-form', sym.key, f.latex)">×</button>
      </span>
      <button @click="$emit('add-form', sym.key)">+ форма</button>
    </div>
    <div class="card-meta">
      <span>used: {{ (sym.used_in || []).join(", ") || "—" }}</span>
    </div>
    <div v-if="sym.meaning" class="card-note">{{ sym.meaning }}</div>
    <div class="card-actions">
      <button @click="$emit('edit', sym)">Изменить</button>
      <button @click="$emit('delete', sym.key)">Удалить</button>
    </div>
  </div>
</template>
