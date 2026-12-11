"""Ingest events, score user-days, and raise or update alerts."""
from __future__ import annotations

import datetime as dt

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import ALERT_THRESHOLD
from app.features import FEATURES, build_user_days
from app.ml import AnomalyModel
from app.models import Alert, Event, UserDay
from app.schemas import EventIn
from app.scoring import build_score, ml_percentiles, rule_frame


def _naive_utc(ts: dt.datetime) -> dt.datetime:
    if ts.tzinfo is not None:
        return ts.astimezone(dt.timezone.utc).replace(tzinfo=None)
    return ts


def insert_events(db: Session, events: list[EventIn], *, origin_override: str | None = None) -> tuple[set[str], int, int]:
    """Insert events idempotently (skipping duplicate external_event_id).

    Returns (affected_user_ids, inserted_count, duplicates_skipped).
    """
    ext_ids = [e.external_event_id for e in events if e.external_event_id]
    existing_ext: set[str] = set()
    if ext_ids:
        existing_ext = set(
            db.scalars(select(Event.external_event_id).where(Event.external_event_id.in_(ext_ids)))
        )

    to_insert = []
    seen_batch: set[str] = set()
    skipped = 0
    for e in events:
        if e.external_event_id:
            if e.external_event_id in existing_ext or e.external_event_id in seen_batch:
                skipped += 1
                continue
            seen_batch.add(e.external_event_id)
        to_insert.append(
            {
                "timestamp": _naive_utc(e.timestamp),
                "user_id": e.user_id,
                "department": e.department,
                "role": e.role,
                "event_type": e.event_type,
                "device_id": e.device_id,
                "resource": e.resource,
                "sensitivity": e.sensitivity,
                "size_mb": e.size_mb,
                "file_ext": e.file_ext,
                "origin": origin_override or e.origin,
                "external_event_id": e.external_event_id,
            }
        )

    if to_insert:
        db.execute(Event.__table__.insert(), to_insert)
        db.commit()
    return {row["user_id"] for row in to_insert}, len(to_insert), skipped


def load_events(db: Session, user_ids: set[str] | None = None) -> pd.DataFrame:
    stmt = select(Event.__table__)
    if user_ids:
        stmt = stmt.where(Event.__table__.c.user_id.in_(sorted(user_ids)))
    return pd.read_sql(stmt, db.connection())


def train_model(db: Session, seed: int = 42) -> AnomalyModel:
    feats = build_user_days(load_events(db))
    model = AnomalyModel.fit(feats[FEATURES].to_numpy(), seed=seed)
    model.save()
    return model


def rescore(db: Session, user_ids: set[str] | None = None, model: AnomalyModel | None = None) -> dict:
    """Recompute features, risk and alerts for the given users (all users if None).

    Baselines need full history, so we always load every event for the users involved.
    """
    model = model or AnomalyModel.load()
    feats = build_user_days(load_events(db, user_ids))
    summary = {"user_days_scored": 0, "alerts_created": 0, "alerts_updated": 0,
               "ml_model_loaded": model is not None}
    if feats.empty:
        return summary

    rules = rule_frame(feats)
    pct = ml_percentiles(model, feats[FEATURES].to_numpy())
    users = sorted(set(feats.index.get_level_values(0)))
    existing_days = {
        (r.user_id, r.day): r for r in db.scalars(select(UserDay).where(UserDay.user_id.in_(users)))
    }
    existing_alerts = {
        (a.user_id, a.day): a for a in db.scalars(select(Alert).where(Alert.user_id.in_(users)))
    }

    for i, (uid, day) in enumerate(feats.index):
        row = feats.iloc[i]
        features = {k: float(row[k]) for k in FEATURES}
        r = rules.iloc[i]
        scored = build_score(features, r["findings"], r["baseline"], pct[i])

        ud = existing_days.get((uid, day))
        if ud is None:
            ud = UserDay(user_id=uid, day=day)
            db.add(ud)
        ud.department, ud.role = str(row["department"]), str(row["role"])
        ud.features = features
        ud.rule_points = scored["rule_points"]
        ud.ml_percentile = scored["ml_percentile"]
        ud.risk_score = scored["risk_score"]
        ud.severity = scored["severity"]
        ud.reasons = scored["reasons"]
        ud.updated_at = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
        summary["user_days_scored"] += 1

        if scored["risk_score"] >= ALERT_THRESHOLD:
            alert = existing_alerts.get((uid, day))
            if alert is None:
                db.add(Alert(user_id=uid, department=ud.department, day=day,
                             risk_score=scored["risk_score"], severity=scored["severity"],
                             reasons=scored["reasons"]))
                summary["alerts_created"] += 1
            elif alert.status == "open":
                # Re-scoring refreshes open alerts; reviewed alerts keep the analyst's decision.
                alert.risk_score, alert.severity = scored["risk_score"], scored["severity"]
                alert.reasons = scored["reasons"]
                summary["alerts_updated"] += 1

    db.commit()
    return summary
