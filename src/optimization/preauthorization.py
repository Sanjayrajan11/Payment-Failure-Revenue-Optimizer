"""Prospective high-risk action simulation before any authorization is sent."""

import pandas as pd
from src.optimization.engine import ACTIONS
from src.utils.common import multiply, paise


def evaluate_pre_authorization(
    row: pd.Series, probability: float, config: dict, history: pd.DataFrame
) -> pd.DataFrame:
    """Compare assumed failure avoidance; retries require confirmed failure and are blocked."""
    if not 0 <= probability <= 1:
        raise ValueError("Failure probability must be in [0, 1]")
    amount = paise(row.transaction_amount)
    fraud = float(row.fraud_risk_score) >= 0.8
    alternatives = history[
        (history.transactions >= 100) & (history.payment_gateway != row.payment_gateway)
    ]
    records = []
    for action in ACTIONS:
        eligible = action == "NO_ACTION"
        if action in [
            "CHANGE_GATEWAY",
            "CHANGE_PAYMENT_METHOD",
            "CUSTOMER_NOTIFICATION",
        ]:
            eligible = not fraud
        if action == "CHANGE_GATEWAY":
            eligible = eligible and not alternatives.empty
        if action == "MANUAL_REVIEW":
            eligible = fraud
        avoidance = config["preauthorization_relative_risk_reduction"].get(action, 0)
        avoided_probability = probability * avoidance
        recovery = multiply(amount, avoided_probability)
        revenue = multiply(recovery, config["revenue_margin"])
        cost = paise(config["action_cost"][action])
        records.append(
            {
                "action": action,
                "eligible": eligible,
                "assumed_failure_probability_reduction": avoided_probability,
                "expected_preserved_gmv_paise": recovery,
                "expected_preserved_revenue_paise": revenue,
                "cost_paise": cost,
                "incremental_net_revenue_paise": revenue - cost,
                "customer_action_required": action
                in ["CHANGE_PAYMENT_METHOD", "CUSTOMER_NOTIFICATION"],
            }
        )
    table = pd.DataFrame(records)
    table["selected"] = False
    eligible = table[table.eligible]
    table.loc[eligible.incremental_net_revenue_paise.idxmax(), "selected"] = True
    return table
