from __future__ import annotations
from assistant.domain.models.article import Article, Symbol, Equation, Block
from assistant.domain.dto.article_dto import ValidationIssue, PatchResult
from . import schemas


def issue_out(i: ValidationIssue) -> schemas.IssueOut:
    return schemas.IssueOut(
        code=i.code,
        severity=i.severity,
        message=i.message,
        fixable=getattr(i, "fixable", False),
        block_id=getattr(i, "block_id", None),
        eq_id=getattr(i, "eq_id", None),
        symbol_key=getattr(i, "symbol_key", None),
        payload=getattr(i, "payload", {}) or {},
    )


def symbol_out(art: Article, s: Symbol) -> schemas.SymbolOut:
    return schemas.SymbolOut(
        key=s.key,
        forms=[schemas.SymbolFormOut(
            latex=f.latex, is_canonical=f.is_canonical, note=f.note
        ) for f in s.forms],
        tags=list(s.tags),
        meaning=s.meaning,
        canon_latex=s.canon_latex,
        used_in=art.used_in_of(s.key),
    )


def equation_out(e: Equation) -> schemas.EquationOut:
    return schemas.EquationOut(
        eq_id=e.eq_id,
        latex=e.latex,
        block_id=e.block_id,
        symbols=list(e.symbols),
        derived_from=list(e.derived_from),
        tags=list(e.tags),
        note=e.note,
    )


def block_out(art: Article, b: Block) -> schemas.BlockOut:
    return schemas.BlockOut(
        block_id=b.block_id,
        order=b.order,
        title=b.title,
        summary=b.summary,
        latex_body=b.latex_body,
        eq_ids=list(b.eq_ids),
        symbol_keys=list(b.symbol_keys),
        refs_eq=art.refs_eq_of(b.block_id),
        refs_sym=art.refs_sym_of(b.block_id),
    )


def article_out(art: Article) -> schemas.ArticleOut:
    return schemas.ArticleOut(
        title=art.title,
        preamble=art.preamble,
        next_block_num=art.next_block_num,
        next_eq_num=art.next_eq_num,
        symbols=[symbol_out(art, s) for s in art.symbols.values()],
        equations=[equation_out(e) for e in art.equations.values()],
        blocks=[block_out(art, b) for b in sorted(
            art.blocks.values(), key=lambda x: x.order
        )],
    )


def patch_result_out(result: PatchResult) -> schemas.PatchResultOut:
    print('*********************')
    print(result)
    return schemas.PatchResultOut(
        applied=result.applied,
        issues=[issue_out(i) for i in result.issues],
        article=article_out(result.article),
    )