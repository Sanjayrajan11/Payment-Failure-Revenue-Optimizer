"""Normalized SQLAlchemy schema for PostgreSQL with a SQLite fallback."""

import os
from decimal import Decimal
import numpy as np
import pandas as pd
from sqlalchemy import (
    create_engine,
    MetaData,
    Table,
    Column,
    Integer,
    String,
    Numeric,
    DateTime,
    ForeignKey,
    Index,
    text,
    event,
)
from sqlalchemy.schema import CreateTable, CreateIndex
from sqlalchemy.dialects import postgresql
from src.utils.common import ROOT


def schema():
    m = MetaData()
    Table(
        "customers",
        m,
        Column("customer_id", String, primary_key=True),
        Column("customer_city", String),
        Column("customer_state", String),
        Column("customer_segment", String),
        Column("customer_age", Integer),
    )
    for name, key in [("banks", "bank"), ("gateways", "payment_gateway")]:
        Table(name, m, Column(key, String, primary_key=True))
    Table(
        "merchants",
        m,
        Column("merchant_id", Integer, primary_key=True),
        Column("merchant_category", String),
    )
    Table(
        "failure_reasons",
        m,
        Column("failure_reason", String, primary_key=True),
        Column("failure_category", String),
    )
    t = Table(
        "transactions",
        m,
        Column("transaction_id", String, primary_key=True),
        Column(
            "customer_id", String, ForeignKey("customers.customer_id"), nullable=False
        ),
        Column("merchant_id", Integer, ForeignKey("merchants.merchant_id")),
        Column("bank", String, ForeignKey("banks.bank")),
        Column("payment_gateway", String, ForeignKey("gateways.payment_gateway")),
        Column("failure_reason", String, ForeignKey("failure_reasons.failure_reason")),
        Column("transaction_timestamp", DateTime),
        Column("transaction_date", String),
        Column("transaction_hour", Integer),
        Column("payment_method", String),
        Column("payment_failed", Integer),
        Column("transaction_amount", Numeric(16, 2)),
        Column("amount_paise", Integer),
        Column("gateway_response_time_ms", Integer),
        Column("retry_count", Integer),
    )
    Table(
        "payment_attempts",
        m,
        Column("attempt_id", String, primary_key=True),
        Column("transaction_id", String, ForeignKey("transactions.transaction_id")),
        Column("attempt_number", Integer),
        Column("is_retry", Integer),
        Column("success", Integer),
    )
    Table(
        "transaction_features",
        m,
        Column(
            "transaction_id",
            String,
            ForeignKey("transactions.transaction_id"),
            primary_key=True,
        ),
        Column("failure_risk_score", Numeric(8, 4)),
        Column("risk_level", String),
        Column("customer_previous_failure_rate", Numeric(8, 6)),
        Column("customer_lifetime_value", Numeric(16, 2)),
    )
    rec = Table(
        "optimization_recommendations",
        m,
        Column(
            "transaction_id",
            String,
            ForeignKey("transactions.transaction_id"),
            primary_key=True,
        ),
        Column("recommended_action", String),
        Column("recovery_probability", Numeric(8, 6)),
        Column("estimated_lost_revenue", Numeric(16, 2)),
        Column("expected_recovered_gmv", Numeric(16, 2)),
        Column("expected_recoverable_revenue", Numeric(16, 2)),
        Column("optimization_cost", Numeric(16, 2)),
        Column("net_recovery_value", Numeric(16, 2)),
        Column("incremental_net_revenue", Numeric(16, 2)),
    )
    for col in [
        "transaction_timestamp",
        "transaction_date",
        "customer_id",
        "payment_gateway",
        "bank",
        "payment_method",
        "payment_failed",
    ]:
        Index("ix_transactions_" + col, t.c[col])
    Index("ix_recommendation_action", rec.c.recommended_action)
    return m


def engine(c):
    url = os.getenv("DATABASE_URL")
    if not url and os.getenv("POSTGRES_HOST"):
        from sqlalchemy.engine import URL

        url = URL.create(
            "postgresql+psycopg",
            username=os.getenv("POSTGRES_USER", "payguard"),
            password=os.getenv("POSTGRES_PASSWORD"),
            host=os.environ["POSTGRES_HOST"],
            port=int(os.getenv("POSTGRES_PORT", 5432)),
            database=os.getenv("POSTGRES_DB", "payguard"),
        )
    if not url:
        url = c["database_url"]
        if url.startswith("sqlite:///"):
            url = "sqlite:///" + str(ROOT / url.removeprefix("sqlite:///"))
    e = create_engine(url)
    if e.dialect.name == "sqlite":

        @event.listens_for(e, "connect")
        def foreign_keys(conn, record):
            conn.execute("PRAGMA foreign_keys=ON")

    return e


