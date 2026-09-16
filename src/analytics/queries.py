"""Execute every portable business query and retain a validation manifest."""

import pandas as pd
from sqlalchemy import text
from src.utils.common import ROOT


def execute_queries(engine):
    results = []
    with engine.connect() as conn:
        for file in [
            "business_queries.sql",
            "revenue_queries.sql",
            "optimization_queries.sql",
        ]:
            for query in (ROOT / "sql" / file).read_text().split(";"):
                if not query.strip():
                    continue
                rows = conn.execute(text(query)).fetchall()
                results.append(
                    {
                        "query": query.strip().splitlines()[0],
                        "rows": len(rows),
                        "status": "passed",
                    }
                )
        if engine.dialect.name == "postgresql":
            rows = conn.execute(
                text((ROOT / "sql/postgresql_percentiles.sql").read_text())
            ).fetchall()
            results.append(
                {
                    "query": "PostgreSQL percentile_cont",
                    "rows": len(rows),
                    "status": "passed",
                }
            )
    pd.DataFrame(results).to_csv(ROOT / "reports/sql_validation.csv", index=False)
    return results
