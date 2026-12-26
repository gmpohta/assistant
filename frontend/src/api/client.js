/* ============================================================
 * API client — обёртка над fetch к FastAPI (/api)
 * ============================================================ */

/**
 * @param {"GET"|"POST"|"PATCH"|"DELETE"} method
 * @param {string} url
 * @param {unknown} [body] — объект, сериализуется в JSON
 * @returns {Promise<{status: number, ok?: boolean, data?: any, issues?: any[], error?: {code?: string, message?: string}}>}
 */
export async function api(method, url, body) {
  const opts = { method, headers: {} };
  if (body !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const r = await fetch(url, opts);
  const ct = r.headers.get("content-type") || "";
  if (ct.includes("application/json")) {
    const j = await r.json();
    return { status: r.status, ...j };
  }
  return { status: r.status, ok: r.ok, data: await r.text(), issues: [] };
}

/** Читает текст /api/tex (plain text) */
export async function fetchTex() {
  const r = await fetch("/api/tex");
  return r.text();
}
