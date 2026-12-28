<script setup>
import { reactive, computed } from "vue";
import BaseDialog from "./BaseDialog.vue";
import { splitList, nextEqId } from "../composables/helpers.js";
import { saveEquation } from "../composables/useArticleActions.js";
import { store, closeDialog } from "../store/index.js";

const props = defineProps({
  eq: { type: Object, default: null }, // режим редактирования
  blockId: { type: String, default: "" }, // подсказка для нового
  eqId: { type: String, default: "" }, // подсказка для нового
});

const isEdit = !!props.eq;

const blocks = computed(() =>
  Object.values(store.article?.blocks || {}).sort((a, b) => (a.order ?? 0) - (b.order ?? 0)),
);
const symbols = computed(() => Object.keys(store.article?.symbols || {}).sort());
const allEquations = computed(() => Object.keys(store.article?.equations || {}).sort());

const form = reactive({
  eq_id: props.eq?.eq_id || props.eqId || nextEqId(store.article),
  latex: props.eq?.latex || "",
  block_id: props.eq?.block_id || props.blockId || blocks.value[0]?.block_id || "",
  symbols: [...(props.eq?.symbols || [])],
  derived_from: [...(props.eq?.derived_from || [])],
  tags: (props.eq?.tags || []).join(", "),
  note: props.eq?.note || "",
});

const derivedOptions = computed(() => allEquations.value.filter((id) => id !== form.eq_id));

function toggleSymbol(key) {
  const i = form.symbols.indexOf(key);
  if (i >= 0) form.symbols.splice(i, 1);
  else form.symbols.push(key);
}
function toggleDerived(eqId) {
  const i = form.derived_from.indexOf(eqId);
  if (i >= 0) form.derived_from.splice(i, 1);
  else form.derived_from.push(eqId);
}

async function submit() {
  const eq_id = form.eq_id.trim();
  if (!eq_id) return;
  const ok = await saveEquation({
    eq_id,
    latex: form.latex,
    block_id: form.block_id,
    symbols: [...form.symbols],
    derived_from: [...form.derived_from],
    tags: splitList(form.tags),
    note: form.note,
  });
  if (ok) closeDialog();
}
</script>

<template>
  <BaseDialog :title="isEdit ? 'Уравнение ' + eq.eq_id : 'Новое уравнение'" @close="closeDialog">
    <form id="eq-form" @submit.prevent="submit">
      <label>
        eq_id
        <input v-model="form.eq_id" name="eq_id" :readonly="isEdit" required />
      </label>

      <label>
        latex
        <textarea v-model="form.latex" name="latex" rows="3" required></textarea>
      </label>

      <label>
        Блок
        <select v-model="form.block_id" name="block_id" required>
          <option v-for="b in blocks" :key="b.block_id" :value="b.block_id">
            {{ b.block_id }}{{ b.title ? " — " + b.title : "" }}
          </option>
        </select>
      </label>

      <div class="field-group">
        <div class="field-group-head"><span>Символы</span></div>
        <div v-if="!symbols.length" class="hint">Символов пока нет</div>
        <div v-else class="chip-checkbox-list">
          <label v-for="k in symbols" :key="k" class="chip-checkbox">
            <input
              type="checkbox"
              :checked="form.symbols.includes(k)"
              @change="toggleSymbol(k)"
            />
            {{ k }}
          </label>
        </div>
      </div>

      <div class="field-group">
        <div class="field-group-head"><span>Выведено из (derived_from)</span></div>
        <div v-if="!derivedOptions.length" class="hint">Нет других уравнений</div>
        <div v-else class="chip-checkbox-list">
          <label v-for="id in derivedOptions" :key="id" class="chip-checkbox">
            <input
              type="checkbox"
              :checked="form.derived_from.includes(id)"
              @change="toggleDerived(id)"
            />
            {{ id }}
          </label>
        </div>
      </div>

      <label>tags <input v-model="form.tags" name="tags" placeholder="через запятую" /></label>
      <label>note <textarea v-model="form.note" name="note" rows="2"></textarea></label>
    </form>
    <template #actions>
      <button type="submit" form="eq-form">Сохранить</button>
      <button type="button" @click="closeDialog">Отмена</button>
    </template>
  </BaseDialog>
</template>
