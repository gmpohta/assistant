<script setup>
defineProps({ title: { type: String, default: "" } });
defineEmits(["close"]);
</script>

<template>
  <div class="dialog-overlay" @click.self="$emit('close')">
    <div class="dialog">
      <h3 v-if="title">{{ title }}</h3>
      <slot />
      <div class="dialog-actions">
        <slot name="actions" />
      </div>
    </div>
  </div>
</template>
