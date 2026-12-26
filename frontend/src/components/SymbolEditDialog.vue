<script setup>
import { reactive } from "vue";
import BaseDialog from "./BaseDialog.vue";
import { patchSymbol } from "../composables/useArticleActions.js";

const props = defineProps({
  sym: { type: Object, required: true },
});
const emit = defineEmits(["close"]);

const canon = props.sym.forms.find((f) => f.is_canonical) || props.sym.forms[0] || {};

const form = reactive({
  key: props.sym.key,
  latex: canon.latex || "",
  tags: (props.sym.tags || []).join(", "),
  meaning: props.sym.meaning || "",
});

async function submit() {
  const ok = await patchSymbol(form.key, {
    latex: form.latex.trim(),
    tags: form.tags.split(",").map((s) => s.trim()).filter(Boolean),
    meaning: form.meaning.trim(),
  });
  if (ok) emit("close");
}
</script>

<template>
  <BaseDialog title="Редактировать символ" @close="emit('close')">
    <form id="sym-edit-form" @submit.prevent="submit">
      <label>key <input v-model="form.key" name="key" readonly /></label>
      <label>latex <input v-model="form.latex" name="latex" required /></label>
      <label>tags <input v-model="form.tags" name="tags" /></label>
      <label>meaning <textarea v-model="form.meaning" name="meaning" rows="2"></textarea></label>
    </form>
    <template #actions>
      <button type="submit" form="sym-edit-form">Сохранить</button>
      <button type="button" @click="emit('close')">Отмена</button>
    </template>
  </BaseDialog>
</template>
