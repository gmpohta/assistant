<script setup>
import { ref, onMounted, nextTick } from "vue";
import { store, loadArticle, setStatus } from "./store/index.js";
import GraphPanel from "./components/GraphPanel.vue";
import EditorPanel from "./components/EditorPanel.vue";
import ChatPanel from "./components/ChatPanel.vue";
import IssuesPanel from "./components/IssuesPanel.vue";
import SymbolNewDialog from "./components/SymbolNewDialog.vue";
import SymbolEditDialog from "./components/SymbolEditDialog.vue";
import EquationDialog from "./components/EquationDialog.vue";
import { fixSafe, deleteSymbol, addForm, removeForm } from "./composables/useArticleActions.js";

const dialog = ref(null);
const editorPanel = ref(null);
const graphPanel = ref(null);

function onIssueAction(action, issue) {
  switch (action) {
    case "create-symbol":
      dialog.value = { type: "symbol", latex: issue.payload?.latex || "", blockId: issue.block_id };
      break;
    case "parse-equation":
      dialog.value = { type: "equation", eqId: issue.eq_id, blockId: issue.block_id };
      break;
    case "remove-ref":
      fixSafe();
      break;
    case "open-symbols":
      graphPanel.value?.switchTab("symbols");
      break;
    case "move-eq":
      setStatus("move-eq не реализован на API", "warn");
      break;
  }
}

function openEditSymbol(sym) {
  dialog.value = { type: "symbol-edit", sym };
}

async function onDeleteSymbol(key) {
  if (!confirm(`Удалить символ ${key}?`)) return;
  await deleteSymbol(key);
}

async function onAddForm(key) {
  const latex = prompt("LaTeX формы:");
  if (!latex || !latex.trim()) return;
  await addForm(key, latex);
}

async function onRemoveForm(key, latex) {
  if (!confirm(`Удалить форму ${latex}?`)) return;
  await removeForm(key, latex);
}

function closeDialog() {
  dialog.value = null;
}

onMounted(async () => {
  await loadArticle();
  await nextTick();
  editorPanel.value?.doHighlight();
});
</script>

<template>
  <div id="layout">
    <GraphPanel
      ref="graphPanel"
      @edit-symbol="openEditSymbol"
      @delete-symbol="onDeleteSymbol"
      @add-form="onAddForm"
      @remove-form="onRemoveForm"
    />

    <EditorPanel ref="editorPanel" />

    <ChatPanel />

    <IssuesPanel :issues="store.issues" @action="onIssueAction" @fix-safe="fixSafe" />

    <SymbolNewDialog
      v-if="dialog?.type === 'symbol'"
      :latex="dialog.latex"
      :block-id="dialog.blockId"
      @close="closeDialog"
    />
    <SymbolEditDialog v-if="dialog?.type === 'symbol-edit'" :sym="dialog.sym" @close="closeDialog" />
    <EquationDialog
      v-if="dialog?.type === 'equation'"
      :eq-id="dialog.eqId"
      :block-id="dialog.blockId"
      @close="closeDialog"
    />
  </div>
</template>
