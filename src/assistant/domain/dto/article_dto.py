from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Any, Literal


@dataclass
class ValidationIssue:
    code: str
    severity: str
    message: str
    block_id: Optional[str] = None
    eq_id: Optional[str] = None
    symbol_key: Optional[str] = None
    fixable: bool = False
    payload: dict = field(default_factory=dict)


# ---------- операции ----------

@dataclass(frozen=True)
class UpsertSymbol:
    op: Literal["upsert_symbol"] = "upsert_symbol"
    symbol: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DeleteSymbol:
    op: Literal["delete_symbol"] = "delete_symbol"
    key: str = ""


@dataclass(frozen=True)
class UpsertEquation:
    op: Literal["upsert_equation"] = "upsert_equation"
    equation: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DeleteEquation:
    op: Literal["delete_equation"] = "delete_equation"
    eq_id: str = ""


@dataclass(frozen=True)
class UpsertBlock:
    op: Literal["upsert_block"] = "upsert_block"
    block: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DeleteBlock:
    op: Literal["delete_block"] = "delete_block"
    block_id: str = ""


@dataclass(frozen=True)
class LinkEqToBlock:
    op: Literal["link_eq_to_block"] = "link_eq_to_block"
    block_id: str = ""
    eq_id: str = ""


@dataclass(frozen=True)
class UnlinkEqFromBlock:
    op: Literal["unlink_eq_from_block"] = "unlink_eq_from_block"
    block_id: str = ""
    eq_id: str = ""


@dataclass(frozen=True)
class LinkSymbolToBlock:
    op: Literal["link_symbol_to_block"] = "link_symbol_to_block"
    block_id: str = ""
    symbol_key: str = ""


@dataclass(frozen=True)
class UnlinkSymbolFromBlock:
    op: Literal["unlink_symbol_from_block"] = "unlink_symbol_from_block"
    block_id: str = ""
    symbol_key: str = ""


@dataclass(frozen=True)
class SetTitle:
    op: Literal["set_title"] = "set_title"
    title: str = ""


@dataclass(frozen=True)
class SetPreamble:
    op: Literal["set_preamble"] = "set_preamble"
    preamble: str = ""


# ---------- патч ----------

@dataclass(frozen=True)
class ArticlePatch:
    ops: list[dict[str, Any]] = field(default_factory=list)
    comment: str = ""


@dataclass(frozen=True)
class PatchResult:
    article: "Article"  # noqa: F821 — forward ref, чтобы не тянуть модель сюда
    issues: list["ValidationIssue"] = field(default_factory=list)  # noqa: F821
    applied: bool = False