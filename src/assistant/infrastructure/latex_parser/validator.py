import re
from assistant.domain.models.article import Article
from assistant.domain.dto.article_dto import ValidationIssue
from assistant.domain.validation.validation_rules import (
    issue,
    R_E_SYMBOL_UNKNOWN, R_E_EQUATION_UNKNOWN, R_E_EQ_UNPARSED,
    R_E_EQ_WRONG_BLOCK, R_E_EQ_NOT_LINKED,
    R_W_LATEX_COLLISION,
)


LABEL_RE = re.compile(r"\\label\{(?P<lab>eq:[A-Za-z0-9_\-]+)\}")
SYM_USE_RE = re.compile(
    r"(?P<full>\\(?:vec|hat|bar|tilde|dot|ddot|mathbf|mathcal|mathbb|mathrm)"
    r"\{[A-Za-z][A-Za-z0-9_]*\})"
)
GREEK_RE = re.compile(
    r"\\(?P<name>alpha|beta|gamma|delta|epsilon|varepsilon|zeta|eta|theta|vartheta|"
    r"iota|kappa|lambda|mu|nu|xi|pi|rho|sigma|tau|upsilon|phi|varphi|chi|psi|omega|"
    r"Gamma|Delta|Theta|Lambda|Xi|Pi|Sigma|Upsilon|Phi|Psi|Omega)\b"
)


