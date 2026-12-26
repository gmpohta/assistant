from assistant.domain.models.article import Article, Block, Equation, Symbol
from assistant.domain.dto.article_dto import ValidationIssue
from assistant.api.schemas import (
    SymbolOut, SymbolFormOut, EquationOut, BlockOut, ArticleOut,
    ValidationIssueOut,
)


def sym_to_out(s: Symbol) -> SymbolOut:
    return SymbolOut(
        key=s.key,
        forms=[SymbolFormOut.model_validate(f) for f in s.forms],
        tags=list(s.tags),
        meaning=s.meaning,
        used_in=list(s.used_in),
    )


def eq_to_out(e: Equation) -> EquationOut:
    return EquationOut(
        eq_id=e.eq_id,
        latex=e.latex,
        block_id=e.block_id,
        symbols=list(e.symbols),
        derived_from=list(e.derived_from),
        tags=list(e.tags),
        note=e.note,
    )


def blk_to_out(b: Block) -> BlockOut:
    return BlockOut(
        block_id=b.block_id,
        order=b.order,
        title=b.title,
        summary=b.summary,
        latex_body=b.latex_body,
        eq_ids=list(b.eq_ids),
        symbol_keys=list(b.symbol_keys),
        refs_eq=list(b.refs_eq),
        refs_sym=list(b.refs_sym),
    )


def article_to_out(a: Article) -> ArticleOut:
    return ArticleOut(
        title=a.title,
        preamble=a.preamble,
        next_block_num=a.next_block_num,
        next_eq_num=a.next_eq_num,
        symbols={k: sym_to_out(v) for k, v in a.symbols.items()},
        equations={k: eq_to_out(v) for k, v in a.equations.items()},
        blocks={k: blk_to_out(v) for k, v in a.blocks.items()},
    )


def issues_to_out(issues: list[ValidationIssue]) -> list[ValidationIssueOut]:
    return [ValidationIssueOut.model_validate(i) for i in issues]