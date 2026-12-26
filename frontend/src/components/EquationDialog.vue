<script setup>
import { reactive } from "vue";
import BaseDialog from "./BaseDialog.vue";
import { saveEquation } from "../composables/useArticleActions.js";

const props = defineProps({
  eqId: { type: String, required: true },
  blockId: { type: String, default: "" },
});
const emit = defineEmits(["close"]);

const form = reactive({
  eq_id: props.eqId,
  latex: "",
  block_id: props.blockId || "",
  symbols: "",
  derived_from: "",
  tags: "",
  note: "",
});

const split = (s) => String(s || "").split(",").map((x) => x.trim()).filter(Boolean);

async function submit() {
  const ok = await saveEquation({
    eq_id: form.eq_id.trim(),
    latex: form.latex.trim(),
    block_id: form.block_id.trim(),
    symbols: split(form.symbols),
    derived_from: split(form.derived_from),
    tags: split(form.tags),
    note: form.note.trim(),
  });
  if (ok) emit("close");
}
</script>

<template>
  <BaseDialog :title="'Разобрать формулу ' + eqId" @close="emit('close')">
    <form id="eq-form" @submit.prevent="submit">
      <label>eq_id <input v-model="form.eq_id" name="eq_id" required /></label>
      <label>latex <textarea v-model="form.latex" name="latex" rows="3" required></textarea></label>
      <label>block_id <input v-model="form.block_id" name="block_id" required /></label>
      <label>symbols <input v-model="form.symbols" name="symbols" /></label>
      <label>derived_from <input v-model="form.derived_from" name="derived_from" /></label>
      <label>tags <input v-model="form.tags" name="tags" /></label>
      <label>note <textarea v-model="form.note" name="note" rows="2"></textarea></label>
    </form>
    <template #actions>
      <button type="submit" form="eq-form">Сохранить</button>
      <button type="button" @click="emit('close')">Отмена</button>
    </template>
  </BaseDialog>
</template>
