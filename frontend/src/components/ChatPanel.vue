<script setup>
import { ref } from "vue";

// Заглушка чата: API ассистента ещё не подключён.
const messages = ref([]);
const draft = ref("");

function send() {
  const text = draft.value.trim();
  if (!text) return;
  messages.value.push({ role: "user", text });
  draft.value = "";
  messages.value.push({ role: "assistant", text: "Чат-API не подключён. Это заглушка." });
}
</script>

<template>
  <section id="chat-panel">
    <div class="chat-header"><span>Чат</span></div>
    <div class="chat-messages">
      <div v-if="!messages.length" class="chat-empty">
        Здесь будет чат с ассистентом (заглушка).
      </div>
      <div v-for="(m, i) in messages" :key="i" class="msg" :class="m.role">
        {{ m.text }}
      </div>
    </div>
    <form class="chat-form" @submit.prevent="send">
      <textarea v-model="draft" rows="3" placeholder="Опишите задачу…"></textarea>
      <button type="submit">Отправить</button>
    </form>
  </section>
</template>
