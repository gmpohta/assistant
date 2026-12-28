import sqlite3

DDL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS article_meta (
    id             INTEGER PRIMARY KEY CHECK (id = 1),
    title          TEXT NOT NULL DEFAULT '',
    preamble       TEXT NOT NULL DEFAULT '',
    next_block_num INTEGER NOT NULL DEFAULT 1,
    next_eq_num    INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS symbols (
    key     TEXT PRIMARY KEY,
    meaning TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS symbol_tags (
    symbol_key TEXT NOT NULL REFERENCES symbols(key) ON DELETE CASCADE,
    tag        TEXT NOT NULL,
    PRIMARY KEY (symbol_key, tag)
);

CREATE TABLE IF NOT EXISTS symbol_forms (
    symbol_key   TEXT NOT NULL REFERENCES symbols(key) ON DELETE CASCADE,
    latex        TEXT NOT NULL,
    is_canonical INTEGER NOT NULL DEFAULT 0 CHECK (is_canonical IN (0, 1)),
    note         TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (symbol_key, latex)
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_symbol_forms_one_canonical
    ON symbol_forms(symbol_key) WHERE is_canonical = 1;
CREATE UNIQUE INDEX IF NOT EXISTS idx_symbol_forms_latex ON symbol_forms(latex);

CREATE TABLE IF NOT EXISTS blocks (
    block_id   TEXT PRIMARY KEY,
    order_idx  INTEGER NOT NULL,
    title      TEXT NOT NULL DEFAULT '',
    summary    TEXT NOT NULL DEFAULT '',
    latex_body TEXT NOT NULL DEFAULT ''
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_blocks_order ON blocks(order_idx);

CREATE TABLE IF NOT EXISTS equations (
    eq_id     TEXT PRIMARY KEY,
    latex     TEXT NOT NULL,
    block_id  TEXT NOT NULL REFERENCES blocks(block_id) ON DELETE CASCADE,
    order_idx INTEGER NOT NULL DEFAULT 0,
    note      TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_equations_block ON equations(block_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_equations_block_order ON equations(block_id, order_idx);

CREATE TABLE IF NOT EXISTS equation_tags (
    eq_id TEXT NOT NULL REFERENCES equations(eq_id) ON DELETE CASCADE,
    tag   TEXT NOT NULL,
    PRIMARY KEY (eq_id, tag)
);

CREATE TABLE IF NOT EXISTS equation_symbols (
    eq_id      TEXT NOT NULL REFERENCES equations(eq_id) ON DELETE CASCADE,
    symbol_key TEXT NOT NULL REFERENCES symbols(key) ON DELETE CASCADE,
    PRIMARY KEY (eq_id, symbol_key)
);
CREATE INDEX IF NOT EXISTS idx_equation_symbols_symbol ON equation_symbols(symbol_key);

CREATE TABLE IF NOT EXISTS eq_derived_from (
    eq_id        TEXT NOT NULL REFERENCES equations(eq_id) ON DELETE CASCADE,
    parent_eq_id TEXT NOT NULL REFERENCES equations(eq_id) ON DELETE CASCADE,
    PRIMARY KEY (eq_id, parent_eq_id),
    CHECK (eq_id <> parent_eq_id)
);
CREATE INDEX IF NOT EXISTS idx_eq_derived_parent ON eq_derived_from(parent_eq_id);

CREATE TABLE IF NOT EXISTS block_symbol (
    block_id   TEXT NOT NULL REFERENCES blocks(block_id) ON DELETE CASCADE,
    symbol_key TEXT NOT NULL REFERENCES symbols(key) ON DELETE CASCADE,
    PRIMARY KEY (block_id, symbol_key)
);
CREATE INDEX IF NOT EXISTS idx_block_symbol_symbol ON block_symbol(symbol_key);

CREATE VIEW IF NOT EXISTS v_symbol_used_in AS
SELECT symbol_key, block_id FROM block_symbol;

CREATE VIEW IF NOT EXISTS v_block_eq_ids AS
SELECT block_id, eq_id, order_idx FROM equations;

CREATE VIEW IF NOT EXISTS v_block_refs_eq AS
SELECT DISTINCT own.block_id AS block_id, child.eq_id AS eq_id
FROM equations own
JOIN eq_derived_from d ON d.parent_eq_id = own.eq_id
JOIN equations child   ON child.eq_id = d.eq_id
WHERE child.block_id <> own.block_id;

CREATE VIEW IF NOT EXISTS v_block_refs_sym AS
SELECT DISTINCT own.block_id AS block_id, es.symbol_key AS symbol_key
FROM equations own
JOIN eq_derived_from d ON d.parent_eq_id = own.eq_id
JOIN equations child   ON child.eq_id = d.eq_id
JOIN equation_symbols es ON es.eq_id = child.eq_id
WHERE child.block_id <> own.block_id
  AND NOT EXISTS (
      SELECT 1 FROM block_symbol bs
      WHERE bs.block_id = own.block_id AND bs.symbol_key = es.symbol_key
  );
"""


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(DDL)
    conn.commit()
