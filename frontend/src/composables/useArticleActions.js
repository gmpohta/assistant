/* ============================================================
 * Действия над статьёй/символами/уравнениями/блоками (вызовы API)
 *
 * Все мутирующие эндпоинты возвращают PatchResultOut, поэтому
 * применяем результат единообразно через applyPatchResult.
 * ============================================================ */
import { api, errorMessage } from "../api/client.js";
import { store, setStatus, applyPatchResult, loadArticle, refreshIssues } from "../store/index.js";

async function patchCall(promise, successMsg) {
  const res = await promise;
  if (!res.ok) {
    setStatus("Ошибка: " + errorMessage(res), "error");
    return false;
  }
  applyPatchResult(res);
  // эндпоинты возвращают 200 даже при applied=false (ошибки валидации)
  if (res.data?.applied === false) return false;
  if (successMsg) setStatus(successMsg, "ok");
  return true;
}

/** Перезагрузка статьи + валидации из БД. */
export async function reload() {
  return loadArticle();
}

/** Перепроверить текущую статью. */
export async function validate() {
  return refreshIssues();
}

/** Текущий canonical TeX статьи (для редактора). */
export async function getTex() {
  const res = await api.getLatex();
  if (!res.ok) {
    setStatus("Ошибка: " + errorMessage(res), "error");
    return null;
  }
  return res.data;
}

/** Разобрать TeX из редактора и применить diff. */
export async function applyTex(tex) {
  return patchCall(api.applyLatex(tex), "TeX применён");
}

// ---- символы ----
export const saveSymbol = (symbol) => patchCall(api.upsertSymbol(symbol), "Символ сохранён");
export const deleteSymbol = (key) => patchCall(api.deleteSymbol(key), "Символ удалён");

// ---- уравнения ----
export const saveEquation = (equation) => patchCall(api.upsertEquation(equation), "Уравнение сохранено");
export const deleteEquation = (eqId) => patchCall(api.deleteEquation(eqId), "Уравнение удалено");

// ---- блоки ----
export const saveBlock = (block) => patchCall(api.upsertBlock(block), "Блок сохранён");
export const deleteBlock = (blockId) => patchCall(api.deleteBlock(blockId), "Блок удалён");

// ---- привязки ----
export const linkEquation = (blockId, eqId) => patchCall(api.linkEquation(blockId, eqId), "Уравнение привязано");
export const unlinkEquation = (blockId, eqId) => patchCall(api.unlinkEquation(blockId, eqId), "Уравнение отвязано");
export const linkSymbol = (blockId, key) => patchCall(api.linkSymbol(blockId, key), "Символ привязан");
export const unlinkSymbol = (blockId, key) => patchCall(api.unlinkSymbol(blockId, key), "Символ отвязан");

// ---- мета ----
export const setTitle = (title) => patchCall(api.setTitle(title), "Заголовок сохранён");
export const setPreamble = (preamble) => patchCall(api.setPreamble(preamble), "Преамбула сохранена");

// ---- безопасные авто-исправления ----
function buildSafeFixOps(issues) {
  const ops = [];
  for (const iss of issues || []) {
    if (iss.severity !== "error" || !iss.fixable) continue;
    if (iss.code === "E_SYMBOL_UNKNOWN" && iss.payload?.where === "block.symbol_keys") {
      if (iss.block_id && iss.symbol_key)
        ops.push({ op: "unlink_symbol_from_block", block_id: iss.block_id, symbol_key: iss.symbol_key });
    } else if (iss.code === "E_EQUATION_UNKNOWN" && iss.payload?.where === "block.eq_ids") {
      if (iss.block_id && iss.eq_id)
        ops.push({ op: "unlink_eq_from_block", block_id: iss.block_id, eq_id: iss.eq_id });
    } else if (iss.code === "E_EQ_NOT_LINKED") {
      if (iss.block_id && iss.eq_id)
        ops.push({ op: "link_eq_to_block", block_id: iss.block_id, eq_id: iss.eq_id });
    }
  }
  const seen = new Set();
  return ops.filter((op) => {
    const sig = JSON.stringify(op);
    if (seen.has(sig)) return false;
    seen.add(sig);
    return true;
  });
}

export async function fixSafe() {
  const ops = buildSafeFixOps(store.issues);
  if (!ops.length) {
    setStatus("Нет безопасных исправлений", "info");
    return false;
  }
  return patchCall(api.patch(ops, "safe fix"), `Исправлено: ${ops.length}`);
}
