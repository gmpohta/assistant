<script setup>
import { reactive } from "vue";
import BaseDialog from "./BaseDialog.vue";
import { suggestKey, splitList } from "../composables/helpers.js";
import { saveSymbol } from "../composables/useArticleActions.js";
import { closeDialog } from "../store/index.js";

const props = defineProps({
  latex: { type: String, default: "" },
  blockId: { type: String, default: null },
});

const form = reactive({
  key: suggestKey(props.latex),
  forms: [{ latex: props.latex || "", is_canonical: true, note: "" }],
  tags: "",
  meaning: "",
});

function addForm() {
  form.forms.push({ latex: "", is_canonical: false, note: "" });
}

function removeForm(i) {
  if (form.forms.length <= 1) return;
  const wasCanonical = form.forms[i].is_canonical;
  form.forms.splice(i, 1);
  if (wasCanonical && !form.forms.some((f) => f.is_canonical)) form.forms[0].is_canonical = true;
}

function setCanonical(i) {
  form.forms.forEach((f, idx) => (f.is_canonical = idx === i));
}

async function submit() {
  const forms = form.forms
    .map((f) => ({ latex: f.latex.trim(), is_canonical: !!f.is_canonical, note: f.note.trim() }))
    .filter((f) => f.latex);
  if (!forms.length) return;
  if (!forms.some((f) => f.is_canonical)) forms[0].is_canonical = true;

  const ok = await saveSymbol({
    key: form.key.trim(),
    forms,
    tags: splitList(form.tags),
    meaning: form.meaning.trim(),
  });
  if (ok) closeDialog();
}
</script>

<template>
  <BaseDialog title="Новый символ" @close="closeDialog">
    <form id="sym-new-form" @submit.prevent="submit">
      <label>key <input v-model="form.key" name="key" required /></label>

      <div class="field-group">
        <div class="field-group-head">
          <span>Формы (LaTeX)</span>
          <button type="button" class="btn-mini" @click="addForm">+ форма</button>
        </div>
        <div v-for="(f, i) in form.forms" :key="i" class="form-row">
          <input
            type="radio"
            name="canonical"
            :checked="f.is_canonical"
            title="Каноническая форма"
            @change="setCanonical(i)"
          />
          <input v-model="f.latex" class="grow" placeholder="\\vec{x}" required />
          <input v-model="f.note" placeholder="примечание" />
          <button type="button" class="btn-mini" @click="removeForm(i)">×</button>
        </div>
      </div>

      <label>tags <input v-model="form.tags" name="tags" placeholder="через запятую" /></label>
      <label>meaning <textarea v-model="form.meaning" name="meaning" rows="2"></textarea></label>
    </form>
    <template #actions>
      <button type="submit" form="sym-new-form">Создать</button>
      <button type="button" @click="closeDialog">Отмена</button>
    </template>
  </BaseDialog>
</template>
