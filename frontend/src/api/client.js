/* ============================================================
 * API client — обёртка над fetch к FastAPI (/api)
 *
 * Контракт ответов (актуальный backend):
 *   GET  /article             -> ArticleOut
 *   GET  /article/validate    -> IssueOut[]
 *   GET  /article/latex       -> plain text
 *   POST /article/latex       -> PatchResultOut (text/plain на входе)
 *   POST /article/patch[...]  -> PatchResultOut
 *   POST/DELETE symbols/equations/blocks/links, PUT title/preamble
 *                              -> PatchResultOut {applied, issues, article}
 *   ошибки -> HTTP != 2xx + {error: {code, message, ...}}
 *
 * Все методы возвращают { status, ok, data }.
 * ============================================================ */

const BASE = "/api";

async function request(method, url, options = {}) {
  const headers = { ...(options.headers || {}) };
  let body;

  if (options.raw !== undefined) {
    // сырое тело (например, TeX) — text/plain
    headers["Content-Type"] = "text/plain";
    body = options.raw;
  } else if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(options.body);
  }

  const resp = await fetch(BASE + url, { method, headers, body });
  const ct = resp.headers.get("content-type") || "";
  const data = ct.includes("application/json")
    ? await resp.json()
    : await resp.text();

  return { status: resp.status, ok: resp.ok, data };
}

/** Достаёт текст ошибки из ответа ({error: {message}}) либо fallback. */
export function errorMessage(res) {
  return res?.data?.error?.message || `HTTP ${res?.status ?? "?"}`;
}

export const api = {
  // ---- статья ----
  getArticle: () => request("GET", "/article"),
  validate: () => request("GET", "/article/validate"),
  getLatex: () => request("GET", "/article/latex"),
  applyLatex: (tex) => request("POST", "/article/latex", { raw: tex }),
  patch: (ops, comment = "") => request("POST", "/article/patch", { body: { ops, comment } }),
  dryRun: (ops, comment = "") => request("POST", "/article/patch/dry-run", { body: { ops, comment } }),

  // ---- символы ----
  upsertSymbol: (symbol) => request("POST", "/symbols", { body: symbol }),
  deleteSymbol: (key) => request("DELETE", `/symbols/${encodeURIComponent(key)}`),

  // ---- уравнения ----
  upsertEquation: (equation) => request("POST", "/equations", { body: equation }),
  deleteEquation: (eqId) => request("DELETE", `/equations/${encodeURIComponent(eqId)}`),

  // ---- блоки ----
  upsertBlock: (block) => request("POST", "/blocks", { body: block }),
  deleteBlock: (blockId) => request("DELETE", `/blocks/${encodeURIComponent(blockId)}`),

  // ---- привязки ----
  linkEquation: (blockId, eqId) =>
    request("POST", `/blocks/${encodeURIComponent(blockId)}/equations/${encodeURIComponent(eqId)}`),
  unlinkEquation: (blockId, eqId) =>
    request("DELETE", `/blocks/${encodeURIComponent(blockId)}/equations/${encodeURIComponent(eqId)}`),
  linkSymbol: (blockId, key) =>
    request("POST", `/blocks/${encodeURIComponent(blockId)}/symbols/${encodeURIComponent(key)}`),
  unlinkSymbol: (blockId, key) =>
    request("DELETE", `/blocks/${encodeURIComponent(blockId)}/symbols/${encodeURIComponent(key)}`),

  // ---- мета ----
  setTitle: (title) => request("PUT", "/article/title", { body: { title } }),
  setPreamble: (preamble) => request("PUT", "/article/preamble", { body: { preamble } }),
};
