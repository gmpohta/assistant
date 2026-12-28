<script setup>
import { ref, onMounted, nextTick } from "vue";
import { store, loadArticle, openDialog } from "./store/index.js";
import GraphPanel from "./components/GraphPanel.vue";
import EditorPanel from "./components/EditorPanel.vue";
import ChatPanel from "./components/ChatPanel.vue";
import IssuesPanel from "./components/IssuesPanel.vue";
import SymbolNewDialog from "./components/SymbolNewDialog.vue";
import SymbolEditDialog from "./components/SymbolEditDialog.vue";
import EquationDialog from "./components/EquationDialog.vue";
import BlockDialog from "./components/BlockDialog.vue";
import { linkEquation } from "./composables/useArticleActions.js";

const editorPanel = ref(null);
const graphPanel = ref(null);

function findBlock(blockId) {
  return store.article?.blocks?.[blockId] || null;
}
function findEquation(eqId) {
  return store.article?.equations?.[eqId] || null;
}

async function onIssueAction(actionId, issue) {
  switch (actionId) {
    case "create-symbol":
      openDialog({
        type: "symbol-new",
        latex: issue.payload?.latex || "",
        blockId: issue.block_id || null,
      });
      break;
    case "create-equation":
      openDialog({
        type: "equation-new",
        blockId: issue.block_id || null,
        eqId: issue.eq_id || null,
      });
      break;
    case "open-block": {
      const b = findBlock(issue.block_id);
      if (b) openDialog({ type: "block-edit", block: b });
      break;
    }
    case "open-equation": {
      const eq = findEquation(issue.eq_id);
      if (eq) openDialog({ type: "equation-edit", eq });
      break;
    }
    case "move-eq":
    case "link-eq":
      if (issue.block_id && issue.eq_id) await linkEquation(issue.block_id, issue.eq_id);
      break;
    case "open-symbols":
      graphPanel.value?.switchTab("symbols");
      break;
  }
}

onMounted(async () => {
  await loadArticle();
  await nextTick();
  editorPanel.value?.doHighlight();
});
</script>

<template>
  <div id="layout">
    <GraphPanel ref="graphPanel" />

    <EditorPanel ref="editorPanel" />

    <ChatPanel />

    <IssuesPanel :issues="store.issues" @action="onIssueAction" />

    <SymbolNewDialog
      v-if="store.dialog?.type === 'symbol-new'"
      :latex="store.dialog.latex"
      :block-id="store.dialog.blockId"
    />
    <SymbolEditDialog v-else-if="store.dialog?.type === 'symbol-edit'" :sym="store.dialog.sym" />
    <EquationDialog
      v-else-if="store.dialog?.type === 'equation-new'"
      :block-id="store.dialog.blockId"
      :eq-id="store.dialog.eqId"
    />
    <EquationDialog v-else-if="store.dialog?.type === 'equation-edit'" :eq="store.dialog.eq" />
    <BlockDialog v-else-if="store.dialog?.type === 'block-new'" />
    <BlockDialog v-else-if="store.dialog?.type === 'block-edit'" :block="store.dialog.block" />
  </div>
</template>
