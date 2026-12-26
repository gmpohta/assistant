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
    key: str                     # машинный id: "E_field"
    forms: list[SymbolForm] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)  # "gauge-field", "spin-1/2", "conserved", "positive-definite",
    meaning: str = "" # смысл и ограничения (текстом)
    used_in: list[str] = field(default_factory=list)

    @property
    def canon_latex(self) -> str:
        """Каноническая форма — то, что печатается при первом вводе."""
        for f in self.forms:
            if f.is_canonical:
                return f.latex
        return self.forms[0].latex if self.forms else ""

    def all_latex(self) -> set[str]:
        return {f.latex.strip() for f in self.forms}

    def has_form(self, latex: str) -> bool:
        return latex.strip() in self.all_latex()


@dataclass
class Equation:
    eq_id: str
    latex: str
    block_id: str
    symbols: list[str] = field(default_factory=list)    # все символы
    derived_from: list[str] = field(default_factory=list) # eq_id
    tags: list[str] = field(default_factory=list)        # "main", "linearized", "weak-form"
    note: str = ""                             # человекочитаемое описание


@dataclass
class Block:
    block_id: str            # "B3"
    order: int
    title: str = ""
    summary: str = ""        # 1-3 предложения: о чём блок
    latex_body: str = ""     # тело блока (то, что идёт в \section/\subsection)
    eq_ids: list[str] = field(default_factory=list)
    symbol_keys: list[str] = field(default_factory=list)
    # ссылки
    refs_eq: list[str] = field(default_factory=list)         # "eq:3" eq_id
    refs_sym: list[str] = field(default_factory=list)        # "E_field" key


@dataclass
class Article:
    title: str = ""
    preamble: str = r"\documentclass{article}\usepackage{amsmath,amssymb}"
    symbols: dict[str, Symbol] = field(default_factory=dict)
    equations: dict[str, Equation] = field(default_factory=dict)
    blocks: dict[str, Block] = field(default_factory=dict)
    next_block_num: int = 1
    next_eq_num: int = 1
