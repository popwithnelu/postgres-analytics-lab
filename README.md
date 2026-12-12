# Postgres Analytics Lab

A small SQL analytics lab: a relational schema for customers, products,
and orders, seed data, and a set of worked analytics queries — joins,
aggregation, window functions, indexes, and a nearest-neighbour search
over stored document vectors (the idea behind pgvector).

The SQL is standard SQL written for PostgreSQL (see `sql/schema.sql`).
So the lab runs anywhere with no server to install, the same schema and
queries are executed in tests against SQLite from the Python standard
library, which supports the joins, `GROUP BY`, and window functions
used here.

## Features

- **Schema** (`sql/schema.sql`) — `customers`, `products`, `orders`
  (with foreign keys and CHECK constraints), and `documents` with a
  stored embedding, plus indexes on the common order lookup columns
- **Seed data** (`app/db.py`) — a small, deterministic dataset so every
  query result can be checked by hand
- **Analytics queries** (`app/queries.py`):
  - `revenue_by_category` — revenue and units per category (join + GROUP BY)
  - `top_customers` — customers ranked by total spend, with a validated limit
  - `monthly_revenue` — revenue grouped by month
  - `monthly_revenue_growth` — month-over-month revenue change and
    percentage growth (CTE + `LAG` window function; the first month
    reports `None` for change)
  - `running_revenue` — per-order revenue with a running total (window function)
  - `customers_without_orders` — LEFT JOIN anti-pattern
  - `similar_documents` — documents ranked by cosine similarity to a
    query vector; on PostgreSQL + pgvector this is the
    `ORDER BY embedding <=> query` pattern

## Tech stack

Python, SQL (PostgreSQL dialect), SQLite for local runs, pytest.

## Run

```bash
pip install -r requirements.txt
python -m app.cli            # prints the headline analytics as JSON
python -m app.cli lab.db     # optionally persist the database to a file
```

Use it as a library:

```python
from app.db import build
from app import queries

conn = build()
print(queries.revenue_by_category(conn))
# [{'category': 'electronics', 'revenue': 276.5, 'units': 5}, ...]
print(queries.top_customers(conn, limit=1))
# [{'customer': 'Asha Rao', 'spend': 158.0, 'orders_count': 2}]
print(queries.similar_documents(conn, [0.85, 0.15, 0.05]))
```

## Tests

```bash
python -m pytest   # fully offline, in-memory database
```

## Project structure

```
app/ (db, queries, cli) · sql/schema.sql · tests/test_analytics.py
```

MIT License — see LICENSE.
