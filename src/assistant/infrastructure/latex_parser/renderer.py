from __future__ import annotations
from assistant.domain.models.article import Article, Equation

class LatexArticleRenderer:
    def render_article(self, art: Article) -> str:
        lines: list[str] = []

        lines.append(f"% @title {art.title}")
        lines.append(f"% @preamble {art.preamble}")
        lines.append("")

        # --- символы ---
        for sym in art.symbols.values():
            forms = " | ".join(f.latex for f in sym.forms)
            canon = sym.canon_latex
            tags = ",".join(sym.tags)
            meaning = sym.meaning.replace("\n", " ")
            lines.append(
                f"% @symbol {sym.key} | {canon} | {forms} | "
                f"tags={tags} | meaning={meaning}"
            )
        if art.symbols:
            lines.append("")

        # --- блоки ---
        blocks_sorted = sorted(art.blocks.values(), key=lambda b: b.order)
        for b in blocks_sorted:
            lines.append(
                f"% @block {b.block_id} | order={b.order} | "
                f"title={b.title} | summary={b.summary}"
            )
            for sk in b.symbol_keys:
                lines.append(f"% @block-symbol {sk}")
            lines.append(b.latex_body.rstrip("\n"))
            lines.append("")

            # уравнения блока — метаданные после тела
            for eq_id in b.eq_ids:
                eq = art.equations.get(eq_id)
                if eq is None:
                    continue
                lines.append(self._serialize_eq_meta(eq))
            lines.append("")

        return "\n".join(lines).rstrip() + "\n"


    def _serialize_eq_meta(self, eq: Equation) -> str:
        return (
            f"% @eq {eq.eq_id} | "
            f"symbols={','.join(eq.symbols)} | "
            f"derived_from={','.join(eq.derived_from)} | "
            f"tags={','.join(eq.tags)} | "
            f"note={eq.note.replace(chr(10), ' ')}"
        )