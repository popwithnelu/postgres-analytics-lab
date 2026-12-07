"""Database setup: schema creation and deterministic seed data.

The SQL in sql/schema.sql is standard SQL that runs on PostgreSQL.
For local, offline development and tests this module executes the same
schema and queries against SQLite (Python standard library), which
supports the joins, aggregations, and window functions used here.
"""

from __future__ import annotations

import os
import sqlite3

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "..", "sql", "schema.sql")

CUSTOMERS = [
    (1, "Asha Rao", "US", "2025-01-15"),
    (2, "Ben Carter", "US", "2025-02-02"),
    (3, "Chen Wei", "CA", "2025-03-10"),
    (4, "Dana Silva", "BR", "2025-04-01"),
]

PRODUCTS = [
    (1, "Notebook", "stationery", 12.50),
    (2, "Keyboard", "electronics", 79.00),
    (3, "Mouse", "electronics", 39.50),
    (4, "Mug", "kitchen", 15.00),
]

# (id, customer_id, product_id, quantity, ordered_on)
ORDERS = [
    (1, 1, 2, 1, "2026-01-05"),
    (2, 1, 3, 2, "2026-01-20"),
    (3, 2, 2, 1, "2026-02-03"),
    (4, 3, 1, 5, "2026-02-11"),
    (5, 3, 4, 2, "2026-03-02"),
    (6, 4, 3, 1, "2026-03-09"),
    (7, 2, 4, 3, "2026-03-15"),
]

# Tiny 3-dim embeddings, stored as comma-separated text the way a simple
# pgvector demo stores vectors before casting; similarity is computed in SQL/Python.
DOCUMENTS = [
    (1, "FastAPI auth guide", "0.9,0.1,0.0"),
    (2, "Postgres indexing notes", "0.1,0.9,0.0"),
    (3, "JWT token walkthrough", "0.8,0.2,0.1"),
]


def connect(path: str = ":memory:") -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_schema(conn: sqlite3.Connection) -> None:
    with open(SCHEMA_PATH, encoding="utf-8") as fh:
        conn.executescript(fh.read())


def seed(conn: sqlite3.Connection) -> None:
    conn.executemany("INSERT INTO customers VALUES (?,?,?,?)", CUSTOMERS)
    conn.executemany("INSERT INTO products VALUES (?,?,?,?)", PRODUCTS)
    conn.executemany("INSERT INTO orders VALUES (?,?,?,?,?)", ORDERS)
    conn.executemany("INSERT INTO documents VALUES (?,?,?)", DOCUMENTS)
    conn.commit()


def build(path: str = ":memory:") -> sqlite3.Connection:
    conn = connect(path)
    create_schema(conn)
    seed(conn)
    return conn
