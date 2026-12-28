from __future__ import annotations
from typing import Any

from assistant.domain.models.article import Article


class ArticleDiffService:
    def diff_article(self, old: Article, new: Article) -> list[dict[str, Any]]:
        ops: list[dict[str, Any]] = []

        # мета
        if old.title != new.title:
            ops.append({"op": "set_title", "title": new.title})
        if old.preamble != new.preamble:
            ops.append({"op": "set_preamble", "preamble": new.preamble})

        # символы
        for key, sym in new.symbols.items():
            if key not in old.symbols or not self._sym_equal(old.symbols[key], sym):
                ops.append({"op": "upsert_symbol", "symbol": self._sym_to_dict(sym)})
        for key in old.symbols:
            if key not in new.symbols:
                ops.append({"op": "delete_symbol", "key": key})

        # блоки
        for bid, b in new.blocks.items():
            if bid not in old.blocks or not self._block_equal(old.blocks[bid], b):
                ops.append({"op": "upsert_block", "block": self._block_to_dict(b)})
        for bid in old.blocks:
            if bid not in new.blocks:
                ops.append({"op": "delete_block", "block_id": bid})

        # уравнения
        for eid, e in new.equations.items():
            if eid not in old.equations or not self._eq_equal(old.equations[eid], e):
                ops.append({"op": "upsert_equation", "equation": self._eq_to_dict(e)})
        for eid in old.equations:
            if eid not in new.equations:
                ops.append({"op": "delete_equation", "eq_id": eid})

        return ops


    def _sym_to_dict(self, s) -> dict:
        return {
            "key": s.key,
            "forms": [{"latex": f.latex, "is_canonical": f.is_canonical, "note": f.note}
                    for f in s.forms],
            "tags": list(s.tags),
            "meaning": s.meaning,
        }


    def _eq_to_dict(self, e) -> dict:
        return {
            "eq_id": e.eq_id, "latex": e.latex, "block_id": e.block_id,
            "symbols": list(e.symbols), "derived_from": list(e.derived_from),
            "tags": list(e.tags), "note": e.note,
        }


    def _block_to_dict(self, b) -> dict:
        return {
            "block_id": b.block_id, "order": b.order, "title": b.title,
            "summary": b.summary, "latex_body": b.latex_body,
            "eq_ids": list(b.eq_ids), "symbol_keys": list(b.symbol_keys),
        }


    def _sym_equal(self, a, b) -> bool:
        return (
            a.meaning == b.meaning and a.tags == b.tags and
            [(f.latex, f.is_canonical, f.note) for f in a.forms] ==
            [(f.latex, f.is_canonical, f.note) for f in b.forms]
        )


    def _eq_equal(self, a, b) -> bool:
        return (
            a.latex == b.latex and a.block_id == b.block_id and
            a.symbols == b.symbols and a.derived_from == b.derived_from and
            a.tags == b.tags and a.note == b.note
        )


    def _block_equal(self, a, b) -> bool:
        return (
            a.order == b.order and a.title == b.title and a.summary == b.summary and
            a.latex_body == b.latex_body and a.eq_ids == b.eq_ids and
            a.symbol_keys == b.symbol_keys
        )