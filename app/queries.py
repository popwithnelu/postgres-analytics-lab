"""Analytics queries: joins, aggregation, window functions, and vector search."""

from __future__ import annotations

import math
import sqlite3


def revenue_by_category(conn: sqlite3.Connection) -> list[dict]:
    """Total revenue per product category (join orders -> products), highest first."""
    rows = conn.execute(
        """
        SELECT p.category AS category,
               ROUND(SUM(o.quantity * p.price), 2) AS revenue,
               SUM(o.quantity) AS units
        FROM orders o
        JOIN products p ON p.id = o.product_id
        GROUP BY p.category
        ORDER BY revenue DESC
        """
    ).fetchall()
    return [dict(r) for r in rows]


def top_customers(conn: sqlite3.Connection, limit: int = 3) -> list[dict]:
    """Customers ranked by total spend; limit must be >= 1."""
    if limit < 1:
        raise ValueError("limit must be >= 1")
    rows = conn.execute(
        """
        SELECT c.name AS customer, ROUND(SUM(o.quantity * p.price), 2) AS spend,
               COUNT(*) AS orders_count
        FROM orders o
        JOIN customers c ON c.id = o.customer_id
        JOIN products p ON p.id = o.product_id
        GROUP BY c.id, c.name
        ORDER BY spend DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [dict(r) for r in rows]


def monthly_revenue(conn: sqlite3.Connection) -> list[dict]:
    """Revenue grouped by month (YYYY-MM), chronological."""
    rows = conn.execute(
        """
        SELECT substr(o.ordered_on, 1, 7) AS month,
               ROUND(SUM(o.quantity * p.price), 2) AS revenue
        FROM orders o
        JOIN products p ON p.id = o.product_id
        GROUP BY month
        ORDER BY month
        """
    ).fetchall()
    return [dict(r) for r in rows]


def monthly_revenue_growth(conn: sqlite3.Connection) -> list[dict]:
    """Monthly revenue with month-over-month change (LAG window function).

    A common table expression first reduces orders to one row per month,
    then LAG reaches back to the previous month so each row can report
    the absolute change and percentage growth. The first month has no
    predecessor, so its change fields are None.
    """
    rows = conn.execute(
        """
        WITH monthly AS (
            SELECT substr(o.ordered_on, 1, 7) AS month,
                   SUM(o.quantity * p.price) AS revenue
            FROM orders o
            JOIN products p ON p.id = o.product_id
            GROUP BY month
        )
        SELECT month,
               ROUND(revenue, 2) AS revenue,
               ROUND(revenue - LAG(revenue) OVER (ORDER BY month), 2)
                   AS change,
               ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
                     / LAG(revenue) OVER (ORDER BY month), 2)
                   AS growth_pct
        FROM monthly
        ORDER BY month
        """
    ).fetchall()
    return [dict(r) for r in rows]


def running_revenue(conn: sqlite3.Connection) -> list[dict]:
    """Per-order revenue with a running total (window function)."""
    rows = conn.execute(
        """
        SELECT o.id AS order_id, o.ordered_on,
               ROUND(o.quantity * p.price, 2) AS revenue,
               ROUND(SUM(o.quantity * p.price) OVER (
                   ORDER BY o.ordered_on, o.id
                   ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW), 2) AS running_total
        FROM orders o
        JOIN products p ON p.id = o.product_id
        ORDER BY o.ordered_on, o.id
        """
    ).fetchall()
    return [dict(r) for r in rows]


def customers_without_orders(conn: sqlite3.Connection) -> list[str]:
    """LEFT JOIN anti-pattern: customers who have never ordered."""
    rows = conn.execute(
        """
        SELECT c.name FROM customers c
        LEFT JOIN orders o ON o.customer_id = c.id
        WHERE o.id IS NULL
        ORDER BY c.name
        """
    ).fetchall()
    return [r["name"] for r in rows]


def _parse_vector(text: str) -> list[float]:
    return [float(x) for x in text.split(",") if x.strip()]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if len(a) != len(b):
        raise ValueError("vectors must have the same dimension")
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


def similar_documents(conn: sqlite3.Connection, query: list[float],
                      limit: int = 2) -> list[dict]:
    """Nearest documents by cosine similarity — the idea behind pgvector search.

    On PostgreSQL with pgvector this is one ORDER BY embedding <=> query
    query; here the same ranking is computed over the stored vectors.
    """
    if limit < 1:
        raise ValueError("limit must be >= 1")
    scored = []
    for row in conn.execute("SELECT id, title, embedding FROM documents"):
        score = cosine_similarity(query, _parse_vector(row["embedding"]))
        scored.append({"id": row["id"], "title": row["title"],
                       "similarity": round(score, 4)})
    scored.sort(key=lambda d: (-d["similarity"], d["id"]))
    return scored[:limit]
