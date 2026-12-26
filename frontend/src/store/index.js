/* ============================================================
 * Глобальный reactive-store приложения
 * ============================================================ */
import { reactive } from "vue";
import { api } from "../api/client.js";

export const store = reactive({
  article: null,
  issues: [],
  status: { text: "", kind: "info" },
  activeBlockId: null,
  activeSymbolKey: null,
  chatMessages: [],
  chatDraft: "",
});

export function setStatus(text, kind = "info") {
  store.status = { text, kind };
}

export function updateValidationBadge() {
  const errors = store.issues.filter((i) => i.severity === "error").length;
  const warnings = store.issues.filter((i) => i.severity === "warning").length;
  setStatus(
    `Валидатор: ${errors} ошибок, ${warnings} предупреждений`,
    errors ? "error" : warnings ? "warn" : "ok",
  );
}

export async function loadArticle() {
  const res = await api("GET", "/api/article");
  if (!res.ok) {
    setStatus("Ошибка загрузки: " + (res.error?.message || "?"), "error");
    return;
  }
  store.article = res.data;
  store.issues = res.issues || [];
  updateValidationBadge();
}
