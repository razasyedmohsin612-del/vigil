"""Turn raw events into one feature row per user per day, and compute personal baselines.

Only the event stream is used here. Labels are never read by this module.
"""
from __future__ import annotations

import pandas as pd

from app.config import (
    AFTER_HOURS_END,
    AFTER_HOURS_START,
    MIN_BASELINE_DAYS,
    SENSITIVE_AUTHORIZED_DEPTS,
    SUSPICIOUS_EXTENSIONS,
)

FEATURES = [
    "logons",
    "after_hours_logons",
    "unfamiliar_devices",
    "unauthorized_sensitive_access",
    "downloads_mb",
    "external_transfer_mb",
    "file_modifies",
    "file_renames",
    "suspicious_ext_changes",
    "canary_hits",
]
MIN_DAYS_FOR_DEVICE_NOVELTY = 3


def build_user_days(events: pd.DataFrame) -> pd.DataFrame:
    """events: columns from the Event model. Returns one row per (user_id, day)."""
    cols = ["user_id", "day", "department", "role", *FEATURES]
    if events.empty:
        return pd.DataFrame(columns=cols).set_index(["user_id", "day"])

    ev = events.copy()
    ev["timestamp"] = pd.to_datetime(ev["timestamp"])
    ev["day"] = ev["timestamp"].dt.date
    ev["hour"] = ev["timestamp"].dt.hour
    ev = ev.sort_values(["user_id", "timestamp"])

    et = ev["event_type"]
    is_logon = et.isin(["logon", "device_connect"])
    after_hours = (ev["hour"] < AFTER_HOURS_START) | (ev["hour"] >= AFTER_HOURS_END)
    unauthorized_sensitive = (
        (et == "file_access")
        & (ev["sensitivity"] == "sensitive")
        & (~ev["department"].isin(SENSITIVE_AUTHORIZED_DEPTS))
    )
    suspicious_ext = ev["file_ext"].str.lower().isin(SUSPICIOUS_EXTENSIONS)

    ev["_logon"] = (et == "logon").astype(int)
    ev["_after"] = (is_logon & (et == "logon") & after_hours).astype(int)
    ev["_unauth"] = unauthorized_sensitive.astype(int)
    ev["_dl"] = ev["size_mb"].where(et == "download", 0.0)
    ev["_ext_mb"] = ev["size_mb"].where(et == "external_transfer", 0.0)
    ev["_mod"] = (et == "file_modify").astype(int)
    ev["_ren"] = (et == "file_rename").astype(int)
    ev["_susp"] = ((et.isin(["file_modify", "file_rename"])) & suspicious_ext).astype(int)
    ev["_canary"] = (et == "canary_hit").astype(int)

    agg = ev.groupby(["user_id", "day"]).agg(
        department=("department", "last"),
        role=("role", "last"),
        logons=("_logon", "sum"),
        after_hours_logons=("_after", "sum"),
        unauthorized_sensitive_access=("_unauth", "sum"),
        downloads_mb=("_dl", "sum"),
        external_transfer_mb=("_ext_mb", "sum"),
        file_modifies=("_mod", "sum"),
        file_renames=("_ren", "sum"),
        suspicious_ext_changes=("_susp", "sum"),
        canary_hits=("_canary", "sum"),
    ).reset_index()

    novel = _unfamiliar_devices(ev)
    agg["unfamiliar_devices"] = [novel.get((u, d), 0) for u, d in zip(agg["user_id"], agg["day"])]
    agg = agg.set_index(["user_id", "day"])
    agg[FEATURES] = agg[FEATURES].astype(float).round(3)
    return agg[["department", "role", *FEATURES]]


def _unfamiliar_devices(ev: pd.DataFrame) -> dict[tuple, int]:
    """Map (user_id, day) -> number of devices never seen for that user before that day.

    Novelty only counts once the user has MIN_DAYS_FOR_DEVICE_NOVELTY earlier active
    days, so a brand-new account does not alert on every device it touches.
    """
    counts: dict[tuple, int] = {}
    dev = ev[ev["event_type"].isin(["logon", "device_connect"]) & (ev["device_id"] != "")]
    for uid, uev in ev.groupby("user_id"):
        days = sorted(uev["day"].unique())
        user_dev = dev[dev["user_id"] == uid]
        seen: set[str] = set()
        for i, day in enumerate(days):
            devices = set(user_dev.loc[user_dev["day"] == day, "device_id"])
            if i >= MIN_DAYS_FOR_DEVICE_NOVELTY:
                counts[(uid, day)] = len(devices - seen)
            seen |= devices
    return counts


def baseline_for(history: pd.DataFrame) -> dict[str, dict[str, float]] | None:
    """Mean and std of each feature over prior days, or None if too little history."""
    if len(history) < MIN_BASELINE_DAYS:
        return None
    stats = {}
    for f in FEATURES:
        mean = float(history[f].mean())
        std = float(history[f].std(ddof=0) or 0.0)
        # floor keeps z-scores sane when a user's history is very flat
        stats[f] = {"mean": mean, "std": max(std, 0.5 + 0.1 * abs(mean))}
    return stats


def zscore(value: float, stat: dict[str, float]) -> float:
    return (value - stat["mean"]) / stat["std"]
