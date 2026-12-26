<script setup>
import { ref, computed, watch, onMounted, nextTick, shallowRef } from "vue";
import { store } from "../store/index.js";
import TexEditor from "./TexEditor.vue";
import RenderedView from "./RenderedView.vue";
import { fetchTex } from "../api/client.js";
import { highlightEditor } from "../composables/editorHighlight.js";
import { importTex, refreshFromDb } from "../composables/useArticleActions.js";

const tab = ref("tex");
const status = computed(() => store.status);
const editorEl = shallowRef(null)

function onEditorReady(cm) {
  editorEl.value = cm
  loadTex()
}

async function loadTex() {
  const tex = await fetchTex();
  editorEl.value?.setValue(tex);
}

function doHighlight() {
  highlightEditor(editorEl.value, store.article);
}

async function onImport() {
  const tex = editorEl.value?.getValue() || "";
  await importTex(tex);
}

async function onRefresh() {
  await refreshFromDb();
}

watch(
  () => store.article,
  () => nextTick(doHighlight),
  { deep: true },
);

onMounted(() => nextTick(doHighlight));

defineExpose({ doHighlight, loadTex });
</script>

<template>
  <main id="editor-panel">
    <div class="tabs">
      <button class="tab" :class="{ active: tab === 'tex' }" @click="tab = 'tex'">TeX</button>
      <button class="tab" :class="{ active: tab === 'view' }" @click="tab = 'view'">Вид</button>
    </div>

    <div v-show="tab === 'tex'" class="tab-body" id="tab-tex">
      <TexEditor ref="texEditor" @ready="onEditorReady" />
      <div class="toolbar">
        <button @click="onRefresh">Загрузить из БД</button>
        <button @click="onImport">Импортировать TeX</button>
        <span class="status" :class="status.kind">{{ status.text }}</span>
      </div>
    </div>

    <div v-show="tab === 'view'" class="tab-body" id="tab-view">
      <RenderedView :article="store.article" />
    </div>
  </main>
</template>
