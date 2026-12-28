from __future__ import annotations
import sqlite3
from contextlib import contextmanager
from typing import Iterator

from assistant.domain.models.article import Article, Symbol, Equation, Block, SymbolForm


class SqliteArticleRepository:
    """Реализация ArticleRepository поверх SQLite.

    save() — полная перезапись статьи в одной транзакции.
    load() — сборка Article из таблиц; производные used_in/refs_* не читаются
             (они вычисляются в Article).
    """

    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")

    # ------------------------------------------------------------------
    # load
    # ------------------------------------------------------------------

    def load(self) -> Article:
        with self._tx(readonly=True):
            meta = self._load_meta()
            symbols = self._load_symbols()
            blocks = self._load_blocks()
            equations = self._load_equations()

        # привязка уравнений к блокам (block.eq_ids)
        for eq in equations.values():
            b = blocks.get(eq.block_id)
            if b is not None and eq.eq_id not in b.eq_ids:
                b.eq_ids.append(eq.eq_id)

        # block.symbol_keys из block_symbol
        self._attach_block_symbols(blocks)

        return Article(
            title=meta["title"],
            preamble=meta["preamble"],
            symbols=symbols,
            equations=equations,
            blocks=blocks,
            next_block_num=meta["next_block_num"],
            next_eq_num=meta["next_eq_num"],
        )

    def _load_meta(self) -> dict:
        row = self._conn.execute(
            "SELECT title, preamble, next_block_num, next_eq_num "
            "FROM article_meta WHERE id = 1"
        ).fetchone()
        if row is None:
            # схема допускает отсутствие строки — отдаём дефолты
            return {
                "title": "",
                "preamble": r"\documentclass{article}\usepackage{amsmath,amssymb}",
                "next_block_num": 1,
                "next_eq_num": 1,
            }
        return dict(row)

    def _load_symbols(self) -> dict[str, Symbol]:
        symbols: dict[str, Symbol] = {}

        for row in self._conn.execute("SELECT key, meaning FROM symbols"):
            symbols[row["key"]] = Symbol(
                key=row["key"],
                forms=[],
                tags=[],
                meaning=row["meaning"],
            )

        for row in self._conn.execute(
            "SELECT symbol_key, latex, is_canonical, note "
            "FROM symbol_forms ORDER BY symbol_key, is_canonical DESC, latex"
        ):
            sym = symbols.get(row["symbol_key"])
            if sym is None:
                continue
            sym.forms.append(SymbolForm(
                latex=row["latex"],
                is_canonical=bool(row["is_canonical"]),
                note=row["note"],
            ))

        for row in self._conn.execute(
            "SELECT symbol_key, tag FROM symbol_tags ORDER BY symbol_key, tag"
        ):
            sym = symbols.get(row["symbol_key"])
            if sym is not None:
                sym.tags.append(row["tag"])

        return symbols

    def _load_blocks(self) -> dict[str, Block]:
        blocks: dict[str, Block] = {}
        for row in self._conn.execute(
            "SELECT block_id, order_idx, title, summary, latex_body "
            "FROM blocks ORDER BY order_idx"
        ):
            blocks[row["block_id"]] = Block(
                block_id=row["block_id"],
                order=row["order_idx"],
                title=row["title"],
                summary=row["summary"],
                latex_body=row["latex_body"],
                eq_ids=[],
                symbol_keys=[],
            )
        return blocks

    def _load_equations(self) -> dict[str, Equation]:
        equations: dict[str, Equation] = {}

        for row in self._conn.execute(
            "SELECT eq_id, latex, block_id, note "
            "FROM equations ORDER BY block_id, order_idx"
        ):
            equations[row["eq_id"]] = Equation(
                eq_id=row["eq_id"],
                latex=row["latex"],
                block_id=row["block_id"],
                symbols=[],
                derived_from=[],
                tags=[],
                note=row["note"],
            )

        for row in self._conn.execute(
            "SELECT eq_id, symbol_key FROM equation_symbols "
            "ORDER BY eq_id, symbol_key"
        ):
            eq = equations.get(row["eq_id"])
            if eq is not None:
                eq.symbols.append(row["symbol_key"])

        for row in self._conn.execute(
            "SELECT eq_id, parent_eq_id FROM eq_derived_from "
            "ORDER BY eq_id, parent_eq_id"
        ):
            eq = equations.get(row["eq_id"])
            if eq is not None:
                eq.derived_from.append(row["parent_eq_id"])

        for row in self._conn.execute(
            "SELECT eq_id, tag FROM equation_tags ORDER BY eq_id, tag"
        ):
            eq = equations.get(row["eq_id"])
            if eq is not None:
                eq.tags.append(row["tag"])

        return equations

    def _attach_block_symbols(self, blocks: dict[str, Block]) -> None:
        for row in self._conn.execute(
            "SELECT block_id, symbol_key FROM block_symbol "
            "ORDER BY block_id, symbol_key"
        ):
            b = blocks.get(row["block_id"])
            if b is not None:
                b.symbol_keys.append(row["symbol_key"])

    # ------------------------------------------------------------------
    # save
    # ------------------------------------------------------------------

    def save(self, article: Article) -> None:
        """Полная перезапись статьи в одной транзакции.

        Порядок удаления — от зависимых к независимым (или полагаемся на
        ON DELETE CASCADE). Порядок вставки — от независимых к зависимым:
          article_meta → symbols/forms/tags → blocks → equations →
          equation_symbols/tags/derived_from → block_symbol
        """
        with self._tx():
            self._clear_all()
            self._save_meta(article)
            self._save_symbols(article)
            self._save_blocks(article)
            self._save_equations(article)
            self._save_block_symbols(article)

    def _clear_all(self) -> None:
        # CASCADE удалит зависимые таблицы; явно чистим только «корни».
        self._conn.execute("DELETE FROM block_symbol")
        self._conn.execute("DELETE FROM equation_symbols")
        self._conn.execute("DELETE FROM equation_tags")
        self._conn.execute("DELETE FROM eq_derived_from")
        self._conn.execute("DELETE FROM equations")
        self._conn.execute("DELETE FROM blocks")
        self._conn.execute("DELETE FROM symbol_forms")
        self._conn.execute("DELETE FROM symbol_tags")
        self._conn.execute("DELETE FROM symbols")
        self._conn.execute("DELETE FROM article_meta")

    def _save_meta(self, article: Article) -> None:
        self._conn.execute(
            "INSERT INTO article_meta (id, title, preamble, "
            "next_block_num, next_eq_num) VALUES (1, ?, ?, ?, ?)",
            (article.title, article.preamble,
             article.next_block_num, article.next_eq_num),
        )

    def _save_symbols(self, article: Article) -> None:
        for sym in article.symbols.values():
            self._conn.execute(
                "INSERT INTO symbols (key, meaning) VALUES (?, ?)",
                (sym.key, sym.meaning),
            )
            for tag in sym.tags:
                self._conn.execute(
                    "INSERT OR IGNORE INTO symbol_tags (symbol_key, tag) "
                    "VALUES (?, ?)",
                    (sym.key, tag),
                )
            for form in sym.forms:
                self._conn.execute(
                    "INSERT INTO symbol_forms "
                    "(symbol_key, latex, is_canonical, note) "
                    "VALUES (?, ?, ?, ?)",
                    (sym.key, form.latex, int(form.is_canonical), form.note),
                )

    def _save_blocks(self, article: Article) -> None:
        for b in sorted(article.blocks.values(), key=lambda x: x.order):
            self._conn.execute(
                "INSERT INTO blocks "
                "(block_id, order_idx, title, summary, latex_body) "
                "VALUES (?, ?, ?, ?, ?)",
                (b.block_id, b.order, b.title, b.summary, b.latex_body),
            )

    def _save_equations(self, article: Article) -> None:
        # порядок внутри блока: по позиции в block.eq_ids, если она есть,
        # иначе по порядку в article.equations
        eq_order = self._compute_eq_order(article)

        for eq in article.equations.values():
            block_id = eq.block_id
            if block_id not in article.blocks:
                # уравнение-сирота: схема требует FK на blocks.
                # Такое состояние валидатор ловит как E_EQ_WRONG_BLOCK,
                # но save не должен падать — пропускаем.
                continue
            self._conn.execute(
                "INSERT INTO equations "
                "(eq_id, latex, block_id, order_idx, note) "
                "VALUES (?, ?, ?, ?, ?)",
                (eq.eq_id, eq.latex, block_id,
                 eq_order.get(eq.eq_id, 0), eq.note),
            )
            for tag in eq.tags:
                self._conn.execute(
                    "INSERT OR IGNORE INTO equation_tags (eq_id, tag) "
                    "VALUES (?, ?)",
                    (eq.eq_id, tag),
                )
            for sym_key in eq.symbols:
                if sym_key in article.symbols:
                    self._conn.execute(
                        "INSERT OR IGNORE INTO equation_symbols "
                        "(eq_id, symbol_key) VALUES (?, ?)",
                        (eq.eq_id, sym_key),
                    )

        # derived_from — после того как все уравнения вставлены
        for eq in article.equations.values():
            if eq.eq_id not in article.equations:
                continue
            for parent in eq.derived_from:
                if parent in article.equations and parent != eq.eq_id:
                    self._conn.execute(
                        "INSERT OR IGNORE INTO eq_derived_from "
                        "(eq_id, parent_eq_id) VALUES (?, ?)",
                        (eq.eq_id, parent),
                    )

    def _save_block_symbols(self, article: Article) -> None:
        for b in article.blocks.values():
            for sym_key in b.symbol_keys:
                if sym_key in article.symbols:
                    self._conn.execute(
                        "INSERT OR IGNORE INTO block_symbol "
                        "(block_id, symbol_key) VALUES (?, ?)",
                        (b.block_id, sym_key),
                    )

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _compute_eq_order(article: Article) -> dict[str, int]:
        """Позиция уравнения внутри блока: индекс в block.eq_ids.
        Уравнения, не попавшие в eq_ids, получают позицию после остальных.
        """
        order: dict[str, int] = {}
        for b in article.blocks.values():
            for idx, eq_id in enumerate(b.eq_ids):
                if eq_id in article.equations:
                    order[eq_id] = idx
        # добиваем уравнения, у которых нет явной позиции
        tail = max(order.values(), default=-1) + 1
        for eq_id in article.equations:
            if eq_id not in order:
                order[eq_id] = tail
                tail += 1
        return order

    @contextmanager
    def _tx(self, readonly: bool = False) -> Iterator[None]:
        if readonly:
            yield
            return
        try:
            yield
            self._conn.commit()
        except Exception:
            self._conn.rollback()
            raise