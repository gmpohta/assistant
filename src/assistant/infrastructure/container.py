import sqlite3
from dataclasses import dataclass
from pathlib import Path

from assistant.application.article_service import ArticleService
from assistant.application.article_diff_service import ArticleDiffService
from assistant.config import Settings
from assistant.domain.ports import (
    ArticleParser,
    ArticleRenderer,
    ArticleRepository,
    ArticleValidator,
)

from assistant.infrastructure.db import init_schema
from assistant.infrastructure.latex_parser.parser import LatexArticleParser
from assistant.infrastructure.latex_parser.renderer import LatexArticleRenderer
from assistant.infrastructure.latex_parser.validator import LatexArticleValidator
from assistant.infrastructure.repositories import SqliteArticleRepository


@dataclass(frozen=True)
class Container:
    config: Settings
    conn: sqlite3.Connection
    article_repo: ArticleRepository
    parser: ArticleParser
    renderer: ArticleRenderer
    validator: ArticleValidator
    article_service: ArticleService
    article_diff_service: ArticleDiffService

    def close(self) -> None:
        try:
            self.conn.close()
        except Exception:
            pass

    def __enter__(self) -> "Container":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


def build_container(config: Settings) -> Container:
    db_path = Path(config.db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    init_schema(conn)

    article_repo: ArticleRepository = SqliteArticleRepository(conn)
    parser: ArticleParser = LatexArticleParser()
    renderer: ArticleRenderer = LatexArticleRenderer()
    validator: ArticleValidator = LatexArticleValidator()
    
    article_diff_service = ArticleDiffService()

    article_service = ArticleService(
        repo=article_repo,
        validator=validator,
    )

    return Container(
        config=config,
        conn=conn,
        article_repo=article_repo,
        parser=parser,
        renderer=renderer,
        validator=validator,
        article_service=article_service,
        article_diff_service=article_diff_service
    )
