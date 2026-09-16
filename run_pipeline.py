"""Reproduce all data, models, SQL analytics and reports."""

import json
import logging
from dotenv import load_dotenv
from src.utils.common import ROOT, config, setup_logging
from src.data_generation.generator import generate, corrupt
from src.data_cleaning.cleaner import clean, quality
from src.features.engineering import features
from src.ml.model import train
from src.ml.monitoring import monitor
from src.revenue.economics import calculate
from src.database.store import load
from src.analytics.queries import execute_queries
from src.analytics.reporting import report
from src.simulation.scenarios import simulate, PRESETS


def main():
    load_dotenv(ROOT / ".env")
    setup_logging()
    c = config()
    logging.info("Pipeline start: %s", c["dataset_size"])
    try:
        for path in [
            "data/raw",
            "data/staging",
            "data/processed",
            "data/sample",
            "models",
            "reports",
            "logs",
        ]:
            (ROOT / path).mkdir(parents=True, exist_ok=True)
        logging.info("Dataset generation")
        raw = corrupt(generate(c), c)
        raw.to_parquet(ROOT / "data/raw/transactions.parquet", index=False)
        raw.drop_duplicates("transaction_id").to_parquet(
            ROOT / "data/staging/transactions.parquet", index=False
        )
        before = quality(raw, c)
        logging.info("Data cleaning")
        d, quarantine = clean(raw, c)
        quarantine.to_parquet(ROOT / "data/staging/quarantine.parquet", index=False)
        after = quality(d, c)
        d.to_parquet(ROOT / "data/processed/clean.parquet", index=False)
        d = features(d)
        d.to_parquet(ROOT / "data/processed/features.parquet", index=False)
        logging.info("Model training and evaluation")
        d, metrics, bundle = train(d, c)
        logging.info("Revenue leakage calculation and optimization")
        d, options, history = calculate(d, c)
        d.to_parquet(ROOT / "data/processed/analytics.parquet", index=False)
        options.to_parquet(
            ROOT / "data/processed/action_candidates.parquet", index=False
        )
        history.to_csv(ROOT / "reports/gateway_history.csv", index=False)
        d.sample(min(5000, len(d)), random_state=42).to_csv(
            ROOT / "data/sample/transactions.csv", index=False
        )
        logging.info("Database loading")
        db = load(d, c)
        execute_queries(db)
        logging.info("Analytics and monitoring")
        drift, performance = monitor(d)
        drift.to_csv(ROOT / "reports/feature_drift.csv", index=False)
        performance.to_csv(ROOT / "reports/model_monitoring.csv", index=False)
        quality_report = {"raw": before, "clean": after}
        (ROOT / "reports/quality.json").write_text(json.dumps(quality_report, indent=2))
        k = report(d, metrics, quality_report)
        # Presets apply to forward holdout only, using training-period gateway history.
        scenarios = {
            name: simulate(d[d.evaluation_partition == "Test"], c, history, *shares)[0]
            for name, shares in PRESETS.items()
        }
        (ROOT / "reports/scenarios.json").write_text(json.dumps(scenarios, indent=2))
        logging.info("Pipeline complete: %s", json.dumps(k))
    except Exception:
        logging.exception("Pipeline failed")
        raise


if __name__ == "__main__":
    main()
