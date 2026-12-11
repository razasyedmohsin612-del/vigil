"""Idempotent legacy SQLite-to-VIGIL migration script.

Reads from a source SQLite database in read-only mode and imports:
  - events
  - user_days
  - alerts
  - audit_log
  - contact_messages
while also deriving monitored `subjects` and `devices` (never login `users`
and never inventing `endpoint_agents`).

Rerunning the script against the same target database is idempotent and will
not duplicate records.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sqlite3
from pathlib import Path

from sqlalchemy import create_engine, func, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.core.config import DATA_DIR, normalize_database_url
from app.core.database import build_engine
from app.models import (
    Alert,
    AuditLog,
    ContactMessage,
    Device,
    Event,
    Subject,
    UserDay,
)


def _parse_dt(val: str | None) -> dt.datetime | None:
    if not val:
        return None
    return dt.datetime.fromisoformat(val)


def _parse_date(val: str) -> dt.date:
    return dt.date.fromisoformat(val)


def _load_synthetic_user_ids(csv_path: Path) -> set[str]:
    if not csv_path.exists():
        return set()
    with csv_path.open("r", newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        return {row["user_id"] for row in reader if row.get("user_id")}


def _table_count(session: Session, model) -> int:
    return int(session.scalar(select(func.count()).select_from(model)) or 0)


def _insert_ignore(session: Session, model, rows: list[dict], conflict_cols: list[str], batch_size: int = 500) -> int:
    if not rows:
        return 0
    before = _table_count(session, model)
    dialect = session.bind.dialect.name
    for i in range(0, len(rows), batch_size):
        chunk = rows[i : i + batch_size]
        if dialect == "postgresql":
            stmt = pg_insert(model.__table__).values(chunk).on_conflict_do_nothing(index_elements=conflict_cols)
        elif dialect == "sqlite":
            stmt = sqlite_insert(model.__table__).values(chunk).on_conflict_do_nothing(index_elements=conflict_cols)
        else:
            raise ValueError(f"Unsupported target dialect for idempotent import: {dialect}")
        session.execute(stmt)
    after = _table_count(session, model)
    return max(0, after - before)


def _sync_pg_sequences(session: Session, tables: list[str]) -> None:
    if session.bind.dialect.name != "postgresql":
        return
    for table in tables:
        session.execute(
            text(
                f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                f"COALESCE((SELECT MAX(id) FROM {table}), 1), true)"
            )
        )


def migrate_legacy_db(source_sqlite: Path, target_url: str, synthetic_csv: Path | None = None) -> dict:
    """Import legacy SQLite tables and derived subjects/devices idempotently."""
    src = sqlite3.connect(f"file:{source_sqlite.resolve()}?mode=ro", uri=True)
    src.row_factory = sqlite3.Row

    synthetic_users = _load_synthetic_user_ids(synthetic_csv or (DATA_DIR / "vigil_events.csv"))
    engine = build_engine(normalize_database_url(target_url))

    summary: dict[str, dict[str, int]] = {}
    try:
        with Session(engine) as session:
            # 1. events
            event_rows = [
                {
                    "id": r["id"],
                    "timestamp": _parse_dt(r["timestamp"]),
                    "user_id": r["user_id"],
                    "department": r["department"] or "",
                    "role": r["role"] or "",
                    "event_type": r["event_type"],
                    "device_id": r["device_id"] or "",
                    "resource": r["resource"] or "",
                    "sensitivity": r["sensitivity"] or "",
                    "size_mb": float(r["size_mb"] or 0.0),
                    "file_ext": r["file_ext"] or "",
                }
                for r in src.execute("SELECT * FROM events ORDER BY id")
            ]
            ins_events = _insert_ignore(session, Event, event_rows, ["id"])

            # 2. user_days
            ud_rows = [
                {
                    "id": r["id"],
                    "user_id": r["user_id"],
                    "department": r["department"] or "",
                    "role": r["role"] or "",
                    "day": _parse_date(r["day"]),
                    "features": json.loads(r["features"]),
                    "rule_points": float(r["rule_points"]),
                    "ml_percentile": float(r["ml_percentile"]),
                    "risk_score": float(r["risk_score"]),
                    "severity": r["severity"],
                    "reasons": json.loads(r["reasons"]),
                    "updated_at": _parse_dt(r["updated_at"]),
                }
                for r in src.execute("SELECT * FROM user_days ORDER BY id")
            ]
            ins_ud = _insert_ignore(session, UserDay, ud_rows, ["id"])

            # 3. alerts
            alert_rows = [
                {
                    "id": r["id"],
                    "user_id": r["user_id"],
                    "department": r["department"] or "",
                    "day": _parse_date(r["day"]),
                    "risk_score": float(r["risk_score"]),
                    "severity": r["severity"],
                    "status": r["status"],
                    "reasons": json.loads(r["reasons"]),
                    "created_at": _parse_dt(r["created_at"]),
                    "reviewed_by": r["reviewed_by"],
                    "review_notes": r["review_notes"] or "",
                    "reviewed_at": _parse_dt(r["reviewed_at"]),
                }
                for r in src.execute("SELECT * FROM alerts ORDER BY id")
            ]
            ins_alerts = _insert_ignore(session, Alert, alert_rows, ["id"])

            # 4. audit_log (preserves historical actor text without inventing users)
            audit_rows = [
                {
                    "id": r["id"],
                    "at": _parse_dt(r["at"]),
                    "actor": r["actor"],
                    "action": r["action"],
                    "target": r["target"] or "",
                    "detail": r["detail"] or "",
                }
                for r in src.execute("SELECT * FROM audit_log ORDER BY id")
            ]
            ins_audit = _insert_ignore(session, AuditLog, audit_rows, ["id"])

            # 5. contact_messages
            contact_rows = [
                {
                    "id": r["id"],
                    "at": _parse_dt(r["at"]),
                    "name": r["name"],
                    "email": r["email"],
                    "company": r["company"] or "",
                    "subject": r["subject"] or "",
                    "message": r["message"],
                }
                for r in src.execute("SELECT * FROM contact_messages ORDER BY id")
            ]
            ins_contact = _insert_ignore(session, ContactMessage, contact_rows, ["id"])

            # 6. Derive monitored subjects (never login users)
            subject_rows = [
                {
                    "organization_id": None,
                    "subject_key": r["user_id"],
                    "display_name": r["user_id"],
                    "department": r["department"] or "",
                    "role": r["role"] or "",
                    "is_synthetic": r["user_id"] in synthetic_users,
                    "created_at": dt.datetime.now(dt.timezone.utc).replace(tzinfo=None),
                }
                for r in src.execute(
                    "SELECT user_id, MAX(department) AS department, MAX(role) AS role "
                    "FROM events GROUP BY user_id ORDER BY user_id"
                )
            ]
            ins_subjects = _insert_ignore(session, Subject, subject_rows, ["subject_key"])
            session.flush()

            subject_map = {
                s.subject_key: s.id for s in session.scalars(select(Subject))
            }

            # 7. Derive devices (never inventing endpoint_agents)
            device_rows = []
            for r in src.execute(
                "SELECT device_id, COUNT(DISTINCT user_id) AS owner_cnt, MIN(user_id) AS user_id "
                "FROM events WHERE device_id != '' GROUP BY device_id ORDER BY device_id"
            ):
                subj_id = subject_map.get(r["user_id"]) if r["owner_cnt"] == 1 else None
                device_rows.append(
                    {
                        "organization_id": None,
                        "subject_id": subj_id,
                        "device_key": r["device_id"],
                        "hostname": r["device_id"],
                        "os_name": "",
                        "os_version": "",
                        "created_at": dt.datetime.now(dt.timezone.utc).replace(tzinfo=None),
                    }
                )
            ins_devices = _insert_ignore(session, Device, device_rows, ["device_key"])

            _sync_pg_sequences(
                session,
                ["events", "user_days", "alerts", "audit_log", "contact_messages", "subjects", "devices"],
            )
            session.commit()

            summary = {
                "events": {"source": len(event_rows), "inserted": ins_events, "target": session.scalar(select(func.count()).select_from(Event))},
                "user_days": {"source": len(ud_rows), "inserted": ins_ud, "target": session.scalar(select(func.count()).select_from(UserDay))},
                "alerts": {"source": len(alert_rows), "inserted": ins_alerts, "target": session.scalar(select(func.count()).select_from(Alert))},
                "audit_log": {"source": len(audit_rows), "inserted": ins_audit, "target": session.scalar(select(func.count()).select_from(AuditLog))},
                "contact_messages": {"source": len(contact_rows), "inserted": ins_contact, "target": session.scalar(select(func.count()).select_from(ContactMessage))},
                "subjects": {"source": len(subject_rows), "inserted": ins_subjects, "target": session.scalar(select(func.count()).select_from(Subject))},
                "devices": {"source": len(device_rows), "inserted": ins_devices, "target": session.scalar(select(func.count()).select_from(Device))},
            }
    finally:
        src.close()
        engine.dispose()

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Idempotently migrate legacy VIGIL SQLite data.")
    parser.add_argument("--source", required=True, type=Path, help="Path to source SQLite DB")
    parser.add_argument("--target", required=True, help="Target SQLAlchemy URL")
    args = parser.parse_args()
    result = migrate_legacy_db(args.source, args.target)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
