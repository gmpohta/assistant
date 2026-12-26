from typing import Protocol, runtime_checkable
from .models.article import Article
from .dto.article_dto import ValidationIssue


@runtime_checkable
class ArticleRepository(Protocol):
    def load(self) -> Article: ...
    def save(self, article: Article) -> None: ...


class ArticleParser(Protocol):
    def parse(self, tex: str) -> Article: ...


class ArticleRenderer(Protocol):
    def render(self, article: Article) -> str: ...


class ArticleValidator(Protocol):
    def validate(self, article: Article) -> list[ValidationIssue]: ...