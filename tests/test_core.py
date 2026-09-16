"""Behavioral checks for data integrity, economics and constraints."""

import numpy as np
import pandas as pd
import pytest
from sqlalchemy import text
from src.utils.common import config, paise, multiply, inr
from src.data_generation.generator import generate, corrupt, METHODS
from src.data_cleaning.cleaner import clean, quality
from src.features.engineering import features, FEATURES
from src.optimization.engine import (
    candidates,
    choose,
    gateway_history,
    recovery_probability,
)
from src.revenue.economics import calculate, kpis
from src.simulation.scenarios import simulate
from src.ml.model import risk_band
from src.ml.monitoring import psi
from src.database.store import load


@pytest.fixture(scope="module")
def cfg():
    return {**config(), "dataset_size": 3000}


@pytest.fixture(scope="module")
def original(cfg):
    return generate(cfg)


@pytest.fixture(scope="module")
def data(original):
    return features(original)


@pytest.fixture(scope="module")
def hist(data):
    return gateway_history(data)


@pytest.fixture(scope="module")
def opts(data, cfg, hist):
    return candidates(data, cfg, hist)


def test_reproducible(original, cfg):
    pd.testing.assert_frame_equal(original, generate(cfg))


def test_unique_ids(original):
    assert original.transaction_id.is_unique


def test_weighted_distribution(original):
    assert 0.43 < original.payment_method.eq("UPI").mean() < 0.55


def test_all_methods(original):
    assert set(METHODS) == set(original.payment_method)


def test_long_tail(original):
    assert (
        original.transaction_amount.quantile(0.99)
        > 5 * original.transaction_amount.median()
    )


def test_history_no_current_target(original):
    d = original.sort_values(["transaction_timestamp", "transaction_id"])
    expected = d.groupby("customer_id").payment_failed.cumsum() - d.payment_failed
    assert np.array_equal(expected, d.customer_previous_failures)


def test_history_counts(original):
    assert (
        original.customer_previous_failures + original.customer_previous_successes
        == original.customer_transaction_count
    ).all()


def test_corruption(original, cfg):
    r = corrupt(original, cfg)
    assert r.transaction_id.duplicated().any()
    assert r.isna().any().any()
    assert (r.transaction_amount < 0).any()


def test_quality_improves(original, cfg):
    r = corrupt(original, cfg)
    c, q = clean(r, cfg)
    assert quality(c, cfg)["quality_score"] > quality(r, cfg)["quality_score"]
    assert len(q) > 0


def test_clean_amounts(original, cfg):
    d, _ = clean(corrupt(original, cfg), cfg)
    assert d.transaction_amount.gt(0).all()


def test_clean_dates(original, cfg):
    d, _ = clean(corrupt(original, cfg), cfg)
    assert d.transaction_timestamp.max() < pd.Timestamp("2026-01-01")


def test_feature_allowlist():
    assert not set(FEATURES) & {
        "failure_reason",
        "payment_failed",
        "transaction_status",
        "gateway_response_time_ms",
        "authentication_time_ms",
        "network_latency_ms",
        "recommended_action",
    }


def test_paise_exact():
    assert paise("0.29") == 29 and multiply(101, "0.5") == 51


def test_inr_format():
    assert inr(125000, False) == "₹1,25,000.00"


@pytest.mark.parametrize(
    "p,band",
    [
        (0, "Very Low"),
        (0.2, "Very Low"),
        (0.20001, "Low"),
        (0.4, "Low"),
        (0.6, "Medium"),
        (0.8, "High"),
        (1, "Critical"),
    ],
)
def test_risk_boundaries(p, band):
    assert risk_band([p])[0] == band


def test_probability_bounds(data, cfg, hist):
    for a in ["NO_ACTION", "RETRY_NOW", "CHANGE_GATEWAY", "MANUAL_REVIEW"]:
        assert ((p := recovery_probability(data, cfg, a, hist)) >= 0).all() and (
            p <= 1
        ).all()


def test_retry_cap(opts, cfg):
    assert not opts[
        (opts.retry_count >= cfg["maximum_retries"])
        & opts.action.isin(["RETRY_NOW", "RETRY_LATER", "CHANGE_GATEWAY"])
    ].eligible.any()


