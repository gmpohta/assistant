from __future__ import annotations
from typing import Any
from pydantic import BaseModel, Field


# ---------- запросы ----------

class SymbolFormIn(BaseModel):
    latex: str
    is_canonical: bool = False
    note: str = ""


class SymbolIn(BaseModel):
    key: str
    forms: list[SymbolFormIn] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    meaning: str = ""


class EquationIn(BaseModel):
    eq_id: str
    latex: str
    block_id: str
    symbols: list[str] = Field(default_factory=list)
    derived_from: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    note: str = ""


class BlockIn(BaseModel):
    block_id: str
    order: int = 0
    title: str = ""
    summary: str = ""
    latex_body: str = ""
    eq_ids: list[str] = Field(default_factory=list)
    symbol_keys: list[str] = Field(default_factory=list)


class LinkEqIn(BaseModel):
    block_id: str
    eq_id: str


class LinkSymbolIn(BaseModel):
    block_id: str
    symbol_key: str


class PatchOpIn(BaseModel):
    op: str
    # остальные поля — произвольные, разбираются в apply_patch
    model_config = {"extra": "allow"}


class PatchIn(BaseModel):
    ops: list[dict[str, Any]] = Field(default_factory=list)
    comment: str = ""


class TitleIn(BaseModel):
    title: str


class PreambleIn(BaseModel):
    preamble: str


# ---------- ответы ----------

class IssueOut(BaseModel):
    code: str
    severity: str
    message: str
    fixable: bool = False
    block_id: str | None = None
    eq_id: str | None = None
    symbol_key: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class SymbolFormOut(BaseModel):
    latex: str
    is_canonical: bool
    note: str


class SymbolOut(BaseModel):
    key: str
    forms: list[SymbolFormOut]
    tags: list[str]
    meaning: str
    canon_latex: str
    used_in: list[str]


class EquationOut(BaseModel):
    eq_id: str
    latex: str
    block_id: str
    symbols: list[str]
    derived_from: list[str]
    tags: list[str]
    note: str


class BlockOut(BaseModel):
    block_id: str
    order: int
    title: str
    summary: str
    latex_body: str
    eq_ids: list[str]
    symbol_keys: list[str]
    refs_eq: list[str]
    refs_sym: list[str]


class ArticleOut(BaseModel):
    title: str
    preamble: str
    next_block_num: int
    next_eq_num: int
    symbols: list[SymbolOut]
    equations: list[EquationOut]
    blocks: list[BlockOut]


class PatchResultOut(BaseModel):
    applied: bool
    issues: list[IssueOut]
    article: ArticleOut