def _load_snapshot(d, c):
    e = engine(c)
    m = schema()
    m.create_all(e)
    (ROOT / "database/schema.sql").write_text(
        "-- PostgreSQL DDL generated from the application schema.\n"
        + ";\n".join(
            str(CreateTable(t).compile(dialect=postgresql.dialect()))
            for t in m.sorted_tables
        )
        + ";\n"
        + ";\n".join(
            str(CreateIndex(i).compile(dialect=postgresql.dialect()))
            for t in m.tables.values()
            for i in t.indexes
        )
        + ";\n"
    )
    frames = {}
    for name, key in [
        ("customers", "customer_id"),
        ("banks", "bank"),
        ("gateways", "payment_gateway"),
        ("merchants", "merchant_id"),
        ("failure_reasons", "failure_reason"),
    ]:
        cols = [x.name for x in m.tables[name].columns]
        frames[name] = d[cols].drop_duplicates(key)
    frames["transactions"] = d[
        [x.name for x in m.tables["transactions"].columns]
    ].copy()
    frames["transactions"]["transaction_amount"] = frames[
        "transactions"
    ].amount_paise.map(lambda p: Decimal(int(p)) / 100)
    frames["transaction_features"] = d[
        [x.name for x in m.tables["transaction_features"].columns]
    ].copy()
    frames["payment_attempts"] = pd.DataFrame(
        {
            "attempt_id": "A" + d.transaction_id,
            "transaction_id": d.transaction_id,
            "attempt_number": d.retry_count + 1,
            "is_retry": (d.retry_count > 0).astype(int),
            "success": 1 - d.payment_failed,
        }
    )
    r = d[["transaction_id", "recommended_action", "recovery_probability"]].copy()
    mapping = {
        "estimated_lost_revenue": "estimated_lost_revenue_paise",
        "expected_recovered_gmv": "expected_recovery_paise",
        "expected_recoverable_revenue": "expected_revenue_paise",
        "optimization_cost": "cost_paise",
        "net_recovery_value": "net_recovery_paise",
        "incremental_net_revenue": "incremental_net_revenue_paise",
    }
    for target, source in mapping.items():
        r[target] = d[source].map(lambda v: Decimal(int(v)) / 100)
    frames["optimization_recommendations"] = r
    with e.begin() as conn:
        conn.execute(text("DROP VIEW IF EXISTS analytics_transactions"))
        for table in reversed(m.sorted_tables):
            conn.execute(table.delete())
        for table in m.sorted_tables:
            frame = frames[table.name]
            for start in range(0, len(frame), 5000):
                records = (
                    frame.iloc[start : start + 5000]
                    .replace({np.nan: None})
                    .to_dict("records")
                )
                conn.execute(table.insert(), records)
        conn.execute(
            text(
                "CREATE VIEW analytics_transactions AS SELECT t.*,c.customer_city,c.customer_state,c.customer_segment,f.failure_category,r.recommended_action,r.recovery_probability,r.estimated_lost_revenue,r.expected_recovered_gmv,r.expected_recoverable_revenue,r.optimization_cost,r.net_recovery_value,r.incremental_net_revenue FROM transactions t JOIN customers c ON t.customer_id=c.customer_id LEFT JOIN failure_reasons f ON t.failure_reason=f.failure_reason LEFT JOIN optimization_recommendations r ON t.transaction_id=r.transaction_id"
            )
        )
    return e


def load(d, c):
    """Publish a validated SQLite snapshot atomically; PostgreSQL uses a transaction."""
    import tempfile

    e = engine(c)
    if e.dialect.name != "sqlite":
        e.dispose()
        return _load_snapshot(d, c)
    destination = e.url.database
    e.dispose()
    if destination == ":memory:":
        return _load_snapshot(d, c)
    descriptor, temporary = tempfile.mkstemp(
        suffix=".db", dir=str(ROOT / "data/processed")
    )
    os.close(descriptor)
    previous = os.environ.get("DATABASE_URL")
    try:
        os.environ["DATABASE_URL"] = "sqlite:///" + temporary
        built = _load_snapshot(d, c)
        with built.connect() as conn:
            if conn.execute(text("PRAGMA integrity_check")).scalar() != "ok":
                raise RuntimeError("SQLite snapshot integrity check failed")
        built.dispose()
        os.replace(temporary, destination)
    finally:
        if previous is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = previous
        if os.path.exists(temporary):
            os.unlink(temporary)
    return engine(c)
