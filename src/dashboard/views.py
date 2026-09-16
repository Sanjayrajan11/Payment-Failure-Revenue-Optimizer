"""Twelve focused analytics views sharing consistent filters and INR presentation."""

import json
import os
import joblib
import pandas as pd
import plotly.express as px
import streamlit as st
from src.utils.common import ROOT, inr, config
from src.revenue.economics import kpis
from src.ml.model import local_explanation, risk_band
from src.features.engineering import FEATURES, NUMERIC
from src.optimization.engine import gateway_history
from src.simulation.scenarios import simulate, PRESETS

PAGES = [
    "Executive Overview",
    "Transaction Performance",
    "Payment Failure Intelligence",
    "Revenue Leakage",
    "ML Risk Scoring",
    "Recovery Opportunities",
    "Optimization Engine",
    "Scenario Simulator",
    "Customer Analytics",
    "Gateway Analytics",
    "Bank Analytics",
    "Transaction Explorer",
]


@st.cache_data
def load_data(path, mtime):
    return pd.read_parquet(path)


@st.cache_resource
def load_model(path):
    return joblib.load(path)


def metric_row(values):
    for column, (name, value) in zip(st.columns(len(values)), values):
        column.metric(name, value)


def bar(d, dimension, measure, title):
    g = d.groupby(dimension, observed=True)[measure].sum().reset_index()
    if measure.endswith("_paise"):
        g[measure] = g[measure] / 100
    fig = px.bar(
        g.sort_values(measure, ascending=False),
        x=dimension,
        y=measure,
        title=title,
        color_discrete_sequence=["#38bdf8"],
    )
    fig.update_layout(
        xaxis_title="", yaxis_title="₹ INR" if measure.endswith("_paise") else measure
    )
    st.plotly_chart(fig, width="stretch")


def financial_table(d):
    x = d.copy()
    for col in x.columns:
        if col.endswith("_paise"):
            x[col.removesuffix("_paise") + " (₹)"] = x.pop(col).map(
                lambda p: inr(p / 100, False)
            )
    return x


