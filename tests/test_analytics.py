import pytest

from app import queries
from app.db import build


@pytest.fixture()
def conn():
    c = build()
    yield c
    c.close()


def test_revenue_by_category(conn):
    rows = queries.revenue_by_category(conn)
    by_cat = {r["category"]: r for r in rows}
    # electronics: 79 + 2*39.50 + 79 + 39.50 = 276.50 ; stationery 5*12.50=62.50 ; kitchen 2*15+3*15=75
    assert by_cat["electronics"]["revenue"] == 276.50
    assert by_cat["stationery"]["revenue"] == 62.50
    assert by_cat["kitchen"]["revenue"] == 75.00
    assert rows[0]["category"] == "electronics"


def test_top_customers_and_limit_validation(conn):
    top = queries.top_customers(conn, limit=1)
    assert top[0]["customer"] == "Asha Rao"
    assert top[0]["spend"] == 158.00
    with pytest.raises(ValueError):
        queries.top_customers(conn, limit=0)


def test_monthly_revenue(conn):
    rows = queries.monthly_revenue(conn)
    assert [r["month"] for r in rows] == ["2026-01", "2026-02", "2026-03"]
    assert rows[0]["revenue"] == 158.00


def test_monthly_revenue_growth(conn):
    rows = queries.monthly_revenue_growth(conn)
    assert [r["month"] for r in rows] == ["2026-01", "2026-02", "2026-03"]
    # First month has no predecessor.
    assert rows[0]["revenue"] == 158.00
    assert rows[0]["change"] is None
    assert rows[0]["growth_pct"] is None
    # Feb 141.50 vs Jan 158.00; Mar 114.50 vs Feb 141.50.
    assert rows[1]["change"] == -16.50
    assert rows[1]["growth_pct"] == -10.44
    assert rows[2]["revenue"] == 114.50
    assert rows[2]["change"] == -27.00
    assert rows[2]["growth_pct"] == -19.08


def test_running_revenue_window(conn):
    rows = queries.running_revenue(conn)
    assert rows[0]["running_total"] == 79.00
    assert rows[-1]["running_total"] == 414.00


def test_customers_without_orders_empty_on_seed(conn):
    assert queries.customers_without_orders(conn) == []
    conn.execute(
        "INSERT INTO customers VALUES (5, 'Eve Park', 'US', '2025-05-01')")
    assert queries.customers_without_orders(conn) == ["Eve Park"]


def test_similar_documents(conn):
    hits = queries.similar_documents(conn, [0.85, 0.15, 0.05], limit=2)
    assert hits[0]["title"] == "FastAPI auth guide"
    assert hits[0]["similarity"] > hits[1]["similarity"]
    with pytest.raises(ValueError):
        queries.cosine_similarity([1.0], [1.0, 2.0])
    with pytest.raises(ValueError):
        queries.similar_documents(conn, [1.0], limit=0)


def test_indexes_exist(conn):
    names = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='index'")}
    assert {"idx_orders_customer", "idx_orders_product", "idx_orders_date"} <= names


def test_foreign_keys_enforced(conn):
    import sqlite3
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO orders VALUES (99, 999, 1, 1, '2026-01-01')")