def test_no_fraud_auto_retry(opts):
    assert not opts[
        (opts.failure_category == "Fraud/Risk Decline")
        & opts.action.isin(["RETRY_NOW", "RETRY_LATER", "CHANGE_GATEWAY"])
    ].eligible.any()


def test_customer_action(opts):
    assert opts[opts.action == "CHANGE_PAYMENT_METHOD"].customer_action_required.all()


def test_choose_positive(opts):
    best = choose(opts)
    assert (
        best.transaction_id.is_unique and best.incremental_net_revenue_paise.ge(0).all()
    )


def test_best_feasible_value(opts):
    best = choose(opts).set_index("transaction_id")
    expected = (
        opts[opts.eligible]
        .groupby("transaction_id")
        .incremental_net_revenue_paise.max()
    )
    assert (
        best.incremental_net_revenue_paise.sort_index() == expected.sort_index()
    ).all()


def test_economic_reconciliation(data, cfg):
    d, _, _ = calculate(data, cfg)
    k = kpis(d)
    assert abs(k["total_gmv"] - k["successful_gmv"] - k["failed_gmv"]) < 0.01
    assert k["estimated_lost_revenue"] < k["failed_gmv"]
    assert (d.net_recovery_paise == d.expected_recovery_paise - d.cost_paise).all()


def test_zero_scenario(data, cfg, hist):
    result, selected = simulate(data, cfg, hist, 0, 0, 0, 0)
    assert result["transactions_targeted"] == 0 and result["roi"] is None


def test_scenario_dedup(data, cfg, hist):
    result, selected = simulate(data, cfg, hist, 1, 1, 1, 1)
    assert selected.transaction_id.is_unique
    assert len(selected) <= data.payment_failed.sum()


def test_scenario_invalid_share(data, cfg, hist):
    with pytest.raises(ValueError):
        simulate(data, cfg, hist, 1.1)


def test_scenario_cost_changes_value(data, cfg, hist):
    cheap, _ = simulate(data, cfg, hist, 1, 0, 0, 0, retry_cost=0)
    costly, _ = simulate(data, cfg, hist, 1, 0, 0, 0, retry_cost=1000)
    assert cheap["net_recovered_revenue"] >= costly["net_recovered_revenue"]


def test_psi_identical():
    assert psi(np.arange(100), np.arange(100)) == 0


def test_psi_boolean():
    assert np.isfinite(psi(np.array([True, False] * 20), np.array([True] * 40)))


def test_gateway_ci(hist):
    assert (
        hist.success_ci_low <= hist.success_ci_high
    ).all() and hist.success_ci_low.ge(0).all()


def test_database_roundtrip(data, cfg, tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///" + str(tmp_path / "test.db"))
    d, _, _ = calculate(data, cfg)
    d["failure_risk_score"] = 20.0
    d["risk_level"] = "Very Low"
    e = load(d, cfg)
    with e.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM transactions")).scalar() == len(
            d
        )
        assert conn.execute(text("PRAGMA foreign_keys")).scalar() == 1
        assert conn.execute(
            text("SELECT SUM(amount_paise) FROM transactions")
        ).scalar() == int(d.amount_paise.sum())


def test_bank_dimension_sample_guard(data):
    h = gateway_history(data.head(10))
    assert not h.eligible_for_ranking.any()


def test_missing_schema_column(original, cfg):
    report = quality(original.drop(columns="transaction_id"), cfg)
    assert report["schema_violations"] == 1
    assert report["quality_score"] == 0


def test_invalid_target_quality(original, cfg):
    invalid = original.copy()
    invalid.loc[0, "payment_failed"] = 9
    assert quality(invalid, cfg)["schema_violations"] == 1


def test_preauthorization_blocks_retry(data, cfg, hist):
    from src.optimization.preauthorization import evaluate_pre_authorization

    table = evaluate_pre_authorization(data.iloc[0], 0.8, cfg, hist)
    assert not table[table.action.isin(["RETRY_NOW", "RETRY_LATER"])].eligible.any()
    assert table.selected.sum() == 1
    assert table.loc[table.selected, "incremental_net_revenue_paise"].iloc[0] >= 0


def test_preauthorization_zero_risk(data, cfg, hist):
    from src.optimization.preauthorization import evaluate_pre_authorization

    table = evaluate_pre_authorization(data.iloc[0], 0, cfg, hist)
    assert table.loc[table.selected, "action"].iloc[0] == "NO_ACTION"
