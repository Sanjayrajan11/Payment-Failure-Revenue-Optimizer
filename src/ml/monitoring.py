"""Reference-bin PSI and labeled temporal performance monitoring."""

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, brier_score_loss
from src.features.engineering import NUMERIC


def psi(reference, current, bins=10):
    reference = np.asarray(reference, dtype=float)
    current = np.asarray(current, dtype=float)
    edges = np.unique(np.quantile(reference, np.linspace(0, 1, bins + 1)))
    if len(edges) < 2:
        return 0.0
    edges[0] = -np.inf
    edges[-1] = np.inf
    a = np.histogram(reference, edges)[0]
    b = np.histogram(current, edges)[0]
    a = np.maximum(a / max(a.sum(), 1), 1e-6)
    b = np.maximum(b / max(b.sum(), 1), 1e-6)
    return float(np.sum((b - a) * np.log(b / a)))


def monitor(d):
    ref = d[d.evaluation_partition == "Train"]
    cur = d[d.evaluation_partition == "Test"]
    drift = pd.DataFrame(
        [
            {"feature": f, "psi": psi(ref[f], cur[f])}
            for f in NUMERIC + ["failure_risk_score"]
        ]
    )
    rows = []
    for month, g in cur.groupby(cur.transaction_date.str[:7]):
        rows.append(
            {
                "month": month,
                "count": len(g),
                "failure_rate": g.payment_failed.mean(),
                "failure_rate_shift": g.payment_failed.mean()
                - ref.payment_failed.mean(),
                "average_prediction": g.failure_risk_score.mean() / 100,
                "mean_confidence": np.maximum(
                    g.failure_risk_score / 100, 1 - g.failure_risk_score / 100
                ).mean(),
                "roc_auc": roc_auc_score(g.payment_failed, g.failure_risk_score)
                if g.payment_failed.nunique() == 2
                else None,
                "brier": brier_score_loss(g.payment_failed, g.failure_risk_score / 100),
            }
        )
    return drift, pd.DataFrame(rows)
