/* ============================================================
 * Подсветка известных/неизвестных символов и формул в CodeMirror
 * ============================================================ */

const SYM_RE =
  /\\(?:vec|hat|bar|tilde|dot|ddot|mathbf|mathcal|mathbb|mathrm)\{[A-Za-z][A-Za-z0-9_]*\}/g;
const LAB_RE = /\\label\{(eq:[A-Za-z0-9_\-]+)\}/g;

export function highlightEditor(cm, article) {
  if (!cm) return;
  cm.getAllMarks().forEach((m) => m.clear());

  const known = new Set(
    Object.values(article?.symbols || {}).flatMap((s) => s.forms.map((f) => f.latex.trim())),
  );

  const lineCount = cm.lineCount();
  for (let ln = 0; ln < lineCount; ln++) {
    const line = cm.getLine(ln);
    let m;
    SYM_RE.lastIndex = 0;
    while ((m = SYM_RE.exec(line)) !== null) {
      cm.markText(
        { line: ln, ch: m.index },
        { line: ln, ch: m.index + m[0].length },
        { className: known.has(m[0]) ? "hl-sym-ok" : "hl-sym-unknown" },
      );
    }
    LAB_RE.lastIndex = 0;
    while ((m = LAB_RE.exec(line)) !== null) {
      const eqExists = !!article?.equations?.[m[1]];
      cm.markText(
        { line: ln, ch: m.index },
        { line: ln, ch: m.index + m[0].length },
        { className: eqExists ? "hl-eq-ok" : "hl-eq-unknown" },
      );
    }
  }
}
