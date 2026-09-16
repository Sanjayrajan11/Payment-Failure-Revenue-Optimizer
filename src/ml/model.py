"""Leakage-safe chronological evaluation, model selection and actual explanations."""

import os
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
    brier_score_loss,
)
from sklearn.inspection import permutation_importance
from sklearn.calibration import calibration_curve
from xgboost import XGBClassifier
from src.features.engineering import FEATURES, NUMERIC, CATEGORICAL
from src.utils.common import ROOT


def risk_band(p):
    """Map continuous probabilities to configured inclusive upper risk boundaries."""
    from src.utils.common import config

    values = np.asarray(p, dtype=float)
    if np.any((values < 0) | (values > 1)):
        raise ValueError("Probabilities must be in [0, 1]")
    return np.asarray(["Very Low", "Low", "Medium", "High", "Critical"])[
        np.searchsorted(config()["risk_thresholds"], values * 100, side="left")
    ]


def preprocess():
    return ColumnTransformer(
        [
            (
                "numeric",
                Pipeline(
                    [
                        ("fill", SimpleImputer(strategy="median")),
                        ("scale", StandardScaler()),
                    ]
                ),
                NUMERIC,
            ),
            (
                "category",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                CATEGORICAL,
            ),
        ]
    )


def evaluate(y, p, threshold):
    yhat = p >= threshold
    return dict(
        accuracy=accuracy_score(y, yhat),
        precision=precision_score(y, yhat, zero_division=0),
        recall=recall_score(y, yhat),
        f1=f1_score(y, yhat),
        roc_auc=roc_auc_score(y, p),
        pr_auc=average_precision_score(y, p),
        brier=brier_score_loss(y, p),
        confusion_matrix=confusion_matrix(y, yhat).tolist(),
    )


def train(d, c):
    n = len(d)
    a = int(n * 0.7)
    b = int(n * 0.85)
    train = (
        d.iloc[:a]
        .sample(min(a, c["model"]["training_rows"]), random_state=c["random_seed"])
        .sort_index()
    )
    val = d.iloc[a:b]
    test = d.iloc[b:]
    estimators = {
        "Logistic Regression": LogisticRegression(max_iter=500),
        "Random Forest": RandomForestClassifier(
            n_estimators=c["model"]["random_forest_trees"],
            max_depth=12,
            min_samples_leaf=80,
            n_jobs=2,
            random_state=c["random_seed"],
        ),
        "XGBoost": XGBClassifier(
            n_estimators=c["model"]["xgboost_trees"],
            max_depth=4,
            learning_rate=0.06,
            subsample=0.85,
            colsample_bytree=0.9,
            n_jobs=2,
            random_state=c["random_seed"],
            eval_metric="logloss",
        ),
    }
    rows = []
    fitted = {}
    validation = []
    for name, est in estimators.items():
        model = Pipeline([("pre", preprocess()), ("model", est)])
        model.fit(train[FEATURES], train.payment_failed)
        vp = model.predict_proba(val[FEATURES])[:, 1]
        thresholds = np.arange(0.08, 0.61, 0.02)
        threshold = float(
            max(thresholds, key=lambda t: f1_score(val.payment_failed, vp >= t))
        )
        fitted[name] = model
        validation.append(
            (average_precision_score(val.payment_failed, vp), name, threshold)
        )
    _, winner, threshold = max(validation)
    calibration = []
    for _, name, t in validation:
        model = fitted[name]
        tp = model.predict_proba(test[FEATURES])[:, 1]
        row = {
            "model": name,
            "threshold": t,
            "validation_pr_auc": next(v[0] for v in validation if v[1] == name),
            "selected": name == winner,
            **evaluate(test.payment_failed, tp, t),
        }
        rows.append(row)
        truth, pred = calibration_curve(
            test.payment_failed, tp, n_bins=10, strategy="quantile"
        )
        calibration.extend(
            {"model": name, "predicted": float(p), "observed": float(y)}
            for p, y in zip(pred, truth)
        )
    pd.DataFrame(rows).to_csv(ROOT / "reports/model_metrics.csv", index=False)
    pd.DataFrame(calibration).to_csv(ROOT / "reports/calibration.csv", index=False)
    model = fitted[winner]
    sample = test.sample(min(2000, len(test)), random_state=c["random_seed"])
    imp = permutation_importance(
        model,
        sample[FEATURES],
        sample.payment_failed,
        n_repeats=3,
        random_state=c["random_seed"],
        scoring="average_precision",
        n_jobs=1,
    )
    pd.DataFrame(
        {
            "feature": FEATURES,
            "importance": imp.importances_mean,
            "std": imp.importances_std,
        }
    ).sort_values("importance", ascending=False).to_csv(
        ROOT / "reports/feature_importance.csv", index=False
    )
    # Explain XGBoost margin directly with TreeSHAP; do not mislabel it as winner explanation.
    import shap

    xm = fitted["XGBoost"]
    z = xm["pre"].transform(sample[FEATURES].head(100))
    ex = shap.TreeExplainer(xm["model"])
    sv = ex.shap_values(z)
    names = xm["pre"].get_feature_names_out()
    pd.DataFrame(
        {"feature": names, "mean_absolute_shap_log_odds": np.abs(sv).mean(axis=0)}
    ).sort_values("mean_absolute_shap_log_odds", ascending=False).to_csv(
        ROOT / "reports/shap_global.csv", index=False
    )
    np.savez_compressed(
        ROOT / "models/shap_sample.npz",
        values=sv,
        base_value=ex.expected_value,
        data=z,
        feature_names=names,
    )
    bundle = {
        "model": model,
        "name": winner,
        "threshold": threshold,
        "features": FEATURES,
        "reference": train[FEATURES].sample(
            min(1000, len(train)), random_state=c["random_seed"]
        ),
        "split": {
            "train_end": str(d.iloc[a - 1].transaction_timestamp),
            "validation_end": str(d.iloc[b - 1].transaction_timestamp),
            "training_sample": len(train),
            "validation_rows": len(val),
            "test_rows": len(test),
        },
    }
    path = ROOT / os.getenv("MODEL_PATH", "models/failure_model.joblib")
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, path)
    joblib.dump(xm, ROOT / "models/xgboost_explainer.joblib")
    d = d.copy()
    d["failure_risk_score"] = model.predict_proba(d[FEATURES])[:, 1] * 100
    d["risk_level"] = risk_band(d.failure_risk_score / 100)
    d["evaluation_partition"] = np.where(
        np.arange(n) < a, "Train", np.where(np.arange(n) < b, "Validation", "Test")
    )
    (ROOT / "reports/model_split.json").write_text(
        json.dumps(bundle["split"], indent=2)
    )
    return d, rows, bundle


def local_explanation(bundle, row):
    model = bundle["model"]
    reference = bundle["reference"]
    p = float(model.predict_proba(row[FEATURES])[:, 1][0])
    rows = []
    for f in FEATURES:
        changed = row[FEATURES].copy()
        changed[f] = (
            reference[f].median() if f in NUMERIC else reference[f].mode().iloc[0]
        )
        rows.append(
            {
                "feature": f,
                "probability_difference": p
                - float(model.predict_proba(changed)[:, 1][0]),
            }
        )
    return pd.DataFrame(rows).sort_values(
        "probability_difference", key=abs, ascending=False
    )
