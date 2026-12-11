"""Combine rule findings and the ML percentile into one explainable risk score."""
from __future__ import annotations

from dataclasses import asdict

import numpy as np
import pandas as pd

from app.config import ALERT_THRESHOLD, ML_WEIGHT
from app.features import FEATURES, baseline_for, zscore
from app.rules import Finding, capped_rule_points, evaluate_rules

ML_REASON_PERCENTILE = 0.95  # only explain the ML layer when it is in the top 5%


def severity_for(score: float) -> str:
    if score >= 80:
        return "critical"
    if score >= ALERT_THRESHOLD:
        return "high"
    if score >= 40:
        return "medium"
    return "low"


def rule_frame(feats: pd.DataFrame) -> pd.DataFrame:
    """Rule points and findings for every user-day, using expanding personal baselines.

    Baseline for a day uses only that user's EARLIER days, so there is no look-ahead.
    """
    rows = []
    for uid, hist in feats.groupby(level="user_id", sort=False):
        hist = hist.sort_index(level="day")
        for i, (idx, row) in enumerate(hist.iterrows()):
            base = baseline_for(hist.iloc[:i][FEATURES]) if i else None
            f = {k: float(row[k]) for k in FEATURES}
            findings = evaluate_rules(f, base)
            rows.append({
                "user_id": idx[0], "day": idx[1],
                "rule_points": capped_rule_points(findings),
                "findings": findings,
                "baseline": base,
            })
    out = pd.DataFrame(rows).set_index(["user_id", "day"])
    return out.reindex(feats.index)


def deviation_summary(features: dict[str, float], base: dict | None, top: int = 3) -> str:
    if not base:
        return ""
    z = {k: zscore(features[k], base[k]) for k in FEATURES}
    best = sorted(z.items(), key=lambda kv: -abs(kv[1]))[:top]
    return ", ".join(f"{k.replace('_', ' ')} {v:+.1f}σ" for k, v in best if abs(v) >= 1)


def build_score(features: dict[str, float], findings: list[Finding], base: dict | None,
                ml_percentile: float) -> dict:
    rule_points = capped_rule_points(findings)
    ml_points = round(ML_WEIGHT * float(ml_percentile), 1)
    risk = round(min(100.0, rule_points + ml_points), 1)

    reasons = [asdict(x) for x in findings]
    if ml_percentile >= ML_REASON_PERCENTILE:
        dev = deviation_summary(features, base)
        top = max(0.1, 100 * (1 - ml_percentile))  # never say "top 0%"
        msg = f"Isolation Forest ranks this day in the top {top:.1f}% most unusual"
        if dev:
            msg += f" (largest deviations: {dev})"
        reasons.append({"rule": "ml_anomaly", "points": ml_points, "message": msg, "source": "ml"})

    return {
        "risk_score": risk,
        "rule_points": rule_points,
        "ml_percentile": round(float(ml_percentile), 4),
        "severity": severity_for(risk),
        "reasons": reasons,
    }


def ml_percentiles(model, X: np.ndarray) -> np.ndarray:
    if model is None or len(X) == 0:
        return np.zeros(len(X))
    return model.percentile(X)
