"""Exact paise ledger; revenue is margin-adjusted GMV, never synonymous with GMV."""

import pandas as pd
from src.utils.common import multiply
from src.optimization.engine import candidates, choose, gateway_history


def calculate(d: pd.DataFrame, c: dict):
    cutoff = d.transaction_timestamp.quantile(0.70)
    history = gateway_history(d[d.transaction_timestamp <= cutoff])
    options = candidates(d, c, history)
    best = choose(options)
    columns = [
        "transaction_id",
        "action",
        "recovery_probability",
        "cost_paise",
        "expected_recovery_paise",
        "net_recovery_paise",
        "incremental_net_revenue_paise",
        "expected_revenue_paise",
        "customer_action_required",
        "alternative_gateway",
        "alternative_method",
        "retry_delay_minutes",
    ]
    d = d.merge(best[columns], on="transaction_id", how="left")
    for col in [
        "cost_paise",
        "expected_recovery_paise",
        "net_recovery_paise",
        "incremental_net_revenue_paise",
        "expected_revenue_paise",
    ]:
        d[col] = d[col].fillna(0).astype("int64")
    d["recommended_action"] = d.action.fillna("NO_ACTION")
    d = d.drop(columns="action")
    d["recovery_probability"] = d.recovery_probability.fillna(0)
    d["failed_gmv_paise"] = d.amount_paise * d.payment_failed
    d["at_risk_gmv_paise"] = [
        multiply(v, 1 - c["organic_recovery_probability"]) for v in d.failed_gmv_paise
    ]
    d["estimated_lost_revenue_paise"] = [
        multiply(v, c["revenue_margin"]) for v in d.at_risk_gmv_paise
    ]
    d["expected_recoverable_revenue"] = d.expected_revenue_paise / 100
    d["retry_cost"] = d.cost_paise / 100
    d["net_recovery_value"] = d.net_recovery_paise / 100
    return d, options, history


def kpis(d: pd.DataFrame) -> dict:
    n = len(d)
    f = int(d.payment_failed.sum())
    cost = int(d.cost_paise.sum())
    inc = int(d.incremental_net_revenue_paise.sum())
    return {
        "total_transactions": n,
        "total_gmv": int(d.amount_paise.sum()) / 100,
        "successful_gmv": int(d.loc[d.payment_failed.eq(0), "amount_paise"].sum())
        / 100,
        "failed_gmv": int(d.failed_gmv_paise.sum()) / 100,
        "at_risk_gmv": int(d.at_risk_gmv_paise.sum()) / 100,
        "success_rate": 1 - f / max(n, 1),
        "failure_rate": f / max(n, 1),
        "average_transaction_value": int(d.amount_paise.sum()) / max(n, 1) / 100,
        "estimated_lost_revenue": int(d.estimated_lost_revenue_paise.sum()) / 100,
        "expected_recovered_gmv": int(d.expected_recovery_paise.sum()) / 100,
        "expected_recoverable_revenue": int(d.expected_revenue_paise.sum()) / 100,
        "revenue_leakage_rate": int(d.estimated_lost_revenue_paise.sum())
        / max(int(d.amount_paise.sum()), 1),
        "expected_recovery_rate": float(
            d.loc[d.payment_failed.eq(1), "recovery_probability"].sum()
        )
        / max(f, 1),
        "average_recovery_value": int(d.expected_recovery_paise.sum())
        / max(f, 1)
        / 100,
        "optimization_cost": cost / 100,
        "net_recovery_value": int(d.net_recovery_paise.sum()) / 100,
        "incremental_net_revenue": inc / 100,
        "recovery_roi": inc / cost if cost else None,
    }
