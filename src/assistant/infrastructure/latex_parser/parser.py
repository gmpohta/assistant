from __future__ import annotations
import re
from assistant.domain.models.article import (
    Article, Symbol, SymbolForm, Equation, Block,
)

LABEL_RE = re.compile(r"\\label\{(?P<eq_id>eq:[A-Za-z0-9_\-]+)\}")

TITLE_RE = re.compile(r"^%\s*@title\s*(?P<v>.*)$")
PREAMBLE_RE = re.compile(r"^%\s*@preamble\s*(?P<v>.*)$")
SYMBOL_RE = re.compile(r"^%\s*@symbol\s+(?P<rest>.+)$")
BLOCK_RE = re.compile(r"^%\s*@block\s+(?P<rest>.+)$")
BLOCK_SYM_RE = re.compile(r"^%\s*@block-symbol\s+(?P<key>\S+)\s*$")
EQ_RE = re.compile(r"^%\s*@eq\s+(?P<rest>.+)$")

BEGIN_EQ_RE = re.compile(r"\\begin\{equation\*?\}")
END_EQ_RE = re.compile(r"\\end\{equation\*?\}")


class LatexArticleParser:
    def parse_article(self, text: str) -> Article:
        art = Article()
        lines = text.splitlines()

        current_block: Block | None = None
        body_lines: list[str] = []
        pending_eq_meta: dict[str, dict] = {}

        def flush_body() -> None:
            nonlocal body_lines
            if current_block is not None:
                current_block.latex_body = "\n".join(body_lines).rstrip()
            body_lines = []

        for raw in lines:
            line = raw.rstrip("\n")

            m = TITLE_RE.match(line)
            if m:
                art.title = m.group("v").strip()
                continue

            m = PREAMBLE_RE.match(line)
            if m:
                art.preamble = m.group("v").strip()
                continue

            m = SYMBOL_RE.match(line)
            if m:
                sym = self._parse_symbol(m.group("rest"))
                if sym:
                    art.symbols[sym.key] = sym
                continue

            m = BLOCK_RE.match(line)
            if m:
                flush_body()
                current_block = self._parse_block(m.group("rest"))
                if current_block:
                    art.blocks[current_block.block_id] = current_block
                continue

            m = BLOCK_SYM_RE.match(line)
            if m and current_block is not None:
                current_block.symbol_keys.append(m.group("key"))
                continue

            m = EQ_RE.match(line)
            if m:
                meta = self._parse_eq_meta(m.group("rest"))
                if meta and meta.get("eq_id"):
                    pending_eq_meta[meta["eq_id"]] = meta
                continue

            # обычная строка — в тело текущего блока
            if current_block is not None:
                body_lines.append(line)

        flush_body()

        # извлекаем уравнения из тел блоков
        self._extract_equations(art, pending_eq_meta)

        return art


    # ---------- парсеры строк-маркеров ----------

    def _split_fields(self, s: str) -> list[str]:
        return [p.strip() for p in s.split("|")]


    def _parse_symbol(self, rest: str) -> Symbol | None:
        parts = self._split_fields(rest)
        if not parts or not parts[0]:
            return None
        key = parts[0]
        canon = parts[1] if len(parts) > 1 and parts[1] else None
        forms_raw = parts[2] if len(parts) > 2 and parts[2] else ""

        forms: list[SymbolForm] = []
        if canon:
            forms.append(SymbolForm(latex=canon, is_canonical=True))
        for f in forms_raw.split("|"):
            f = f.strip()
            if f and f != canon:
                forms.append(SymbolForm(latex=f, is_canonical=False))

        tags: list[str] = []
        meaning = ""
        for p in parts[3:]:
            if p.startswith("tags="):
                tags = [t.strip() for t in p[5:].split(",") if t.strip()]
            elif p.startswith("meaning="):
                meaning = p[8:].strip()

        return Symbol(key=key, forms=forms, tags=tags, meaning=meaning)


    def _parse_block(self, rest: str) -> Block | None:
        parts = self._split_fields(rest)
        if not parts or not parts[0]:
            return None
        block_id = parts[0]
        order = 0
        title = ""
        summary = ""
        for p in parts[1:]:
            if p.startswith("order="):
                try:
                    order = int(p[6:])
                except ValueError:
                    order = 0
            elif p.startswith("title="):
                title = p[6:].strip()
            elif p.startswith("summary="):
                summary = p[8:].strip()
        return Block(block_id=block_id, order=order, title=title, summary=summary)


    def _parse_eq_meta(self, rest: str) -> dict | None:
        parts = self._split_fields(rest)
        if not parts or not parts[0]:
            return None
        meta: dict = {"eq_id": parts[0]}
        for p in parts[1:]:
            if p.startswith("symbols="):
                meta["symbols"] = [x.strip() for x in p[8:].split(",") if x.strip()]
            elif p.startswith("derived_from="):
                meta["derived_from"] = [x.strip() for x in p[13:].split(",") if x.strip()]
            elif p.startswith("tags="):
                meta["tags"] = [x.strip() for x in p[5:].split(",") if x.strip()]
            elif p.startswith("note="):
                meta["note"] = p[5:].strip()
        return meta


    # ---------- извлечение уравнений ----------

    def _extract_equations(self, art: Article, pending: dict[str, dict]) -> None:
        """Ищет \\begin{equation}...\\end{equation} (и equation*) в latex_body
        блоков. eq_id берётся из \\label{eq:...}; если его нет — из % @eq.
        """
        for b in art.blocks.values():
            for m in self._iter_equation_envs(b.latex_body):
                env_text = m
                label = LABEL_RE.search(env_text)
                if label:
                    eq_id = label.group("eq_id")
                else:
                    # нет \label — ищем % @eq, который остался в теле?
                    # маркеры уже вырезаны, поэтому без label уравнение не привязать
                    continue

                meta = pending.get(eq_id, {})
                eq = Equation(
                    eq_id=eq_id,
                    latex=env_text.strip(),
                    block_id=b.block_id,
                    symbols=list(meta.get("symbols", [])),
                    derived_from=list(meta.get("derived_from", [])),
                    tags=list(meta.get("tags", [])),
                    note=meta.get("note", ""),
                )
                art.equations[eq_id] = eq
                if eq_id not in b.eq_ids:
                    b.eq_ids.append(eq_id)


    def _iter_equation_envs(self, body: str):
        pos = 0
        while True:
            m = BEGIN_EQ_RE.search(body, pos)
            if not m:
                break
            end = END_EQ_RE.search(body, m.end())
            if not end:
                break
            yield body[m.start():end.end()]
            pos = end.end()