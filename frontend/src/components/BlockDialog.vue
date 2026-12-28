<script setup>
import { reactive, computed } from "vue";
import BaseDialog from "./BaseDialog.vue";
import { nextBlockId } from "../composables/helpers.js";
import { saveBlock } from "../composables/useArticleActions.js";
import { store, closeDialog } from "../store/index.js";

const props = defineProps({
  block: { type: Object, default: null }, // режим редактирования
});

const isEdit = !!props.block;

const symbols = computed(() => Object.keys(store.article?.symbols || {}).sort());

const form = reactive({
  block_id: props.block?.block_id || nextBlockId(store.article),
  order: props.block?.order ?? (store.article?.next_block_num ?? 1),
  title: props.block?.title || "",
  summary: props.block?.summary || "",
  latex_body: props.block?.latex_body || "",
  symbol_keys: [...(props.block?.symbol_keys || [])],
});

function toggleSymbol(key) {
  const i = form.symbol_keys.indexOf(key);
  if (i >= 0) form.symbol_keys.splice(i, 1);
  else form.symbol_keys.push(key);
}

async function submit() {
  const block_id = form.block_id.trim();
  if (!block_id) return;

  // Владение уравнениями определяется по eq.block_id; при upsert блока
  // сохраняем текущее, чтобы не «осиротить» уравнения.
  const eq_ids = Object.values(store.article?.equations || {})
    .filter((e) => e.block_id === block_id)
    .map((e) => e.eq_id);

  const ok = await saveBlock({
    block_id,
    order: Number(form.order) || 0,
    title: form.title,
    summary: form.summary,
    latex_body: form.latex_body,
    eq_ids,
    symbol_keys: [...form.symbol_keys],
  });
  if (ok) closeDialog();
}
</script>

<template>
  <BaseDialog :title="isEdit ? 'Блок ' + block.block_id : 'Новый блок'" @close="closeDialog">
    <form id="block-form" @submit.prevent="submit">
      <label>
        block_id
        <input v-model="form.block_id" name="block_id" :readonly="isEdit" required />
      </label>

      <label>
        order
        <input v-model.number="form.order" name="order" type="number" />
      </label>

      <label>
        title
        <input v-model="form.title" name="title" />
      </label>

      <label>
        summary
        <input v-model="form.summary" name="summary" />
      </label>

      <label>
        latex_body
        <textarea v-model="form.latex_body" name="latex_body" rows="8"></textarea>
      </label>

      <div class="field-group">
        <div class="field-group-head"><span>Используемые символы (symbol_keys)</span></div>
        <div v-if="!symbols.length" class="hint">Символов пока нет</div>
        <div v-else class="chip-checkbox-list">
          <label v-for="k in symbols" :key="k" class="chip-checkbox">
            <input
              type="checkbox"
              :checked="form.symbol_keys.includes(k)"
              @change="toggleSymbol(k)"
            />
            {{ k }}
          </label>
        </div>
      </div>
    </form>
    <template #actions>
      <button type="submit" form="block-form">Сохранить</button>
      <button type="button" @click="closeDialog">Отмена</button>
    </template>
  </BaseDialog>
</template>
