/* ============================================================
 * Действия над статьёй/символами/формулами (вызовы API)
 * ============================================================ */
import { api } from "../api/client.js";
import { store, setStatus, loadArticle, updateValidationBadge } from "../store/index.js";

/** Универсальный хелпер: выполнить запрос, обновить issues/article/status */
async function call(method, url, body, { reload = true, statusMsg = null } = {}) {
  const res = await api(method, url, body);
  if (!res.ok) {
    setStatus("Ошибка: " + (res.error?.message || "?"), "error");
    return false;
  }
  store.issues = res.issues || [];
  if (reload) await loadArticle();
  if (statusMsg) setStatus(statusMsg, "ok");
  return true;
}

export async function importTex(tex) {
  setStatus("Импорт…", "info");
  const res = await api("POST", "/api/import", { body: tex });
  if (!res.ok) {
    setStatus("Ошибка импорта: " + (res.error?.message || "?"), "error");
    store.issues = res.issues || [];
    return;
  }
  store.issues = res.issues || [];
  if (res.data?.saved) {
    store.article = res.data.article;
    setStatus("Импорт применён", "ok");
  } else {
    const errs = store.issues.filter((i) => i.severity === "error").length;
    setStatus(`Импорт не сохранён: ${errs} ошибок`, "error");
  }
  updateValidationBadge();
}

export async function refreshFromDb() {
  await loadArticle();
  setStatus("Обновлено из БД", "ok");
}

export async function fixSafe() {
  const res = await api("POST", "/api/fix");
  if (!res.ok) {
    setStatus("Ошибка починки", "error");
    return;
  }
  store.article = res.data.article;
  store.issues = res.data.remaining || [];
  setStatus(`Починено: ${res.data.applied.length}`, "ok");
  updateValidationBadge();
}

export const saveSymbol = (payload) => call("POST", "/api/symbols", payload);
export const patchSymbol = (key, payload) =>
  call("PATCH", `/api/symbols/${encodeURIComponent(key)}`, payload);
export const deleteSymbol = (key) =>
  call("DELETE", `/api/symbols/${encodeURIComponent(key)}`);
export const addForm = (key, latex) =>
  call("POST", `/api/symbols/${encodeURIComponent(key)}/forms`, {
    latex: latex.trim(),
    is_canonical: false,
    note: "",
  });
export const removeForm = (key, latex) =>
  call(
    "DELETE",
    `/api/symbols/${encodeURIComponent(key)}/forms/${encodeURIComponent(latex)}`,
  );
export const saveEquation = (payload) => call("POST", "/api/equations", payload);
