<script setup>
import { reactive } from "vue";
import BaseDialog from "./BaseDialog.vue";
import { suggestKey } from "../composables/helpers.js";
import { saveSymbol } from "../composables/useArticleActions.js";

const props = defineProps({
  latex: { type: String, default: "" },
  blockId: { type: String, default: null },
});
const emit = defineEmits(["close"]);

const form = reactive({
  key: suggestKey(props.latex),
  latex: props.latex,
  tags: "",
  meaning: "",
});

async function submit() {
  const ok = await saveSymbol({
    key: form.key.trim(),
    latex: form.latex.trim(),
    tags: form.tags.split(",").map((s) => s.trim()).filter(Boolean),
    meaning: form.meaning.trim(),
  });
  if (ok) emit("close");
}
</script>

<template>
  <BaseDialog title="Новый символ" @close="emit('close')">
    <form id="sym-new-form" @submit.prevent="submit">
      <label>key <input v-model="form.key" name="key" required /></label>
      <label>latex <input v-model="form.latex" name="latex" required /></label>
      <label>tags <input v-model="form.tags" name="tags" placeholder="через запятую" /></label>
      <label>meaning <textarea v-model="form.meaning" name="meaning" rows="2"></textarea></label>
    </form>
    <template #actions>
      <button type="submit" form="sym-new-form">Создать</button>
      <button type="button" @click="emit('close')">Отмена</button>
    </template>
  </BaseDialog>
</template>
