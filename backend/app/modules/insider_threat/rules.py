"""Explainable detection rules. Each rule returns a Finding with a plain-English reason.

Rules are pure functions of one user-day's features plus that user's personal baseline
(or None while the user has too little history). They never see labels.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.config import (
    AFTER_HOURS_END,
    AFTER_HOURS_START,
    BULK_DOWNLOAD_MB,
    EXTERNAL_TRANSFER_MB,
    ZSCORE_ALERT,
)
from app.features import zscore

RULE_CAP = 70  # rules alone cannot exceed this; the ML layer adds the rest


@dataclass(frozen=True)
class Finding:
    rule: str
    points: float
    message: str
    source: str = "rule"


def evaluate_rules(f: dict[str, float], base: dict | None) -> list[Finding]:
    out: list[Finding] = []

    n = int(f["after_hours_logons"])
    if n >= 1:
        out.append(Finding("after_hours_logon", 15,
                           f"{n} logon(s) outside {AFTER_HOURS_START:02d}:00-{AFTER_HOURS_END:02d}:00"))

    n = int(f["unfamiliar_devices"])
    if n >= 1:
        out.append(Finding("unfamiliar_device", 15,
                           f"Connected {n} device(s) never seen for this user before"))

    n = int(f["unauthorized_sensitive_access"])
    if n >= 3:
        out.append(Finding("unauthorized_sensitive_access", 20,
                           f"Read sensitive resources {n} times outside authorised departments"))
    elif n >= 1:
        out.append(Finding("unauthorized_sensitive_access", 8,
                           f"Read sensitive resources {n} time(s) outside authorised departments"))

    mb = f["downloads_mb"]
    z = zscore(mb, base["downloads_mb"]) if base else None
    if mb >= BULK_DOWNLOAD_MB or (z is not None and z >= ZSCORE_ALERT):
        detail = f"Downloaded {mb:.0f} MB"
        if base:
            detail += f" ({z:+.1f} std devs vs. personal average of {base['downloads_mb']['mean']:.0f} MB)"
        out.append(Finding("bulk_download", 25, detail))

    mb = f["external_transfer_mb"]
    if mb >= EXTERNAL_TRANSFER_MB:
        out.append(Finding("external_transfer", 25,
                           f"Transferred {mb:.0f} MB to an external destination"))

    n = int(f["suspicious_ext_changes"])
    if n >= 20:
        out.append(Finding("ransomware_pattern", 30,
                           f"{n} file changes with ransomware-style extensions"))

    n = int(f["file_modifies"])
    z = zscore(f["file_modifies"], base["file_modifies"]) if base else None
    if n >= 100 and ((z is not None and z >= ZSCORE_ALERT) or (base is None and n >= 150)):
        out.append(Finding("mass_file_modification", 20,
                           f"{n} file modifications in one day"))

    n = int(f["file_renames"])
    if n >= 50:
        out.append(Finding("mass_file_rename", 15, f"Renamed {n} files in one day"))

    n = int(f["canary_hits"])
    if n >= 1:
        out.append(Finding("canary_hit", 30, f"Touched {n} canary file(s), a strong ransomware signal"))

    return out


def capped_rule_points(findings: list[Finding]) -> float:
    return float(min(sum(x.points for x in findings), RULE_CAP))
