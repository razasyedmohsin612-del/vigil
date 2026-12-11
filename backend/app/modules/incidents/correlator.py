"""Deterministic, explainable threat correlation service.

Connects insider-threat alerts, RansomGuard alerts, endpoint_agent events,
simulated events, subjects, and devices without using LLMs.
"""
from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Alert, AuditLog, Event, Incident, IncidentAlert

CORRELATION_WINDOW_DAYS = 3

_SEV_RANK = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def _max_severity(severities: list[str]) -> str:
    if not severities:
        return "medium"
    return max(severities, key=lambda s: _SEV_RANK.get(s, 0))


def _alert_context(db: Session, alert: Alert) -> dict:
    start = dt.datetime.combine(alert.day, dt.time.min)
    end = dt.datetime.combine(alert.day, dt.time.max)
    events = db.scalars(
        select(Event).where(
            Event.user_id == alert.user_id,
            Event.timestamp >= start,
            Event.timestamp <= end,
        )
    ).all()
    devices = sorted({e.device_id for e in events if e.device_id})
    origins = sorted({e.origin for e in events if e.origin})
    rules = sorted({str(r.get("rule", "")) for r in (alert.reasons or []) if r.get("rule")})
    sources = sorted({str(r.get("source", "")) for r in (alert.reasons or []) if r.get("source")})
    return {
        "devices": devices,
        "origins": origins,
        "rules": rules,
        "sources": sources,
    }


def _build_reason(alert: Alert, ctx: dict, group_alerts: list[Alert], shared_devices: set[str], shared_rules: set[str]) -> tuple[str, float]:
    parts = [f"Monitored subject {alert.user_id}"]
    if len(group_alerts) > 1:
        span = (max(a.day for a in group_alerts) - min(a.day for a in group_alerts)).days
        parts.append(f"{len(group_alerts)} alerts within {span}-day window")
    if shared_devices:
        parts.append(f"shared device(s): {', '.join(sorted(shared_devices))}")
    elif ctx["devices"]:
        parts.append(f"device(s): {', '.join(ctx['devices'])}")
    if shared_rules:
        parts.append(f"shared indicators: {', '.join(sorted(shared_rules))}")
    if ctx["origins"]:
        parts.append(f"event origin(s): {', '.join(ctx['origins'])}")

    confidence = 0.75
    if len(group_alerts) > 1:
        confidence += 0.1
    if shared_devices:
        confidence += 0.1
    if shared_rules:
        confidence += 0.05
    return "; ".join(parts), min(1.0, round(confidence, 2))


def correlate_alerts(db: Session, *, actor_email: str) -> dict:
    """Cluster unlinked open/escalated alerts into Incidents deterministically.

    Preserves all original Alert and Event records and avoids duplicate incidents
    via deterministic `correlation_key`.
    """
    linked_alert_ids = set(
        db.scalars(select(IncidentAlert.alert_id).where(IncidentAlert.link_status != "dismissed"))
    )
    alerts = db.scalars(
        select(Alert)
        .where(Alert.status.in_(["open", "escalated"]))
        .order_by(Alert.user_id, Alert.day)
    ).all()

    candidates = [a for a in alerts if a.id not in linked_alert_ids]
    if not candidates:
        return {"incidents_created": 0, "incidents_updated": 0, "alerts_linked": 0}

    ctx_map = {a.id: _alert_context(db, a) for a in candidates}

    # Group by subject within CORRELATION_WINDOW_DAYS, or by shared device within window.
    clusters: list[list[Alert]] = []
    for alert in candidates:
        a_devs = set(ctx_map[alert.id]["devices"])
        placed = False
        for cluster in clusters:
            anchor = cluster[0]
            same_subject = alert.user_id == anchor.user_id
            cluster_devs = set()
            for ca in cluster:
                cluster_devs.update(ctx_map[ca.id]["devices"])
            shared_dev = bool(a_devs and cluster_devs and (a_devs & cluster_devs))
            day_diff = abs((alert.day - cluster[-1].day).days)
            if (same_subject or shared_dev) and day_diff <= CORRELATION_WINDOW_DAYS:
                cluster.append(alert)
                placed = True
                break
        if not placed:
            clusters.append([alert])

    created = 0
    updated = 0
    linked = 0
    now = _utc_now()

    for cluster in clusters:
        min_day = min(a.day for a in cluster)
        subjects = sorted({a.user_id for a in cluster})
        all_devs = sorted({d for a in cluster for d in ctx_map[a.id]["devices"]})
        all_origins = sorted({o for a in cluster for o in ctx_map[a.id]["origins"]})
        all_sources = sorted({s for a in cluster for s in ctx_map[a.id]["sources"]})

        corr_key = f"subj:{subjects[0]}:{min_day.isoformat()}"
        inc = db.scalar(select(Incident).where(Incident.correlation_key == corr_key))

        # Determine shared devices/rules across cluster
        dev_counts: dict[str, int] = {}
        rule_counts: dict[str, int] = {}
        for a in cluster:
            for d in ctx_map[a.id]["devices"]:
                dev_counts[d] = dev_counts.get(d, 0) + 1
            for r in ctx_map[a.id]["rules"]:
                rule_counts[r] = rule_counts.get(r, 0) + 1
        shared_devs = {d for d, c in dev_counts.items() if c > 1}
        shared_rules = {r for r, c in rule_counts.items() if c > 1}

        has_rg = "ransomguard" in all_sources
        category = "ransomware" if has_rg and len(all_sources) == 1 else (
            "correlated_threat" if len(cluster) > 1 or len(all_sources) > 1 else "insider_threat"
        )
        det_source = "mixed" if len(all_origins) > 1 else (all_origins[0] if all_origins else "insider_threat")
        sev = _max_severity([a.severity for a in cluster])

        if inc is None:
            inc = Incident(
                incident_key=f"INC-{uuid.uuid4().hex[:8].upper()}",
                title=f"{category.replace('_', ' ').title()} — {', '.join(subjects)} ({min_day.isoformat()})",
                description=(
                    f"Correlated {len(cluster)} alert(s) for subject(s) {', '.join(subjects)} "
                    f"starting {min_day.isoformat()}."
                ),
                severity=sev,
                status="new",
                category=category,
                detection_source=det_source,
                subject_key=subjects[0],
                device_key=all_devs[0] if all_devs else None,
                correlation_key=corr_key,
                created_by=actor_email,
                created_at=now,
                updated_at=now,
            )
            db.add(inc)
            db.flush()
            created += 1
        else:
            if _SEV_RANK.get(sev, 0) > _SEV_RANK.get(inc.severity, 0):
                inc.severity = sev
            inc.updated_at = now
            updated += 1

        for a in cluster:
            existing_link = db.scalar(
                select(IncidentAlert).where(IncidentAlert.incident_id == inc.id, IncidentAlert.alert_id == a.id)
            )
            if existing_link is not None:
                continue
            reason, conf = _build_reason(a, ctx_map[a.id], cluster, shared_devs, shared_rules)
            db.add(
                IncidentAlert(
                    incident_id=inc.id,
                    alert_id=a.id,
                    correlation_reason=reason,
                    confidence=conf,
                    link_status="confirmed",
                    linked_by=actor_email,
                    linked_at=now,
                )
            )
            linked += 1

    db.add(
        AuditLog(
            at=now,
            actor=actor_email,
            action="correlation_executed",
            target="incidents",
            detail=f"created={created}, updated={updated}, linked={linked}",
        )
    )
    db.commit()
    return {"incidents_created": created, "incidents_updated": updated, "alerts_linked": linked}
