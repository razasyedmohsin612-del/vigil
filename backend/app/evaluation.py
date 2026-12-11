"""Measure how well the detector finds labelled malicious user-days.

Labels are read ONLY here, to score predictions. The Isolation Forest is re-fitted
inside each cross-validation fold using training-fold features only.
"""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold

from app.config import ALERT_THRESHOLD, ML_WEIGHT
from app.features import FEATURES, build_user_days
from app.ml import AnomalyModel
from app.scoring import rule_frame


def _at_threshold(y: np.ndarray, pred: np.ndarray) -> dict:
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        "precision": round(precision_score(y, pred, zero_division=0), 3),
        "recall": round(recall_score(y, pred, zero_division=0), 3),
        "f1": round(f1_score(y, pred, zero_division=0), 3),
        "tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn),
    }


def run_evaluation(events: pd.DataFrame, labels: pd.DataFrame, seed: int = 42, n_splits: int = 5) -> dict:
    feats = build_user_days(events)
    keys = pd.DataFrame({
        "user_id": feats.index.get_level_values(0),
        "date": [str(d) for d in feats.index.get_level_values(1)],
    })
    lab = labels.copy()
    lab["date"] = lab["date"].astype(str)
    merged = keys.merge(lab, on=["user_id", "date"], how="left", validate="one_to_one")
    if merged["label"].isna().any():
        raise ValueError("Some user-days have no ground-truth label")
    y = merged["label"].astype(int).to_numpy()
    scenario = merged["scenario"].fillna("").to_numpy()

    rules = rule_frame(feats)
    rule_pts = rules["rule_points"].to_numpy(dtype=float)
    X = feats[FEATURES].to_numpy()

    # Out-of-fold ML percentiles: each day is scored by a model that never saw it
    oof_pct = np.zeros(len(y))
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    for train_idx, test_idx in skf.split(X, y):
        model = AnomalyModel.fit(X[train_idx], seed=seed)
        oof_pct[test_idx] = model.percentile(X[test_idx])

    combined = np.minimum(100.0, rule_pts + ML_WEIGHT * oof_pct)
    rules_pred = (rule_pts >= ALERT_THRESHOLD).astype(int)
    ml_pred = (oof_pct >= 0.95).astype(int)
    combined_pred = (combined >= ALERT_THRESHOLD).astype(int)

    by_scenario = {}
    for name in sorted(set(scenario) - {""}):
        mask = scenario == name
        by_scenario[name] = {"positives": int(mask.sum()),
                             "detected": int(combined_pred[mask].sum()),
                             "recall": round(float(combined_pred[mask].mean()), 3)}

    return {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "dataset": {
            "user_days": int(len(y)),
            "malicious_user_days": int(y.sum()),
            "scenarios": by_scenario,
        },
        "protocol": (f"{n_splits}-fold stratified cross-validation. The Isolation Forest is "
                     "fitted on training folds only. Labels are used only for scoring."),
        "threshold_free": {
            name: {"roc_auc": round(float(roc_auc_score(y, s)), 3),
                   "average_precision": round(float(average_precision_score(y, s)), 3)}
            for name, s in {
                "rules_only": rule_pts,
                "ml_only": oof_pct,
                "combined": combined,
            }.items()
        },
        "at_threshold": {
            "alert_threshold": ALERT_THRESHOLD,
            "rules_only": _at_threshold(y, rules_pred),
            "ml_only_top5pct": _at_threshold(y, ml_pred),
            "combined": _at_threshold(y, combined_pred),
        },
        "caveats": [
            "The data is synthetic. Results show the pipeline works, not real-world accuracy.",
            "The rules were written around the same signals the generator produces, so rule "
            "scores are optimistic. Treat them as a pipeline check.",
            "ML-only precision is low at the top-5% cut-off. This is why the ML layer adds at most "
            "ML_WEIGHT points and cannot raise an alert alone.",
            "Only a few dozen user-days are malicious, so precision and recall vary a lot between runs.",
            "Re-run the evaluation on real labelled logs before relying on any number here.",
        ],
    }
