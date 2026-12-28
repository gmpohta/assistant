/* ============================================================
 * Helpers: действия по кодам валидации и утилиты для форм
 * ============================================================ */

// Действия, доступные человеку для каждого кода валидации.
export const ISSUE_ACTIONS = {
  E_SYMBOL_UNKNOWN: [
    { id: "create-symbol", label: "Создать символ" },
    { id: "open-block", label: "Открыть блок" },
  ],
  E_EQUATION_UNKNOWN: [{ id: "open-equation", label: "Изменить уравнение" }],
  E_EQ_UNPARSED: [{ id: "create-equation", label: "Создать уравнение" }],
  E_EQ_WRONG_BLOCK: [
    { id: "move-eq", label: "Перенести сюда" },
    { id: "open-equation", label: "Изменить" },
  ],
  E_EQ_NOT_LINKED: [{ id: "link-eq", label: "Привязать" }],
  W_LATEX_COLLISION: [{ id: "open-symbols", label: "Открыть символы" }],
};

/** Подсказка key для нового символа из его LaTeX. */
export function suggestKey(latex) {
  const wrapped = /\\(?:vec|hat|bar|tilde|dot|ddot|mathbf|mathcal|mathbb|mathrm)\{([A-Za-z][A-Za-z0-9_]*)\}/.exec(
    latex || "",
  );
  if (wrapped) return wrapped[1];
  const plain = /\\([A-Za-z]+)/.exec(latex || "");
  return plain ? plain[1] : "sym";
}

/** "a, b, c" -> ["a","b","c"] */
export function splitList(value) {
  return String(value || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

/** ["a","b"] -> "a, b" */
export function joinList(list) {
  return (list || []).join(", ");
}

/** Генерирует свободный block_id вида block-N. */
export function nextBlockId(article) {
  const existing = new Set(Object.keys(article?.blocks || {}));
  let n = article?.next_block_num ?? 1;
  let id = `block-${n}`;
  while (existing.has(id)) {
    n += 1;
    id = `block-${n}`;
  }
  return id;
}

/** Генерирует свободный eq_id вида eq:N. */
export function nextEqId(article) {
  const existing = new Set(Object.keys(article?.equations || {}));
  let n = article?.next_eq_num ?? 1;
  let id = `eq:${n}`;
  while (existing.has(id)) {
    n += 1;
    id = `eq:${n}`;
  }
  return id;
}
