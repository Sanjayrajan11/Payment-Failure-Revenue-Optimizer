"""Mutually exclusive intervention allocation avoids double-counting recovery."""

from src.optimization.engine import candidates, choose

PRESETS = {
    "Conservative Recovery": (0.10, 0, 0, 0),
    "Balanced Recovery": (0.25, 0, 0, 0),
    "Aggressive Recovery": (0.50, 0, 0, 0),
    "Gateway Optimization": (0, 0.50, 0, 0),
    "Combined Optimization": (0.25, 0.25, 0.25, 0.25),
}


def simulate(
    d,
    c,
    history,
    retry=0.25,
    gateway=0.25,
    method=0.25,
    notification=0.25,
    max_retries=None,
    retry_cost=None,
):
    shares = {
        "RETRY_NOW": retry,
        "RETRY_LATER": retry,
        "CHANGE_GATEWAY": gateway,
        "CHANGE_PAYMENT_METHOD": method,
        "CUSTOMER_NOTIFICATION": notification,
    }
    if any(not 0 <= v <= 1 for v in shares.values()):
        raise ValueError("Shares must be in [0, 1]")
    cfg = {
        **c,
        "maximum_retries": c["maximum_retries"] if max_retries is None else max_retries,
        "retry_cost": c["retry_cost"] if retry_cost is None else retry_cost,
    }
    if cfg["retry_cost"] < 0 or cfg["maximum_retries"] < 0:
        raise ValueError("Negative cost or retries")
    all_ = candidates(d, cfg, history)
    parts = []
    for a, share in shares.items():
        x = all_[
            (all_.action == a)
            & all_.eligible
            & (all_.incremental_net_revenue_paise > 0)
        ].sort_values("incremental_net_revenue_paise", ascending=False)
        parts.append(x.head(int(len(x) * share)))
    import pandas as pd

    selected = choose(pd.concat(parts, ignore_index=True))
    cost = int(selected.cost_paise.sum())
    net = int(selected.incremental_net_revenue_paise.sum())
    return {
        "transactions_targeted": len(selected),
        "expected_successful_recoveries": float(selected.recovery_probability.sum()),
        "expected_recovered_gmv": int(selected.expected_recovery_paise.sum()) / 100,
        "optimization_cost": cost / 100,
        "net_recovered_revenue": net / 100,
        "recovery_rate": float(selected.recovery_probability.mean())
        if len(selected)
        else 0,
        "roi": net / cost if cost else None,
    }, selected