class LatexArticleValidator:
    def validate(self, art: Article) -> list[ValidationIssue]:
        out: list[ValidationIssue] = []
        out += self._check_block_eq_links(art)
        out += self._check_block_symbol_links(art)
        out += self._check_eq_links(art)
        out += self._check_latex_collisions(art)
        out += self._check_labels_in_body(art)
        out += self._check_symbols_in_body(art)
        return out

    # ---- block ↔ equation ----
    def _check_block_eq_links(self, art: Article) -> list[ValidationIssue]:
        out = []
        for b in art.blocks.values():
            for eq_id in b.eq_ids:
                eq = art.equations.get(eq_id)
                if not eq:
                    out.append(issue(
                        R_E_EQUATION_UNKNOWN,
                        f"Блок {b.block_id} ссылается на несуществующее уравнение {eq_id}",
                        block_id=b.block_id, eq_id=eq_id,
                        payload={"where": "block.eq_ids"},
                    ))
                elif eq.block_id != b.block_id:
                    out.append(issue(
                        R_E_EQ_WRONG_BLOCK,
                        f"Уравнение {eq_id} помечено как в {eq.block_id}, "
                        f"но указано в {b.block_id}",
                        block_id=b.block_id, eq_id=eq_id,
                        payload={"declared_in": eq.block_id, "found_in": b.block_id},
                    ))
            for eq_id in b.refs_eq:
                if eq_id not in art.equations:
                    out.append(issue(
                        R_E_EQUATION_UNKNOWN,
                        f"Блок {b.block_id} ссылается на несуществующее уравнение {eq_id}",
                        block_id=b.block_id, eq_id=eq_id,
                        payload={"where": "block.refs_eq"},
                    ))
        for eq in art.equations.values():
            b = art.blocks.get(eq.block_id)
            if b and eq.eq_id not in b.eq_ids:
                out.append(issue(
                    R_E_EQ_NOT_LINKED,
                    f"Уравнение {eq.eq_id} принадлежит {b.block_id}, "
                    f"но не в block.eq_ids",
                    block_id=b.block_id, eq_id=eq.eq_id,
                ))
        return out

    # ---- block ↔ symbol ----
    def _check_block_symbol_links(self, art: Article) -> list[ValidationIssue]:
        out = []
        for b in art.blocks.values():
            for k in b.symbol_keys:
                if k not in art.symbols:
                    out.append(issue(
                        R_E_SYMBOL_UNKNOWN,
                        f"Блок {b.block_id} использует несуществующий символ {k}",
                        block_id=b.block_id, symbol_key=k,
                        payload={"where": "block.symbol_keys"},
                    ))
            for k in b.refs_sym:
                if k not in art.symbols:
                    out.append(issue(
                        R_E_SYMBOL_UNKNOWN,
                        f"Блок {b.block_id} ссылается на несуществующий символ {k}",
                        block_id=b.block_id, symbol_key=k,
                        payload={"where": "block.refs_sym"},
                    ))
        return out

    # ---- eq → symbols / derived_from ----
    def _check_eq_links(self, art: Article) -> list[ValidationIssue]:
        out = []
        for eq in art.equations.values():
            for where, keys in (("eq.symbols", eq.symbols)):
                for k in keys:
                    if k not in art.symbols:
                        out.append(issue(
                            R_E_SYMBOL_UNKNOWN,
                            f"Уравнение {eq.eq_id} использует неизвестный символ {k} "
                            f"({where})",
                            eq_id=eq.eq_id, symbol_key=k,
                            payload={"where": where},
                        ))
            for d in eq.derived_from:
                if d not in art.equations:
                    out.append(issue(
                        R_E_EQUATION_UNKNOWN,
                        f"Уравнение {eq.eq_id} выведено из несуществующего {d}",
                        eq_id=eq.eq_id, eq_id_missing=d,
                        payload={"where": "eq.derived_from", "missing": d},
                    ))
        return out

    # ---- коллизии ----
    def _check_latex_collisions(self, art: Article) -> list[ValidationIssue]:
        by_latex: dict[str, list[str]] = {}
        for s in art.symbols.values():
            for f in s.forms:
                by_latex.setdefault(f.latex.strip(), []).append(s.key)
        return [
            issue(R_W_LATEX_COLLISION,
                f"Одинаковый LaTeX '{latex}' у символов: {', '.join(keys)}",
                payload={"latex": latex, "keys": keys})
            for latex, keys in by_latex.items() if len(set(keys)) > 1
        ]

    # ---- \label в теле ----
    def _check_labels_in_body(self, art: Article) -> list[ValidationIssue]:
        out = []
        for b in art.blocks.values():
            for m in LABEL_RE.finditer(b.latex_body):
                eq_id = m.group("lab")
                if eq_id not in art.equations:
                    out.append(issue(
                        R_E_EQ_UNPARSED,
                        f"В теле {b.block_id} есть \\label{{{eq_id}}}, "
                        f"но нет записи в equations",
                        block_id=b.block_id, eq_id=eq_id,
                        payload={"latex_preview": b.latex_body[m.start():m.start() + 200]},
                    ))
        return out

    def _check_symbols_in_body(self, art: Article) -> list[ValidationIssue]:
        # latex → symbol_key (все формы)
        form_to_key: dict[str, str] = {}
        for s in art.symbols.values():
            for f in s.forms:
                form_to_key.setdefault(f.latex.strip(), s.key)

        out: list[ValidationIssue] = []
        for b in art.blocks.values():
            seen: set[str] = set()
            for rx in (SYM_USE_RE, GREEK_RE):
                for m in rx.finditer(b.latex_body):
                    full = m.group("full") if "full" in m.groupdict() else "\\" + m.group("name")
                    if full in seen:
                        continue
                    seen.add(full)
                    if full in form_to_key:
                        # форма известна; проверяем, что символ указан в block.symbol_keys
                        key = form_to_key[full]
                        if key not in b.symbol_keys:
                            out.append(issue(
                                R_E_SYMBOL_UNKNOWN,   # или новый код E_SYM_NOT_IN_BLOCK
                                f"В {b.block_id} используется форма '{full}' символа {key}, "
                                f"но {key} не в block.symbol_keys",
                                block_id=b.block_id, symbol_key=key,
                                payload={"where": "block.symbol_keys", "latex": full},
                            ))
                        continue
                    # формы нет ни у одного символа
                    out.append(issue(
                        R_E_SYMBOL_UNKNOWN,
                        f"В {b.block_id} найден символ '{full}', не заведённый в symbols",
                        block_id=b.block_id,
                        payload={"where": "latex_body", "latex": full},
                    ))
        return out