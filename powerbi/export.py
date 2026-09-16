"""Generate a Power BI star schema from the validated analytics layer."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from src.utils.common import ROOT


def export():
    d = pd.read_parquet(ROOT / "data/processed/analytics.parquet")
    out = ROOT / "powerbi/exports"
    out.mkdir(exist_ok=True)
    dimensions = {
        "DimCustomer": [
            "customer_id",
            "customer_city",
            "customer_state",
            "customer_segment",
            "customer_age",
        ],
        "DimBank": ["bank"],
        "DimGateway": ["payment_gateway"],
        "DimPaymentMethod": ["payment_method"],
        "DimDate": ["transaction_date", "day_of_week", "is_weekend"],
        "DimFailureReason": ["failure_reason", "failure_category"],
    }
    for name, cols in dimensions.items():
        d[cols].drop_duplicates(cols[0]).to_csv(out / (name + ".csv"), index=False)
    fact = [
        "transaction_id",
        "customer_id",
        "bank",
        "payment_gateway",
        "payment_method",
        "transaction_date",
        "failure_reason",
        "payment_failed",
        "retry_count",
        "amount_paise",
        "estimated_lost_revenue_paise",
        "expected_recovery_paise",
        "expected_revenue_paise",
        "cost_paise",
        "net_recovery_paise",
        "incremental_net_revenue_paise",
        "recovery_probability",
        "failure_risk_score",
        "risk_level",
    ]
    d[fact].to_csv(out / "FactTransactions.csv", index=False)


if __name__ == "__main__":
    export()
