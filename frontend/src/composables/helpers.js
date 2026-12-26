/* ============================================================
 * Helpers: действия по кодам валидации и подсказки ключей
 * ============================================================ */

export const ISSUE_ACTIONS = {
  E_SYMBOL_UNKNOWN: [{ id: "create-symbol", label: "Создать символ" }],
  E_EQ_UNPARSED: [{ id: "parse-equation", label: "Разобрать формулу" }],
  E_EQ_WRONG_BLOCK: [{ id: "move-eq", label: "Перенести в текущий блок" }],
  E_REF_EQ_MISSING: [{ id: "remove-ref", label: "Удалить ссылку" }],
  E_REF_SYM_MISSING: [{ id: "remove-ref", label: "Удалить ссылку" }],
  E_BLOCK_EQ_MISSING: [{ id: "remove-ref", label: "Удалить ссылку" }],
  W_LATEX_COLLISION: [{ id: "open-symbols", label: "Открыть символы" }],
};

export function suggestKey(latex) {
  const m = /\\[a-zA-Z]+\{?([A-Za-z][A-Za-z0-9]*)\}?/.exec(latex || "");
  const base = m ? m[1] : "sym";
  return `${base.toLowerCase()}_sym`;
}
