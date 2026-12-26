import sqlite3

DDL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS article_meta (
    id            INTEGER PRIMARY KEY CHECK (id = 1),
    title         TEXT NOT NULL DEFAULT '',
    preamble      TEXT NOT NULL DEFAULT '',
    next_block_num INTEGER NOT NULL DEFAULT 1,
    next_eq_num    INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS symbols (
    key         TEXT PRIMARY KEY,
    tags        TEXT NOT NULL DEFAULT '[]',
    meaning     TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS symbol_forms (
    symbol_key   TEXT NOT NULL REFERENCES symbols(key) ON DELETE CASCADE,
    latex        TEXT NOT NULL,
    is_canonical INTEGER NOT NULL DEFAULT 0,
    note         TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (symbol_key, latex)
);

CREATE TABLE IF NOT EXISTS symbol_used_in (
    symbol_key TEXT NOT NULL REFERENCES symbols(key) ON DELETE CASCADE,
    block_id   TEXT NOT NULL REFERENCES blocks(block_id) ON DELETE CASCADE,
    PRIMARY KEY (symbol_key, block_id)
);

CREATE TABLE IF NOT EXISTS equations (
    eq_id        TEXT PRIMARY KEY,
    latex        TEXT NOT NULL,
    block_id     TEXT NOT NULL REFERENCES blocks(block_id) ON DELETE CASCADE,
    symbols      TEXT NOT NULL DEFAULT '[]',  -- JSON list[str]
    derived_from TEXT NOT NULL DEFAULT '[]',  -- JSON list[str]
    tags         TEXT NOT NULL DEFAULT '[]',  -- JSON list[str]
    note         TEXT NOT NULL DEFAULT '',
    order_idx    INTEGER NOT NULL DEFAULT 0   -- позиция уравнения внутри блока
);

CREATE TABLE IF NOT EXISTS blocks (
    block_id    TEXT PRIMARY KEY,
    title       TEXT NOT NULL DEFAULT '',
    order_idx   INTEGER NOT NULL,
    summary     TEXT NOT NULL DEFAULT '',
    latex_body  TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS block_eq (
    block_id TEXT NOT NULL REFERENCES blocks(block_id) ON DELETE CASCADE,
    eq_id    TEXT NOT NULL REFERENCES equations(eq_id) ON DELETE CASCADE,
    order_idx INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (block_id, eq_id)
);

CREATE TABLE IF NOT EXISTS block_symbol (
    block_id   TEXT NOT NULL REFERENCES blocks(block_id) ON DELETE CASCADE,
    symbol_key TEXT NOT NULL REFERENCES symbols(key) ON DELETE CASCADE,
    PRIMARY KEY (block_id, symbol_key)
);

CREATE TABLE IF NOT EXISTS block_ref_eq (
    block_id TEXT NOT NULL REFERENCES blocks(block_id) ON DELETE CASCADE,
    eq_id    TEXT NOT NULL REFERENCES equations(eq_id) ON DELETE CASCADE,
    PRIMARY KEY (block_id, eq_id)
);

CREATE TABLE IF NOT EXISTS block_ref_sym (
    block_id   TEXT NOT NULL REFERENCES blocks(block_id) ON DELETE CASCADE,
    symbol_key TEXT NOT NULL REFERENCES symbols(key) ON DELETE CASCADE,
    PRIMARY KEY (block_id, symbol_key)
);

CREATE INDEX IF NOT EXISTS idx_eq_block    ON equations(block_id);
CREATE INDEX IF NOT EXISTS idx_block_order ON blocks(order_idx);
CREATE UNIQUE INDEX IF NOT EXISTS idx_symbol_forms_latex ON symbol_forms(latex);
CREATE UNIQUE INDEX IF NOT EXISTS idx_symbol_forms_one_canonical ON symbol_forms(symbol_key) WHERE is_canonical = 1;
"""


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(DDL)
    conn.commit()
