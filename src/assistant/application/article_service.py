from __future__ import annotations
from dataclasses import dataclass, asdict

from assistant.domain.ports import (
    ArticleRepository,
    ArticleParser,
    ArticleValidator,
    ArticleRenderer
)

from assistant.domain.models.article import Article
from assistant.domain.dto.article_dto import ValidationIssue


@dataclass
class ImportResult:
    article: Article
    issues: list[ValidationIssue]
    saved: bool


@dataclass
class FixResult:
    article: Article
    applied: list[ValidationIssue]
    remaining: list[ValidationIssue]


class ArticleService:
    def __init__(self, repo: ArticleRepository, parser: ArticleParser,
                 validator: ArticleValidator, renderer: ArticleRenderer):
        self.repo = repo
        self.parser = parser
        self.validator = validator
        self.renderer = renderer

    # ---------- чтение ----------
    def get_article(self) -> Article:
        return self.repo.load()

    def get_tex(self) -> str:
        return self.renderer.render(self.get_article())

    def validate_current(self) -> list[ValidationIssue]:
        return self.validator.validate(self.get_article())

    # ---------- импорт из .tex ----------
    def import_tex(self, tex: str) -> ImportResult:
        parsed = self.parser.parse(tex)          # может бросить ValueError на вложенности
        current = self.repo.load()

        # мерж метаданных: сохраняем symbols/equations/мета из БД,
        # если в .tex их нет (парсер не умеет читать таблицу символов)
        merged = self._merge(parsed, current)
        issues = self.validator.validate(merged)

        hard = [i for i in issues if i.severity == "error"]
        if not hard:
            self.repo.save(merged)
            return ImportResult(merged, issues, saved=True)
        # не сохраняем, если есть ошибки — UI покажет их и предложит «Починить»
        return ImportResult(merged, issues, saved=False)

    def _merge(self, parsed: Article, current: Article) -> Article:
        art = Article(
            title=parsed.title or current.title,
            preamble=parsed.preamble or current.preamble,
            next_block_num=max(parsed.next_block_num, current.next_block_num),
            next_eq_num=max(parsed.next_eq_num, current.next_eq_num),
            symbols=dict(current.symbols),
            equations=dict(current.equations),
            blocks={},
        )
        # блоки и уравнения — из .tex; символы — из БД (парсер их не видит)
        for bid, b in parsed.blocks.items():
            art.blocks[bid] = b
        for eq_id, eq in parsed.equations.items():
            art.equations[eq_id] = eq
        # used_in пересобираем из block.symbol_keys
        for s in art.symbols.values():
            s.used_in = []
        for b in art.blocks.values():
            for k in b.symbol_keys:
                if k in art.symbols and b.block_id not in art.symbols[k].used_in:
                    art.symbols[k].used_in.append(b.block_id)
        return art


    # ---------- точечные операции для UI ----------
    def update_block(self, block_id: str, **fields) -> list[ValidationIssue]:
        art = self.repo.load()
        b = art.blocks[block_id]
        for k, v in fields.items():
            setattr(b, k, v)
        issues = self.validator.validate(art)
        if not [i for i in issues if i.severity == "error"]:
            self.repo.save(art)
        return issues