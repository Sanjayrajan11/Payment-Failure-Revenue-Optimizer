"""Action-specific recovery simulation and constrained incremental profit optimizer."""

import numpy as np
import pandas as pd
from src.utils.common import multiply, paise

ACTIONS = [
    "NO_ACTION",
    "RETRY_NOW",
    "RETRY_LATER",
    "CHANGE_GATEWAY",
    "CHANGE_PAYMENT_METHOD",
    "CUSTOMER_NOTIFICATION",
    "MANUAL_REVIEW",
]


def gateway_history(d: pd.DataFrame) -> pd.DataFrame:
    g = d.groupby("payment_gateway").agg(
        transactions=("payment_failed", "size"),
        failure_rate=("payment_failed", "mean"),
        average_latency=("gateway_response_time_ms", "mean"),
    )
    n = g.transactions
    p = 1 - g.failure_rate
    z = 1.96
    center = (p + z * z / (2 * n)) / (1 + z * z / n)
    radius = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    g["success_ci_low"] = center - radius
    g["success_ci_high"] = center + radius
    g["eligible_for_ranking"] = n >= 100
    return g.reset_index()


def recovery_probability(
    d: pd.DataFrame, c: dict, action: str, history: pd.DataFrame
) -> np.ndarray:
    base = d.failure_category.map(c["recovery"]).fillna(0.20).to_numpy(float)
    # Explicit assumption model, not a fitted causal treatment effect.
    p = (
        base
        + c["action_uplift"].get(action, 0)
        + 0.10 * d.customer_previous_success_rate.to_numpy()
        - 0.045 * d.retry_count.to_numpy()
    )
    p -= 0.018 * np.log1p(d.transaction_amount.to_numpy() / 1000)
    p += (
        0.025 * d.previous_retry_success.to_numpy()
        + 0.025
        * d.customer_segment.isin(["VIP Customer", "High Value Customer"]).to_numpy()
    )
    p -= 0.015 * (d.transaction_hour.to_numpy() < 6)
    p += 0.015 * d.payment_method.eq("UPI").to_numpy()
    p += 0.02 * d.failure_reason.isin(["UPI_TIMEOUT", "GATEWAY_TIMEOUT"]).to_numpy()
    # Bank-specific coefficients are small, declared synthetic assumptions.
    p += d.bank.map(c.get("bank_recovery_adjustments", {})).fillna(0).to_numpy()
    if action == "RETRY_LATER":
        p += 0.10 * d.failure_category.eq("Insufficient Funds").to_numpy()
    if action == "CHANGE_GATEWAY":
        eligible = history[history.eligible_for_ranking]
        rates = history.set_index("payment_gateway").failure_rate
        best = (
            float(eligible.failure_rate.min())
            if len(eligible)
            else float(history.failure_rate.mean())
        )
        p += np.maximum(0, d.payment_gateway.map(rates).fillna(best).to_numpy() - best)
    if action == "CHANGE_PAYMENT_METHOD":
        p += (
            0.12
            * d.failure_category.isin(
                ["Expired Card", "Authentication Failure"]
            ).to_numpy()
        )
    if action == "MANUAL_REVIEW":
        p = np.minimum(p, 0.18)
    if action == "NO_ACTION":
        p = np.full(len(d), c["organic_recovery_probability"])
    return np.clip(p, 0, 0.95)


def candidates(d: pd.DataFrame, c: dict, history: pd.DataFrame) -> pd.DataFrame:
    failed = d[d.payment_failed.eq(1)].copy()
    frames = []
    eligible_g = history[history.eligible_for_ranking].sort_values("failure_rate")
    for action in ACTIONS:
        x = failed[
            [
                "transaction_id",
                "amount_paise",
                "retry_count",
                "payment_gateway",
                "payment_method",
                "failure_category",
                "fraud_risk_score",
            ]
        ].copy()
        x["action"] = action
        x["recovery_probability"] = recovery_probability(failed, c, action, history)
        costs = c["action_cost"].copy()
        costs["RETRY_NOW"] = c["retry_cost"]
        costs["RETRY_LATER"] = c["retry_cost"]
        x["cost_paise"] = paise(costs[action])
        x["eligible"] = True
        blocked = x.failure_category.eq("Fraud/Risk Decline") | x.fraud_risk_score.ge(
            0.8
        )
        customer = x.failure_category.isin(
            [
                "Expired Card",
                "Invalid Payment Details",
                "Authentication Failure",
                "Recurring Payment Failure",
            ]
        )
        if action in ["RETRY_NOW", "RETRY_LATER", "CHANGE_GATEWAY"]:
            x["eligible"] = (
                ~blocked & ~customer & x.retry_count.lt(c["maximum_retries"])
            )
        if action == "RETRY_NOW":
            x["eligible"] &= x.failure_category.isin(
                ["Technical Failure", "Network Failure", "Other"]
            )
        if action == "CHANGE_GATEWAY":
            x["eligible"] &= x.failure_category.isin(
                ["Technical Failure", "Gateway Failure", "Network Failure"]
            )
        if action in ["CHANGE_PAYMENT_METHOD", "CUSTOMER_NOTIFICATION"]:
            x["eligible"] = ~blocked
        if action == "MANUAL_REVIEW":
            x["eligible"] = blocked
        x["customer_action_required"] = action in [
            "CHANGE_PAYMENT_METHOD",
            "CUSTOMER_NOTIFICATION",
        ]
        x["alternative_gateway"] = (
            x.payment_gateway.map(
                lambda current: next(
                    (g for g in eligible_g.payment_gateway if g != current),
                    "Unavailable",
                )
            )
            if action == "CHANGE_GATEWAY"
            else ""
        )
        if action == "CHANGE_GATEWAY":
            x["eligible"] &= x.alternative_gateway.ne("Unavailable")
        x["alternative_method"] = (
            np.where(x.payment_method.eq("UPI"), "Credit Card", "UPI")
            if action == "CHANGE_PAYMENT_METHOD"
            else ""
        )
        x["retry_delay_minutes"] = {"RETRY_NOW": 2, "RETRY_LATER": 1440}.get(action, 0)
        x["expected_recovery_paise"] = [
            multiply(v, p) for v, p in zip(x.amount_paise, x.recovery_probability)
        ]
        x["baseline_recovery_paise"] = [
            multiply(v, c["organic_recovery_probability"]) for v in x.amount_paise
        ]
        x["expected_revenue_paise"] = [
            multiply(v, c["revenue_margin"]) for v in x.expected_recovery_paise
        ]
        x["incremental_revenue_paise"] = [
            multiply(v - b, c["revenue_margin"])
            for v, b in zip(x.expected_recovery_paise, x.baseline_recovery_paise)
        ]
        x["net_recovery_paise"] = x.expected_recovery_paise - x.cost_paise
        x["incremental_net_revenue_paise"] = x.incremental_revenue_paise - x.cost_paise
        if action == "NO_ACTION":
            x["incremental_net_revenue_paise"] = 0
        frames.append(x)
    return pd.concat(frames, ignore_index=True)


def choose(candidates_: pd.DataFrame) -> pd.DataFrame:
    return (
        candidates_[candidates_.eligible]
        .sort_values(
            ["incremental_net_revenue_paise", "action"],
            ascending=[False, True],
            kind="stable",
        )
        .drop_duplicates("transaction_id")
        .reset_index(drop=True)
    )
