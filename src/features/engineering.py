"""Pre-authorization allowlist excludes realized response/authentication latency."""

import pandas as pd

NUMERIC = [
    "transaction_amount",
    "transaction_hour",
    "is_weekend",
    "customer_age",
    "is_international",
    "is_recurring",
    "account_age_days",
    "customer_transaction_count",
    "customer_previous_failure_rate",
    "customer_previous_success_rate",
    "customer_lifetime_value",
    "fraud_risk_score",
    "retry_count",
    "previous_retry_success",
]
CATEGORICAL = [
    "payment_method",
    "bank",
    "payment_gateway",
    "merchant_category",
    "customer_segment",
    "device_type",
    "network_type",
]
FEATURES = NUMERIC + CATEGORICAL


def features(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    t = pd.to_datetime(d.transaction_timestamp)
    d["transaction_date"] = t.dt.strftime("%Y-%m-%d")
    d["transaction_hour"] = t.dt.hour
    d["day_of_week"] = t.dt.day_name()
    d["is_weekend"] = (t.dt.dayofweek >= 5).astype(int)
    d["amount_paise"] = (d.transaction_amount * 100).round().astype("int64")
    d["transaction_value_band"] = pd.cut(
        d.transaction_amount,
        [0, 500, 1000, 2500, 5000, 10000, 25000, 50000, float("inf")],
        labels=[
            "50–500",
            "500–1,000",
            "1,000–2,500",
            "2,500–5,000",
            "5,000–10,000",
            "10,000–25,000",
            "25,000–50,000",
            "50,000+",
        ],
    ).astype(str)
    return d
