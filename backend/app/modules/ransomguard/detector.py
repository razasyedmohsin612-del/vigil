"""RansomGuard explainable ransomware behavior detector.

Analyzes bursts of observable file-system activity (modifications, renames,
deletions, suspicious extensions, and canary hits) within a short time window
while filtering out ordinary legitimate file-system noise.
"""
from __future__ import annotations

import datetime as dt

from app.core.config import ALERT_THRESHOLD, SUSPICIOUS_EXTENSIONS
from app.modules.insider_threat.scoring import severity_for
from app.schemas import EventIn

_NOISE_EXTENSIONS = {".tmp", ".swp", ".part", ".ds_store"}
_WINDOW_SECONDS = 60


def _is_noise(ev: EventIn) -> bool:
    ext = (ev.file_ext or "").lower()
    res = (ev.resource or "").lower()
    return ext in _NOISE_EXTENSIONS or res.endswith(".ds_store") or res.startswith("~$")


def evaluate_ransomguard_batch(events: list[EventIn]) -> dict:
    """Evaluate a batch of endpoint file-system events for ransomware behavior."""
    fs_events = [
        e for e in events
        if e.event_type in {"file_create", "file_modify", "file_rename", "file_delete", "canary_hit"}
        and not _is_noise(e)
    ]
    if not fs_events:
        return {"risk_score": 0.0, "severity": "low", "triggered": False, "reasons": []}

    timestamps = [
        e.timestamp.astimezone(dt.timezone.utc).replace(tzinfo=None) if e.timestamp.tzinfo else e.timestamp
        for e in fs_events
    ]
    latest = max(timestamps)
    window_start = latest - dt.timedelta(seconds=_WINDOW_SECONDS)
    window_events = [e for e, ts in zip(fs_events, timestamps) if ts >= window_start]

    modifies = sum(1 for e in window_events if e.event_type == "file_modify")
    renames = sum(1 for e in window_events if e.event_type == "file_rename")
    deletes = sum(1 for e in window_events if e.event_type == "file_delete")
    canary_hits = sum(1 for e in window_events if e.event_type == "canary_hit")
    suspicious_ext = sum(
        1 for e in window_events
        if e.event_type in {"file_create", "file_modify", "file_rename"}
        and (e.file_ext or "").lower() in SUSPICIOUS_EXTENSIONS
    )

    points = 0.0
    reasons: list[dict] = []

    if canary_hits >= 1:
        points += 60.0
        reasons.append({
            "source": "ransomguard",
            "rule": "canary_file_tamper",
            "points": 60.0,
            "message": f"RansomGuard: {canary_hits} canary-file hit(s) detected in protected folder",
        })

    if suspicious_ext >= 5:
        points += 45.0
        reasons.append({
            "source": "ransomguard",
            "rule": "suspicious_extension_burst",
            "points": 45.0,
            "message": f"RansomGuard: {suspicious_ext} files changed to ransomware-like extensions in {_WINDOW_SECONDS}s",
        })

    if renames >= 10:
        points += 30.0
        reasons.append({
            "source": "ransomguard",
            "rule": "rapid_rename_burst",
            "points": 30.0,
            "message": f"RansomGuard: {renames} rapid file renames in {_WINDOW_SECONDS}s",
        })

    if modifies >= 15:
        points += 25.0
        reasons.append({
            "source": "ransomguard",
            "rule": "rapid_modify_burst",
            "points": 25.0,
            "message": f"RansomGuard: {modifies} rapid file modifications in {_WINDOW_SECONDS}s",
        })

    if deletes >= 10:
        points += 25.0
        reasons.append({
            "source": "ransomguard",
            "rule": "rapid_delete_burst",
            "points": 25.0,
            "message": f"RansomGuard: {deletes} rapid file deletions in {_WINDOW_SECONDS}s",
        })

    score = min(100.0, round(points, 1))
    sev = severity_for(score)
    return {
        "risk_score": score,
        "severity": sev,
        "triggered": score >= ALERT_THRESHOLD,
        "reasons": reasons,
    }
