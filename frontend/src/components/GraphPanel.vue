<script setup>
import { computed, ref } from "vue";
import { store } from "../store/index.js";
import SymbolCard from "./SymbolCard.vue";
import BlockCard from "./BlockCard.vue";

const emit = defineEmits(["edit-symbol", "delete-symbol", "add-form", "remove-form"]);

const tab = ref("symbols");

function switchTab(name) {
  tab.value = name;
}

defineExpose({ switchTab, tab });

const symbolsSorted = computed(() =>
  Object.values(store.article?.symbols || {}).sort((a, b) => a.key.localeCompare(b.key)),
);
const blocksSorted = computed(() =>
  Object.values(store.article?.blocks || {}).sort((a, b) => (a.order ?? 0) - (b.order ?? 0)),
);
</script>

<template>
  <aside id="graph-panel">
    <div class="tabs">
      <button class="tab" :class="{ active: tab === 'symbols' }" @click="tab = 'symbols'">
        Символы
      </button>
      <button class="tab" :class="{ active: tab === 'split' }" @click="tab = 'split'">Блоки</button>
    </div>

    <div v-show="tab === 'symbols'" class="tab-body" id="tab-symbols">
      <div id="symbols-list" class="list">
        <div v-if="!symbolsSorted.length" class="empty">Символов пока нет</div>
        <SymbolCard
          v-for="s in symbolsSorted"
          :key="s.key"
          :sym="s"
          :active="store.activeSymbolKey === s.key"
          @edit="emit('edit-symbol', $event)"
          @delete="emit('delete-symbol', $event)"
          @add-form="emit('add-form', $event)"
          @remove-form="(k, l) => emit('remove-form', k, l)"
        />
      </div>
    </div>

    <div v-show="tab === 'split'" class="tab-body" id="tab-split">
      <div id="split-list" class="list">
        <div v-if="!blocksSorted.length" class="empty">Блоков пока нет</div>
        <BlockCard
          v-for="b in blocksSorted"
          :key="b.block_id"
          :block="b"
          :issues="store.issues"
          :active="store.activeBlockId === b.block_id"
          @select="store.activeBlockId = $event"
        />
      </div>
    </div>
  </aside>
</template>
