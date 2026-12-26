from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


def _strip_required(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("must not be blank")
    return v


def _strip_opt(v: str | None) -> str | None:
    if v is None:
        return None
    v = v.strip()
    if not v:
        raise ValueError("must not be blank")
    return v


# ───────────── symbols ─────────────

class SymbolFormIn(BaseModel):
    latex: str = Field(min_length=1)
    is_canonical: bool = False
    note: str = ""


class SymbolIn(BaseModel):
    key: str = Field(min_length=1)
    latex: str = Field(min_length=1)
    tags: list[str] = []
    meaning: str = ""
    used_in: list[str] = []

    @field_validator("key", "latex")
    @classmethod
    def _v(cls, v: str) -> str:
        return _strip_required(v)


class SymbolPatch(BaseModel):
    latex: str | None = None
    meaning: str | None = None
    tags: list[str] | None = None
    used_in: list[str] | None = None

    @field_validator("latex")
    @classmethod
    def _v(cls, v: str | None) -> str | None:
        return _strip_opt(v)


class SymbolFormOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    latex: str
    is_canonical: bool
    note: str


class SymbolOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    key: str
    forms: list[SymbolFormOut]
    tags: list[str]
    meaning: str
    used_in: list[str]


# ───────────── equations ─────────────

class EquationIn(BaseModel):
    eq_id: str = Field(min_length=1)
    latex: str = Field(min_length=1)
    block_id: str = Field(min_length=1)
    symbols: list[str] = []
    derived_from: list[str] = []
    tags: list[str] = []
    note: str = ""

    @field_validator("eq_id", "latex", "block_id")
    @classmethod
    def _v(cls, v: str) -> str:
        return _strip_required(v)


class EquationPatch(BaseModel):
    latex: str | None = None
    symbols: list[str] | None = None
    derived_from: list[str] | None = None
    tags: list[str] | None = None
    note: str | None = None

    @field_validator("latex")
    @classmethod
    def _v(cls, v: str | None) -> str | None:
        return _strip_opt(v)


class EquationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    eq_id: str
    latex: str
    block_id: str
    symbols: list[str]
    derived_from: list[str]
    tags: list[str]
    note: str


# ───────────── blocks / article ─────────────

class BlockOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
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
    model_config = ConfigDict(from_attributes=True)
    title: str
    preamble: str
    next_block_num: int
    next_eq_num: int
    symbols: dict[str, SymbolOut]
    equations: dict[str, EquationOut]
    blocks: dict[str, BlockOut]


# ───────────── issues / envelopes ─────────────

class ValidationIssueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    code: str
    severity: Literal["error", "warning", "info"]
    message: str
    block_id: str | None = None
    eq_id: str | None = None
    symbol_key: str | None = None
    fixable: bool = False
    payload: dict | None = None


class ValidateSummaryOut(BaseModel):
    errors: int
    warnings: int


class ImportResultOut(BaseModel):
    saved: bool
    article: ArticleOut


class SymbolsListOut(BaseModel):
    symbols: dict[str, SymbolOut]


class OkEnvelope[T](BaseModel):
    ok: bool = True
    data: T | None = None
    issues: list[ValidationIssueOut] = []


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorEnvelope(BaseModel):
    ok: bool = False
    error: ErrorBody
    issues: list[ValidationIssueOut] = []