"""CLI: build the lab database and print the headline analytics."""

from __future__ import annotations

import json
import sys

from app import queries
from app.db import build


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    conn = build(argv[0] if argv else ":memory:")
    report = {
        "revenue_by_category": queries.revenue_by_category(conn),
        "top_customers": queries.top_customers(conn),
        "monthly_revenue": queries.monthly_revenue(conn),
        "similar_to_auth": queries.similar_documents(conn, [0.85, 0.15, 0.05]),
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
