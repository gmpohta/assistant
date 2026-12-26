from __future__ import annotations
import json, sqlite3

from assistant.domain.models.article import Article, Symbol, Equation, Block, SymbolForm


def _j(seq) -> str:
    return json.dumps(list(seq), ensure_ascii=False)


def _pj(s: str | None) -> list:
    if not s:
        return []
    try:
        v = json.loads(s)
        return v if isinstance(v, list) else []
    except Exception:
        return []


class SqliteArticleRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.conn.execute("PRAGMA foreign_keys = ON")


    def load(self) -> Article:
        c = self.conn.cursor()

        meta = c.execute("SELECT * FROM article_meta WHERE id = 1").fetchone()
        art = Article(
            title=meta["title"] if meta else "",
            preamble=meta["preamble"] if meta else Article().preamble,
            next_block_num=meta["next_block_num"] if meta else 1,
            next_eq_num=meta["next_eq_num"] if meta else 1,
        )

        for row in c.execute("SELECT * FROM blocks ORDER BY order_idx, block_id"):
            b = Block(
                block_id=row["block_id"],
                order=row["order_idx"],
                title=row["title"] or "",
                summary=row["summary"] or "",
                latex_body=row["latex_body"] or "",
            )
            art.blocks[b.block_id] = b

        for row in c.execute("SELECT * FROM equations ORDER BY block_id, order_idx, eq_id"):
            eq = Equation(
                eq_id=row["eq_id"],
                latex=row["latex"],
                block_id=row["block_id"],
                symbols=_pj(row["symbols"]),
                derived_from=_pj(row["derived_from"]),
                tags=_pj(row["tags"]),
                note=row["note"] or "",
                order_idx=row["order_idx"],
            )
            art.equations[eq.eq_id] = eq

        forms_by_sym: dict[str, list[SymbolForm]] = {}
        for r in c.execute("SELECT symbol_key, latex, is_canonical, note FROM symbol_forms"):
            forms_by_sym.setdefault(r["symbol_key"], []).append(
                SymbolForm(latex=r["latex"], is_canonical=r["is_canonical"], note=r["note"])
            )
        for row in c.execute("SELECT * FROM symbols"):
            sym = Symbol(
                key=row["key"], tags=_pj(row["tags"]), meaning=row["meaning"] or "",
                forms=forms_by_sym.get(row["key"], []),
            )
            art.symbols[sym.key] = sym

        # связи
        for r in c.execute("SELECT block_id, eq_id FROM block_eq ORDER BY block_id, order_idx"):
            if r["block_id"] in art.blocks and r["eq_id"] in art.equations:
                art.blocks[r["block_id"]].eq_ids.append(r["eq_id"])

        for r in c.execute("SELECT block_id, symbol_key FROM block_symbol"):
            if r["block_id"] in art.blocks and r["symbol_key"] in art.symbols:
                art.blocks[r["block_id"]].symbol_keys.append(r["symbol_key"])

        for r in c.execute("SELECT block_id, eq_id FROM block_ref_eq"):
            if r["block_id"] in art.blocks and r["eq_id"] in art.equations:
                art.blocks[r["block_id"]].refs_eq.append(r["eq_id"])

        for r in c.execute("SELECT block_id, symbol_key FROM block_ref_sym"):
            if r["block_id"] in art.blocks and r["symbol_key"] in art.symbols:
                art.blocks[r["block_id"]].refs_sym.append(r["symbol_key"])

        for r in c.execute("SELECT symbol_key, block_id FROM symbol_used_in"):
            if r["symbol_key"] in art.symbols and r["block_id"] in art.blocks:
                art.symbols[r["symbol_key"]].used_in.append(r["block_id"])

        return art


    def save(self, article: Article) -> None:
        c = self.conn.cursor()
        try:
            c.execute("BEGIN")
            # мета
            c.execute(
                "INSERT INTO article_meta(id, title, preamble, next_block_num, next_eq_num) "
                "VALUES (1, ?, ?, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET title=excluded.title, preamble=excluded.preamble, "
                "next_block_num=excluded.next_block_num, next_eq_num=excluded.next_eq_num",
                (article.title, article.preamble, article.next_block_num, article.next_eq_num),
            )

            # блоки: сначала upsert, потом удалить лишние
            keep_blocks = list(article.blocks.keys())
            for b in article.blocks.values():
                c.execute(
                    "INSERT INTO blocks(block_id, title, order_idx, summary, latex_body) "
                    "VALUES (?, ?, ?, ?, ?) "
                    "ON CONFLICT(block_id) DO UPDATE SET title=excluded.title, order_idx=excluded.order_idx, "
                    "summary=excluded.summary, latex_body=excluded.latex_body",
                    (b.block_id, b.title, b.order, b.summary, b.latex_body),
                )
            if keep_blocks:
                q = ",".join("?" * len(keep_blocks))
                c.execute(f"DELETE FROM blocks WHERE block_id NOT IN ({q})", keep_blocks)
            else:
                c.execute("DELETE FROM blocks")

            # символы
            keep_syms = list(article.symbols.keys())
            for s in article.symbols.values():
                c.execute(
                    "INSERT INTO symbols(key, tags, meaning) "
                    "VALUES (?, ?, ?) "
                    "ON CONFLICT(key) DO UPDATE SET tags=excluded.tags, meaning=excluded.meaning",
                    (s.key, _j(s.tags), s.meaning),
                )
                c.execute("DELETE FROM symbol_forms WHERE symbol_key = ?", (s.key,))
                for f in s.forms:
                    c.execute(
                        "INSERT INTO symbol_forms(symbol_key, latex, is_canonical, note) VALUES (?,?,?,?)",
                        (s.key, f.latex, f.is_canonical, f.note),
                    )
            if keep_syms:
                q = ",".join("?" * len(keep_syms))
                c.execute(f"DELETE FROM symbols WHERE key NOT IN ({q})", keep_syms)
            else:
                c.execute("DELETE FROM symbols")

            # уравнения
            keep_eqs = list(article.equations.keys())
            for e in article.equations.values():
                c.execute(
                    "INSERT INTO equations(eq_id, latex, block_id, symbols, derived_from, tags, note, order_idx) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT(eq_id) DO UPDATE SET latex=excluded.latex, block_id=excluded.block_id, "
                    "symbols=excluded.symbols, derived_from=excluded.derived_from, "
                    "tags=excluded.tags, note=excluded.note, order_idx=excluded.order_idx",
                    (e.eq_id, e.latex, e.block_id, _j(e.symbols),
                     _j(e.derived_from), _j(e.tags), e.note, e.order_idx),
                )
            if keep_eqs:
                q = ",".join("?" * len(keep_eqs))
                c.execute(f"DELETE FROM equations WHERE eq_id NOT IN ({q})", keep_eqs)
            else:
                c.execute("DELETE FROM equations")

            # join-таблицы: полная перезапись
            for t in ("block_eq", "block_symbol", "block_ref_eq", "block_ref_sym", "symbol_used_in"):
                c.execute(f"DELETE FROM {t}")

            for b in article.blocks.values():
                for i, eq_id in enumerate(b.eq_ids):
                    c.execute("INSERT OR IGNORE INTO block_eq(block_id, eq_id, order_idx) VALUES (?,?,?)",
                              (b.block_id, eq_id, i))
                for k in b.symbol_keys:
                    c.execute("INSERT OR IGNORE INTO block_symbol(block_id, symbol_key) VALUES (?,?)",
                              (b.block_id, k))
                for k in b.refs_eq:
                    c.execute("INSERT OR IGNORE INTO block_ref_eq(block_id, eq_id) VALUES (?,?)",
                              (b.block_id, k))
                for k in b.refs_sym:
                    c.execute("INSERT OR IGNORE INTO block_ref_sym(block_id, symbol_key) VALUES (?,?)",
                              (b.block_id, k))

            for s in article.symbols.values():
                for bid in s.used_in:
                    c.execute("INSERT OR IGNORE INTO symbol_used_in(symbol_key, block_id) VALUES (?,?)",
                              (s.key, bid))

            c.execute("COMMIT")
        except Exception:
            c.execute("ROLLBACK")
            raise