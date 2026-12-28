from dataclasses import dataclass, field
from typing import Optional
import re

@dataclass
class SymbolForm:
    latex: str
    is_canonical: bool = False
    note: str = ""


@dataclass
class Symbol:
    key: str
    forms: list[SymbolForm] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    meaning: str = ""

    @property
    def canon_latex(self) -> str:
        for f in self.forms:
            if f.is_canonical:
                return f.latex
        return self.forms[0].latex if self.forms else ""

    def all_latex(self) -> set[str]:
        return {f.latex.strip() for f in self.forms}

    def has_form(self, latex: str) -> bool:
        return latex.strip() in self.all_latex()

    # used_in убран — вычисляется в Article.used_in_of(key)


@dataclass
class Equation:
    eq_id: str
    latex: str
    block_id: str
    symbols: list[str] = field(default_factory=list)
    derived_from: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    note: str = ""


@dataclass
class Block:
    block_id: str
    order: int
    title: str = ""
    summary: str = ""
    latex_body: str = ""
    eq_ids: list[str] = field(default_factory=list)        # владение
    symbol_keys: list[str] = field(default_factory=list)   # использование в теле
    # refs_eq / refs_sym убраны — вычисляются в Article

    # --- производные ---

    def owned_eq_ids(self) -> list[str]:
        return list(self.eq_ids)


@dataclass
class Article:
    title: str = ""
    preamble: str = r"\documentclass{article}\usepackage{amsmath,amssymb}"
    symbols: dict[str, Symbol] = field(default_factory=dict)
    equations: dict[str, Equation] = field(default_factory=dict)
    blocks: dict[str, Block] = field(default_factory=dict)
    next_block_num: int = 1
    next_eq_num: int = 1

    # ---- производные индексы ----

    def used_in_of(self, symbol_key: str) -> list[str]:
        """Блоки, в symbol_keys которых есть symbol_key."""
        return sorted(
            b.block_id for b in self.blocks.values()
            if symbol_key in b.symbol_keys
        )

    def refs_eq_of(self, block_id: str) -> list[str]:
        """Уравнения, на которые блок ссылается через derived_from,
        но которые ему не принадлежат."""
        own = set(self.blocks[block_id].eq_ids) if block_id in self.blocks else set()
        out: set[str] = set()
        for eq in self.equations.values():
            if eq.block_id == block_id:
                continue
            # если блок владеет хотя бы одним из предков eq — считаем ссылкой
            if any(d in own for d in eq.derived_from):
                out.add(eq.eq_id)
        return sorted(out)

    def refs_sym_of(self, block_id: str) -> list[str]:
        """Символы, которые используются в блоках-потомках по derived_from,
        но не входят в symbol_keys этого блока."""
        if block_id not in self.blocks:
            return []
        own_syms = set(self.blocks[block_id].symbol_keys)
        own_eqs = set(self.blocks[block_id].eq_ids)
        out: set[str] = set()
        for eq in self.equations.values():
            if eq.eq_id in own_eqs:
                continue
            if any(d in own_eqs for d in eq.derived_from):
                out.update(eq.symbols)
        return sorted(out - own_syms)