def render(page, d, all_data):
    c = config()
    k = kpis(d)
    st.title(page)
    st.caption("SYNTHETIC / ESTIMATED · Indian digital commerce · ₹ INR")
    if page == "Executive Overview":
        metric_row(
            [
                ("Total GMV", inr(k["total_gmv"])),
                ("Successful GMV", inr(k["successful_gmv"])),
                ("Failed GMV", inr(k["failed_gmv"])),
                ("Failure Rate", f"{k['failure_rate']:.2%}"),
            ]
        )
        metric_row(
            [
                ("Estimated lost revenue", inr(k["estimated_lost_revenue"])),
                ("Expected recovered revenue", inr(k["expected_recoverable_revenue"])),
                ("Incremental net revenue", inr(k["incremental_net_revenue"])),
            ]
        )
        t = d.groupby("transaction_date").agg(
            gmv=("transaction_amount", "sum"),
            failure_rate=("payment_failed", "mean"),
            leakage=("estimated_lost_revenue_paise", "sum"),
        )
        t.leakage /= 100
        for col, title in [
            ("gmv", "GMV trend (₹)"),
            ("failure_rate", "Failure-rate trend"),
            ("leakage", "Estimated leakage trend (₹)"),
        ]:
            st.plotly_chart(px.line(t, y=col, title=title), width="stretch")
        for dim in ["failure_reason", "payment_method", "payment_gateway", "bank"]:
            bar(d, dim, "failed_gmv_paise", "Failed GMV by " + dim)
    elif page == "Transaction Performance":
        metric_row(
            [
                ("Transactions", f"{len(d):,}"),
                ("Average value", inr(k["average_transaction_value"])),
                ("Success rate", f"{k['success_rate']:.2%}"),
            ]
        )
        st.plotly_chart(
            px.histogram(
                d.sample(min(20000, len(d)), random_state=42),
                x="transaction_amount",
                log_y=True,
                title="Transaction amounts (₹), sampled for rendering",
            ),
            width="stretch",
        )
        st.dataframe(
            d.groupby("payment_method").agg(
                transactions=("transaction_id", "size"),
                failure_rate=("payment_failed", "mean"),
                average_value_inr=("transaction_amount", "mean"),
            )
        )
        heat = (
            d.groupby(["transaction_hour", "payment_method"])
            .payment_failed.mean()
            .unstack()
        )
        st.plotly_chart(px.imshow(heat, title="Hourly failure rate"), width="stretch")
    elif page == "Payment Failure Intelligence":
        failed = d[d.payment_failed.eq(1)]
        bar(
            failed,
            "failure_category",
            "failed_gmv_paise",
            "Failure categories and failed GMV",
        )
        st.dataframe(
            failed.groupby(["payment_method", "failure_reason"])
            .size()
            .rename("failures")
            .reset_index()
        )
        st.plotly_chart(
            px.box(
                d.sample(min(10000, len(d)), random_state=42),
                x="transaction_status",
                y="gateway_response_time_ms",
                title="Post-authorization diagnostic latency",
            ),
            width="stretch",
        )
    elif page == "Revenue Leakage":
        metric_row(
            [
                ("Estimated leakage", inr(k["estimated_lost_revenue"])),
                ("Recoverable revenue", inr(k["expected_recoverable_revenue"])),
                ("Incremental net revenue", inr(k["incremental_net_revenue"])),
            ]
        )
        st.info(
            "Failed GMV × (1 − organic recovery) × configured margin = estimated lost revenue. Gross recovered GMV is not business revenue. All intervention outcomes are estimates."
        )
        dim = st.selectbox(
            "Breakdown",
            [
                "payment_method",
                "payment_gateway",
                "bank",
                "failure_category",
                "customer_segment",
                "customer_state",
                "transaction_value_band",
            ],
        )
        bar(d, dim, "estimated_lost_revenue_paise", "Estimated lost revenue")
        p = (
            d.groupby("failure_category")
            .estimated_lost_revenue_paise.sum()
            .sort_values(ascending=False)
            .reset_index()
        )
        p["cumulative_share"] = p.estimated_lost_revenue_paise.cumsum() / max(
            p.estimated_lost_revenue_paise.sum(), 1
        )
        st.plotly_chart(
            px.bar(
                p,
                x="failure_category",
                y="cumulative_share",
                title="Pareto: cumulative leakage share",
            ),
            width="stretch",
        )
        st.dataframe(financial_table(p))
    elif page == "ML Risk Scoring":
        st.info(
            "Risk score = predicted probability × 100; it is not certainty. Metrics use chronological holdout data. Existing rows may include training observations; filter Test for held-out scores."
        )
        risk = d.risk_level.value_counts().reindex(
            ["Very Low", "Low", "Medium", "High", "Critical"], fill_value=0
        )
        st.bar_chart(risk)
        st.dataframe(pd.read_csv(ROOT / "reports/model_metrics.csv"))
        calibration = pd.read_csv(ROOT / "reports/calibration.csv")
        st.plotly_chart(
            px.line(
                calibration,
                x="predicted",
                y="observed",
                color="model",
                title="Calibration: predicted vs observed",
            ),
            width="stretch",
        )
        bundle = load_model(
            str(ROOT / os.getenv("MODEL_PATH", "models/failure_model.joblib"))
        )
        source = d.iloc[[0]].copy()
        with st.form("risk_input"):
            st.caption(
                "Pre-authorization inputs; fraud score must itself be available before authorization."
            )
            columns = st.columns(3)
            for i, f in enumerate(FEATURES):
                with columns[i % 3]:
                    if f in NUMERIC:
                        source[f] = st.number_input(
                            f.replace("_", " ").title(),
                            value=float(source[f].iloc[0]),
                            min_value=0.0,
                            max_value=1.0
                            if f
                            in [
                                "customer_previous_failure_rate",
                                "customer_previous_success_rate",
                                "fraud_risk_score",
                                "is_weekend",
                                "is_international",
                                "is_recurring",
                                "previous_retry_success",
                            ]
                            else None,
                        )
                    else:
                        options = sorted(all_data[f].astype(str).unique())
                        source[f] = st.selectbox(
                            f.replace("_", " ").title(),
                            options,
                            index=options.index(str(source[f].iloc[0])),
                        )
            submit = st.form_submit_button("Score transaction")
        if submit:
            probability = float(
                bundle["model"].predict_proba(source[FEATURES])[:, 1][0]
            )
            metric_row(
                [
                    ("Failure probability", f"{probability:.2%}"),
                    ("Risk score", f"{probability * 100:.1f} / 100"),
                    ("Risk band", str(risk_band([probability])[0])),
                ]
            )
            st.caption(
                "Actual local model sensitivity: change in prediction versus replacing one input by its training reference. These are not additive SHAP values or causal effects."
            )
            st.dataframe(local_explanation(bundle, source).head(10))
            from src.optimization.preauthorization import evaluate_pre_authorization

            history = pd.read_csv(ROOT / "reports/gateway_history.csv")
            prospective = evaluate_pre_authorization(
                source.iloc[0], probability, c, history
            )
            st.caption(
                "Prospective prevention simulation: configured relative risk reductions are assumptions, not measured model treatment effects. Applies only before sending an authorization; retries remain blocked."
            )
            st.dataframe(financial_table(prospective))
            st.write(
                "Pre-authorization recommendation: monitor and offer a customer-confirmed alternative if risk is elevated; do not retry an unresolved authorization. Action-specific failure recovery requires a confirmed failure reason."
            )
        st.subheader("Global permutation importance")
        st.dataframe(pd.read_csv(ROOT / "reports/feature_importance.csv"))
        st.subheader("XGBoost TreeSHAP")
        st.caption(
            "Actual XGBoost contributions in log-odds; XGBoost may differ from the selected model."
        )
        st.dataframe(pd.read_csv(ROOT / "reports/shap_global.csv").head(20))
    elif page == "Recovery Opportunities":
        x = (
            d[d.payment_failed.eq(1)]
            .sort_values("incremental_net_revenue_paise", ascending=False)
            .copy()
        )
        x["priority"] = range(1, len(x) + 1)
        cols = [
            "priority",
            "transaction_id",
            "amount_paise",
            "failure_reason",
            "payment_gateway",
            "payment_method",
            "failure_risk_score",
            "recovery_probability",
            "expected_recovery_paise",
            "cost_paise",
            "net_recovery_paise",
            "incremental_net_revenue_paise",
            "recommended_action",
        ]
        st.dataframe(financial_table(x[cols].head(1000)), hide_index=True)
        st.download_button(
            "Download recovery queue CSV",
            x[cols].to_csv(index=False),
            "recovery_queue.csv",
            "text/csv",
        )
    elif page == "Optimization Engine":
        st.caption(
            "Maximize incremental margin-adjusted value over NO_ACTION, subject to eligibility and retry caps. Payment-method changes require customer confirmation."
        )
        actions = d.groupby("recommended_action").agg(
            transactions=("transaction_id", "size"),
            cost_paise=("cost_paise", "sum"),
            incremental_net_revenue_paise=("incremental_net_revenue_paise", "sum"),
        )
        st.dataframe(financial_table(actions))
        failed = d[d.payment_failed.eq(1)]
        if len(failed):
            tx = st.selectbox(
                "Inspect action alternatives", failed.transaction_id.head(200).tolist()
            )
            options = pd.read_parquet(
                ROOT / "data/processed/action_candidates.parquet",
                filters=[("transaction_id", "==", tx)],
            )
            st.dataframe(financial_table(options))
    elif page == "Scenario Simulator":
        st.warning(
            "SIMULATED / ESTIMATED. The allocation is a deterministic scenario, not live payment routing or a measured causal effect."
        )
        preset = st.selectbox("Scenario", list(PRESETS))
        r, g, m, n = PRESETS[preset]
        retry = st.slider("Retry eligible transactions (%)", 0, 100, int(r * 100)) / 100
        gateway = st.slider("Gateway switch (%)", 0, 100, int(g * 100)) / 100
        method = (
            st.slider("Payment-method recommendation (%)", 0, 100, int(m * 100)) / 100
        )
        notification = (
            st.slider("Customer notification (%)", 0, 100, int(n * 100)) / 100
        )
        maximum = st.slider("Maximum retry count", 0, 5, c["maximum_retries"])
        cost = st.number_input(
            "Retry cost (₹)", min_value=0.0, value=float(c["retry_cost"])
        )
        if st.button("Run scenario"):
            history = pd.read_csv(ROOT / "reports/gateway_history.csv")
            result, selected = simulate(
                d, c, history, retry, gateway, method, notification, maximum, cost
            )
            metric_row(
                [
                    ("Current failed GMV", inr(k["failed_gmv"])),
                    ("Current estimated leakage", inr(k["estimated_lost_revenue"])),
                ]
            )
            metric_row(
                [
                    ("Expected recovered GMV", inr(result["expected_recovered_gmv"])),
                    ("Intervention cost", inr(result["optimization_cost"])),
                    ("Incremental net revenue", inr(result["net_recovered_revenue"])),
                ]
            )
            st.write(
                {
                    key: value
                    for key, value in result.items()
                    if key
                    not in [
                        "expected_recovered_gmv",
                        "optimization_cost",
                        "net_recovered_revenue",
                    ]
                }
            )
            st.download_button(
                "Download allocation",
                selected.to_csv(index=False),
                "scenario_allocation.csv",
            )
        st.caption(
            "Preset report below uses the chronological test period only. Shares apply within each action’s eligible pool; duplicates are resolved to one action per transaction. Independent percentages can overlap, so totals are not additive."
        )
        presets = json.loads((ROOT / "reports/scenarios.json").read_text())
        preset_frame = pd.DataFrame(presets).T
        for money_col in [
            "expected_recovered_gmv",
            "optimization_cost",
            "net_recovered_revenue",
        ]:
            preset_frame[money_col] = preset_frame[money_col].map(inr)
        st.dataframe(preset_frame)
    elif page == "Customer Analytics":
        g = d.groupby("customer_id").agg(
            transactions=("transaction_id", "size"),
            failures=("payment_failed", "sum"),
            failure_rate=("payment_failed", "mean"),
            failed_gmv_paise=("failed_gmv_paise", "sum"),
            recovery_paise=("expected_recovery_paise", "sum"),
            lifetime_value_inr=("customer_lifetime_value", "max"),
        )
        repeated = g[g.failures >= 3]
        metric_row(
            [
                ("Repeat-failure customers", f"{len(repeated):,}"),
                ("Affected customer share", f"{len(repeated) / max(len(g), 1):.2%}"),
            ]
        )
        st.caption(
            "Repeated failures are a friction proxy, not a validated churn prediction."
        )
        st.dataframe(
            financial_table(
                repeated.sort_values("failed_gmv_paise", ascending=False).head(1000)
            )
        )
    elif page in ["Gateway Analytics", "Bank Analytics"]:
        dim = "payment_gateway" if page == "Gateway Analytics" else "bank"
        g = d.groupby(dim).agg(
            transactions=("transaction_id", "size"),
            failure_rate=("payment_failed", "mean"),
            gmv_paise=("amount_paise", "sum"),
            failed_gmv_paise=("failed_gmv_paise", "sum"),
            leakage_paise=("estimated_lost_revenue_paise", "sum"),
            average_latency_ms=("gateway_response_time_ms", "mean"),
            expected_recovery_rate=("recovery_probability", "mean"),
        )
        g["success_rate"] = 1 - g.failure_rate
        if dim == "payment_gateway":
            g = g.join(
                gateway_history(d).set_index(dim)[
                    ["success_ci_low", "success_ci_high", "eligible_for_ranking"]
                ]
            )
            g["technical_failure_rate"] = (
                d.failure_category.isin(
                    ["Technical Failure", "Gateway Failure", "Network Failure"]
                )
                .groupby(d[dim])
                .mean()
            )
        st.caption(
            "Minimum 100 observations for comparisons. Gateway intervals are 95% Wilson intervals. Provider labels and rankings are synthetic; unadjusted rates are not causal quality comparisons."
        )
        if (g.transactions < 100).any():
            st.warning(
                "Some groups have fewer than 100 observations; treat their estimates as unstable."
            )
        st.dataframe(financial_table(g))
        bar(d, dim, "estimated_lost_revenue_paise", "Estimated revenue exposure")
        st.dataframe(
            d[d.payment_failed.eq(1)]
            .groupby([dim, "failure_reason"])
            .size()
            .rename("failures")
            .reset_index()
        )
    else:
        search = st.text_input("Transaction or customer ID")
        view = d
        if search:
            view = view[
                view.transaction_id.str.contains(search, regex=False)
                | view.customer_id.str.contains(search, regex=False)
            ]
        st.caption(
            f"{len(view):,} matching transactions. Download up to 50,000 rows; money columns ending in _paise are integer paise."
        )
        st.dataframe(view.head(1000), hide_index=True)
        st.download_button(
            "Download filtered CSV",
            view.head(50000).to_csv(index=False),
            "transactions.csv",
            "text/csv",
        )
