"""Dataset-derived EDA, executive recommendations and resume evidence."""

import json
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.utils.common import ROOT, inr, DISCLAIMER
from src.revenue.economics import kpis


def report(d, metrics, quality):
    k = kpis(d)
    retry = d[d.retry_count > 0]
    k["retry_success_rate"] = (
        float(1 - retry.payment_failed.mean()) if len(retry) else None
    )
    (ROOT / "reports/summary.json").write_text(json.dumps(k, indent=2))
    (ROOT / "reports/data_quality_report.html").write_text(
        '<html><meta charset="utf-8"><h1>PayGuard data quality</h1><p>'
        + DISCLAIMER
        + "</p>"
        + pd.DataFrame(quality).T.to_html()
        + "</html>"
    )
    tables = {}
    for col in [
        "payment_method",
        "bank",
        "payment_gateway",
        "failure_category",
        "customer_segment",
        "customer_state",
        "transaction_value_band",
    ]:
        g = d.groupby(col).agg(
            transactions=("transaction_id", "size"),
            failure_rate=("payment_failed", "mean"),
            failed_gmv_paise=("failed_gmv_paise", "sum"),
            leakage_paise=("estimated_lost_revenue_paise", "sum"),
            recovery_paise=("expected_recovery_paise", "sum"),
            net_profit_paise=("incremental_net_revenue_paise", "sum"),
        )
        g.to_csv(ROOT / f"reports/{col}_analysis.csv")
        tables[col] = g
    winner = max(metrics, key=lambda m: m["validation_pr_auc"])
    cause = tables["failure_category"].leakage_paise.idxmax()
    gateway = tables["payment_gateway"].failed_gmv_paise.idxmax()
    method = tables["payment_method"].failure_rate.idxmax()
    insight = f"""# Measured synthetic results
{DISCLAIMER}

- Processed {len(d):,} clean authorizations. Failed GMV is {inr(k["failed_gmv"])}; it is not lost revenue.
- Estimated lost revenue at configured margin is {inr(k["estimated_lost_revenue"])}.
- Largest failed-GMV gateway label: {gateway}, {inr(tables["payment_gateway"].loc[gateway, "failed_gmv_paise"] / 100)}. This is simulated exposure, not provider quality evidence.
- Highest method failure rate: {method}, {tables["payment_method"].loc[method, "failure_rate"]:.2%}. Investigate its reason mix before interventions.
- Largest leakage category: {cause}, {inr(tables["failure_category"].loc[cause, "leakage_paise"] / 100)}. Prioritize an instrumented pilot for this category.
- Action-specific optimization estimates {inr(k["expected_recovered_gmv"])} recovered GMV, {inr(k["optimization_cost"])} cost and {inr(k["incremental_net_revenue"])} incremental net revenue versus organic recovery.
- Observed success among synthetic retry-labeled authorizations: {k["retry_success_rate"]:.2%}. This is not a causal retry effectiveness estimate.

## Evidence-linked recommendations
"""
    for action, g in d[d.payment_failed.eq(1)].groupby("recommended_action"):
        insight += f"- {action}: {len(g):,} selected failures; estimated incremental net revenue {inr(g.incremental_net_revenue_paise.sum() / 100)}. Validate with randomized holdouts and customer consent before operational use.\n"
    (ROOT / "reports/business_insights.md").write_text(insight)
    bullets = f"""# Resume bullets — measured portfolio simulation
- Built PayGuard Analytics using Python, SQL and Streamlit to process {len(d):,} synthetic Indian payment authorizations and quantify {inr(k["estimated_lost_revenue"])} of estimated margin-adjusted revenue exposure.
- Compared three leakage-safe classifiers; selected {winner["model"]} on validation PR-AUC, achieving test ROC-AUC {winner["roc_auc"]:.3f} and PR-AUC {winner["pr_auc"]:.3f}.
- Implemented constrained recovery optimization estimating {inr(k["expected_recovered_gmv"])} recoverable GMV and {inr(k["incremental_net_revenue"])} incremental net revenue under explicit simulation assumptions.
"""
    (ROOT / "reports/resume_bullets.md").write_text(bullets)
    trend = d.groupby("transaction_date").agg(
        gmv=("transaction_amount", "sum"), failure_rate=("payment_failed", "mean")
    )
    trend.to_csv(ROOT / "reports/daily_trend.csv")
    from matplotlib.ticker import FuncFormatter, PercentFormatter, MaxNLocator

    fig, axes = plt.subplots(2, 2, figsize=(15, 9))
    fig.suptitle("PayGuard | SYNTHETIC DATA — INR", fontsize=17)
    dated = trend.copy()
    dated.index = pd.to_datetime(dated.index)
    axes[0, 0].plot(dated.index, dated.gmv, color="#0284c7", linewidth=1)
    axes[0, 0].set_title("Daily GMV")
    axes[0, 1].plot(dated.index, dated.failure_rate, color="#0d9488", linewidth=1)
    axes[0, 1].set_title("Daily failure rate")
    tables["payment_method"].failure_rate.sort_values().plot.barh(
        ax=axes[1, 0], title="Failure rate by method", color="#0284c7"
    )
    loss = (
        tables["failure_category"]
        .leakage_paise.drop("None", errors="ignore")
        .sort_values()
        / 100
    )
    loss.plot.barh(ax=axes[1, 1], title="Estimated lost revenue", color="#0d9488")
    for ax in [axes[0, 0], axes[0, 1]]:
        ax.tick_params(axis="x", rotation=30)
        ax.set_xlabel("")
    axes[0, 0].yaxis.set_major_formatter(FuncFormatter(lambda x, pos: inr(x)))
    axes[1, 1].xaxis.set_major_formatter(FuncFormatter(lambda x, pos: inr(x)))
    axes[1, 1].xaxis.set_major_locator(MaxNLocator(4))
    axes[0, 1].yaxis.set_major_formatter(PercentFormatter(1))
    axes[1, 0].xaxis.set_major_formatter(PercentFormatter(1))
    axes[1, 0].set_ylabel("")
    axes[1, 1].set_ylabel("")
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(pad=2)
    fig.savefig(ROOT / "reports/eda.png", dpi=130)
    plt.close(fig)
    return k
