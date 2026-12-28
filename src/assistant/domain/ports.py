from typing import Protocol, runtime_checkable
from .models.article import Article
from .dto.article_dto import ValidationIssue


@runtime_checkable
class ArticleRepository(Protocol):
    def load(self) -> Article: ...
    def save(self, article: Article) -> None: ...


@runtime_checkable
class ArticleParser(Protocol):
    def parse_article(self, tex: str) -> Article: ...


@runtime_checkable
class ArticleRenderer(Protocol):
    def render_article(self, article: Article) -> str: ...


@runtime_checkable
class ArticleValidator(Protocol):
    def validate(self, article: Article) -> list[ValidationIssue]: ...