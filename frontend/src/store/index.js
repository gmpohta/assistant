/* ============================================================
 * Глобальный reactive-store приложения
 * ============================================================ */
import { reactive } from "vue";
import { api, errorMessage } from "../api/client.js";

export const store = reactive({
  article: null,
  issues: [],
  status: { text: "", kind: "info" },
  activeBlockId: null,
  activeSymbolKey: null,
  dialog: null, // { type, ...props } — какое модальное окно открыто
});

export function setStatus(text, kind = "info") {
  store.status = { text, kind };
}

export function openDialog(dialog) {
  store.dialog = dialog;
}

export function closeDialog() {
  store.dialog = null;
}

function summarizeIssues(issues) {
  const errors = issues.filter((i) => i.severity === "error").length;
  const warnings = issues.filter((i) => i.severity === "warning").length;
  if (!errors && !warnings) return { text: "Валидация: ошибок нет", kind: "ok" };
  return {
    text: `Валидация: ${errors} ошибок, ${warnings} предупреждений`,
    kind: errors ? "error" : "warn",
  };
}

/** Проставляет store.issues и обновляет статус-бейдж. */
export function applyIssues(issues) {
  store.issues = issues || [];
  const s = summarizeIssues(store.issues);
  setStatus(s.text, s.kind);
}

/** Применяет PatchResultOut {applied, issues, article} к store. */
export function applyPatchResult(res) {
  const data = res?.data;
  if (!data) return;
  if (data.article) store.article = data.article;
  applyIssues(data.issues || []);
  if (data.applied === false) {
    const errs = store.issues.filter((i) => i.severity === "error").length;
    setStatus(`Не сохранено: ${errs} ошибок`, "error");
  }
}

export async function loadArticle() {
  const res = await api.getArticle();
  if (!res.ok) {
    setStatus("Ошибка загрузки: " + errorMessage(res), "error");
    return false;
  }
  store.article = res.data;
  await refreshIssues();
  return true;
}

export async function refreshIssues() {
  const res = await api.validate();
  if (!res.ok) {
    applyIssues([]);
    setStatus("Ошибка валидации: " + errorMessage(res), "error");
    return [];
  }
  applyIssues(res.data || []);
  return store.issues;
}
