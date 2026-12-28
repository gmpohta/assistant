<script setup>
import { computed, ref } from "vue";
import { store, openDialog } from "../store/index.js";
import SymbolCard from "./SymbolCard.vue";
import BlockCard from "./BlockCard.vue";
import EquationCard from "./EquationCard.vue";

const tab = ref("symbols");

function switchTab(name) {
  tab.value = name;
}

defineExpose({ switchTab });

const symbolsSorted = computed(() =>
  Object.values(store.article?.symbols || {}).sort((a, b) => a.key.localeCompare(b.key)),
);
const blocksSorted = computed(() =>
  Object.values(store.article?.blocks || {}).sort((a, b) => (a.order ?? 0) - (b.order ?? 0)),
);
const equationsSorted = computed(() =>
  Object.values(store.article?.equations || {}).sort((a, b) =>
    a.eq_id.localeCompare(b.eq_id),
  ),
);
</script>

<template>
  <aside id="graph-panel">
    <div class="tabs">
      <button class="tab" :class="{ active: tab === 'symbols' }" @click="tab = 'symbols'">
        Символы
      </button>
      <button class="tab" :class="{ active: tab === 'blocks' }" @click="tab = 'blocks'">
        Блоки
      </button>
      <button class="tab" :class="{ active: tab === 'equations' }" @click="tab = 'equations'">
        Уравнения
      </button>
    </div>

    <div v-show="tab === 'symbols'" class="tab-body">
      <button class="btn-add" @click="openDialog({ type: 'symbol-new' })">+ Символ</button>
      <div class="list">
        <div v-if="!symbolsSorted.length" class="empty">Символов пока нет</div>
        <SymbolCard
          v-for="s in symbolsSorted"
          :key="s.key"
          :sym="s"
          :active="store.activeSymbolKey === s.key"
        />
      </div>
    </div>

    <div v-show="tab === 'blocks'" class="tab-body">
      <button class="btn-add" @click="openDialog({ type: 'block-new' })">+ Блок</button>
      <div class="list">
        <div v-if="!blocksSorted.length" class="empty">Блоков пока нет</div>
        <BlockCard
          v-for="b in blocksSorted"
          :key="b.block_id"
          :block="b"
          :active="store.activeBlockId === b.block_id"
        />
      </div>
    </div>

    <div v-show="tab === 'equations'" class="tab-body">
      <button class="btn-add" @click="openDialog({ type: 'equation-new' })">+ Уравнение</button>
      <div class="list">
        <div v-if="!equationsSorted.length" class="empty">Уравнений пока нет</div>
        <EquationCard v-for="eq in equationsSorted" :key="eq.eq_id" :eq="eq" />
      </div>
    </div>
  </aside>
</template>
