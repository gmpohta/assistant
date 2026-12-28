<script setup>
import { ref, computed, watch, onMounted, nextTick, shallowRef } from "vue";
import { store } from "../store/index.js";
import TexEditor from "./TexEditor.vue";
import RenderedView from "./RenderedView.vue";
import { highlightEditor } from "../composables/editorHighlight.js";
import { getTex, applyTex, reload, setTitle, setPreamble } from "../composables/useArticleActions.js";

const tab = ref("tex");
const status = computed(() => store.status);
const editorEl = shallowRef(null);

const titleDraft = ref("");
const preambleDraft = ref("");

function onEditorReady(cm) {
  editorEl.value = cm;
  loadTex();
}

async function loadTex() {
  const tex = await getTex();
  if (tex != null) editorEl.value?.setValue(tex);
}

function doHighlight() {
  highlightEditor(editorEl.value, store.article);
}

async function onApplyTex() {
  const tex = editorEl.value?.getValue() || "";
  const ok = await applyTex(tex);
  if (ok) await loadTex(); // показать canonical TeX после применения
}

async function onReload() {
  await reload();
  await loadTex();
}

watch(
  () => store.article,
  () => nextTick(doHighlight),
  { deep: true },
);

watch(
  () => store.article?.title,
  (v) => (titleDraft.value = v || ""),
  { immediate: true },
);
watch(
  () => store.article?.preamble,
  (v) => (preambleDraft.value = v || ""),
  { immediate: true },
);

async function saveTitle() {
  await setTitle(titleDraft.value);
}
async function savePreamble() {
  await setPreamble(preambleDraft.value);
}

onMounted(() => nextTick(doHighlight));

defineExpose({ doHighlight, loadTex });
</script>

<template>
  <main id="editor-panel">
    <div class="tabs">
      <button class="tab" :class="{ active: tab === 'tex' }" @click="tab = 'tex'">TeX</button>
      <button class="tab" :class="{ active: tab === 'view' }" @click="tab = 'view'">Вид</button>
      <button class="tab" :class="{ active: tab === 'meta' }" @click="tab = 'meta'">Мета</button>
    </div>

    <div v-show="tab === 'tex'" class="tab-body" id="tab-tex">
      <TexEditor @ready="onEditorReady" />
      <div class="toolbar">
        <button @click="onReload">Загрузить TeX из БД</button>
        <button @click="onApplyTex">Применить TeX</button>
        <span class="status" :class="status.kind">{{ status.text }}</span>
      </div>
    </div>

    <div v-show="tab === 'view'" class="tab-body" id="tab-view">
      <RenderedView :article="store.article" />
    </div>

    <div v-show="tab === 'meta'" class="tab-body" id="tab-meta">
      <label>
        Заголовок
        <input v-model="titleDraft" />
        <button class="btn-inline" @click="saveTitle">Сохранить</button>
      </label>
      <label>
        Преамбула
        <textarea v-model="preambleDraft" rows="4"></textarea>
        <button class="btn-inline" @click="savePreamble">Сохранить</button>
      </label>
    </div>
  </main>
</template>
