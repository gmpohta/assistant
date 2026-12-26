<script setup>
import { store } from "../store/index.js";

function sendChat() {
  const text = store.chatDraft.trim();
  if (!text) return;
  store.chatMessages.push({ role: "user", text });
  store.chatDraft = "";
  store.chatMessages.push({ role: "assistant", text: "Чат-API не подключён." });
}
</script>

<template>
  <section id="chat-panel">
    <div class="chat-header"><span>Чат</span></div>
    <div class="chat-messages">
      <div
        v-for="(m, i) in store.chatMessages"
        :key="i"
        class="msg"
        :class="m.role"
      >
        {{ m.text }}
      </div>
    </div>
    <form class="chat-form" @submit.prevent="sendChat">
      <textarea v-model="store.chatDraft" rows="3" placeholder="Опишите задачу…"></textarea>
      <button type="submit">Отправить</button>
    </form>
  </section>
</template>
