<script setup>
import { computed } from "vue";
import { ISSUE_ACTIONS } from "../composables/helpers.js";
import { validate, fixSafe } from "../composables/useArticleActions.js";

const props = defineProps({
  issues: { type: Array, default: () => [] },
});
defineEmits(["action"]);

const errors = computed(() => props.issues.filter((i) => i.severity === "error"));
const warnings = computed(() => props.issues.filter((i) => i.severity === "warning"));
const fixable = computed(() => errors.value.some((i) => i.fixable));
const ordered = computed(() => [...errors.value, ...warnings.value]);
</script>

<template>
  <div id="validator-panel">
    <div class="issues-header">
      <span class="badge badge-error">{{ errors.length }} ошибок</span>
      <span class="badge badge-warning">{{ warnings.length }} предупреждений</span>
      <button @click="validate">Проверить</button>
      <button :disabled="!fixable" @click="fixSafe">Починить безопасное</button>
    </div>
    <div v-if="!issues.length" class="empty ok">Валидатор: ошибок нет</div>
    <div
      v-for="(iss, idx) in ordered"
      :key="idx"
      class="issue-row"
      :class="'severity-' + iss.severity"
    >
      <div class="issue-msg">
        <span class="issue-code">{{ iss.code }}</span>
        {{ iss.message }}
      </div>
      <div class="issue-actions">
        <button
          v-for="a in ISSUE_ACTIONS[iss.code] || []"
          :key="a.id"
          @click="$emit('action', a.id, iss)"
        >
          {{ a.label }}
        </button>
      </div>
    </div>
  </div>
</template>
