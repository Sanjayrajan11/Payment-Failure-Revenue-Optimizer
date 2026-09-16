"""Auditable quality checks, quarantine and deterministic remediation."""

import pandas as pd
from src.data_generation.generator import BANKS, GATEWAYS, METHODS

DOMAINS = {"bank": BANKS, "payment_gateway": GATEWAYS, "payment_method": METHODS}


def quality(d: pd.DataFrame, c: dict) -> dict:
    required = {
        "transaction_id",
        "transaction_timestamp",
        "transaction_amount",
        "payment_failed",
        "bank",
        "payment_gateway",
        "payment_method",
    }
    missing = sorted(required - set(d.columns))
    if missing:
        return {
            "row_count": len(d),
            "schema_violations": len(missing),
            "missing_columns": missing,
            "quality_score": 0.0,
        }
    n = max(len(d), 1)
    dates = pd.to_datetime(d.transaction_timestamp, errors="coerce")
    result = {
        "row_count": len(d),
        "duplicate_rate": float(d.transaction_id.duplicated().mean()),
        "null_rate": float(d.isna().sum().sum() / max(d.size, 1)),
        "invalid_amount_rate": float(
            (d.transaction_amount.le(0) | d.transaction_amount.isna()).mean()
        ),
        "date_anomaly_rate": float(
            (
                dates.isna()
                | dates.lt(c["start_date"])
                | dates.ge(pd.Timestamp(c["end_date"]) + pd.Timedelta(days=1))
            ).mean()
        ),
        "categorical_anomalies": int(
            sum(
                (~d[k].isin(v + ["Unknown"]) & d[k].notna()).sum()
                for k, v in DOMAINS.items()
            )
        ),
        "schema_violations": int(
            (~d.payment_failed.isin([0, 1])).sum() + d.transaction_id.isna().sum()
        ),
    }
    result["quality_score"] = round(
        max(
            0,
            100
            * (
                1
                - result["duplicate_rate"]
                - result["null_rate"]
                - result["invalid_amount_rate"]
                - result["date_anomaly_rate"]
                - result["categorical_anomalies"] / n
            )
            - 10 * result["schema_violations"],
        ),
        2,
    )
    return result


def clean(raw: pd.DataFrame, c: dict):
    d = raw.drop_duplicates("transaction_id", keep="first").copy()
    dates = pd.to_datetime(d.transaction_timestamp, errors="coerce")
    bad = (
        d.transaction_amount.le(0)
        | d.transaction_amount.isna()
        | dates.isna()
        | dates.lt(c["start_date"])
        | dates.ge(pd.Timestamp(c["end_date"]) + pd.Timedelta(days=1))
    )
    quarantine = d.loc[bad].copy()
    d = d.loc[~bad].copy()
    for col, domain in DOMAINS.items():
        d[col] = d[col].where(d[col].isin(domain), "Unknown").fillna("Unknown")
    for col in d.select_dtypes(include="object"):
        d[col] = d[col].fillna("Unknown")
    d["customer_age"] = d.customer_age.fillna(35).astype(int)
    d["latency_outlier_flag"] = d.network_latency_ms.gt(10000)
    d["network_latency_ms"] = d.network_latency_ms.clip(0, 10000)
    return d.sort_values(["transaction_timestamp", "transaction_id"]).reset_index(
        drop=True
    ), quarantine
