"""Command-line tools.

  python -m app.cli init-demo    reset the database, load the demo dataset, train, score, evaluate
  python -m app.cli evaluate     re-run the evaluation on what is in the database
"""
from __future__ import annotations

import argparse
import json

import pandas as pd

from app.config import EVALUATION_PATH, EVENTS_CSV, LABELS_CSV
from app.db import Base, SessionLocal, engine
from app.evaluation import run_evaluation
from app.features import build_user_days
from app.models import Event
from app.pipeline import load_events, rescore, train_model


def init_demo() -> None:
    import app.models  # noqa: F401
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    raw = pd.read_csv(EVENTS_CSV, dtype={"device_id": str, "resource": str, "sensitivity": str,
                                          "file_ext": str}).fillna({"device_id": "", "resource": "",
                                                                    "sensitivity": "", "file_ext": ""})
    raw["timestamp"] = pd.to_datetime(raw["timestamp"])
    db = SessionLocal()
    try:
        db.execute(Event.__table__.insert(), raw.to_dict("records"))
        db.commit()
        print(f"loaded {len(raw)} events")

        model = train_model(db)
        print("trained Isolation Forest on", len(build_user_days(load_events(db))), "user-days")

        summary = rescore(db, model=model)
        print("scored:", summary)

        labels = pd.read_csv(LABELS_CSV)
        result = run_evaluation(load_events(db), labels)
        EVALUATION_PATH.parent.mkdir(parents=True, exist_ok=True)
        EVALUATION_PATH.write_text(json.dumps(result, indent=2))
        print("combined @threshold:", result["at_threshold"]["combined"])
        print("evaluation saved to", EVALUATION_PATH)
    finally:
        db.close()


def evaluate() -> None:
    db = SessionLocal()
    try:
        result = run_evaluation(load_events(db), pd.read_csv(LABELS_CSV))
        EVALUATION_PATH.write_text(json.dumps(result, indent=2))
        print(json.dumps(result["at_threshold"], indent=2))
    finally:
        db.close()


def create_admin(email: str, full_name: str, password: str | None = None) -> None:
    """Provision the initial administrator account securely."""
    import getpass
    from sqlalchemy import select
    from app.core.security import hash_password
    from app.models import Organization, User

    pwd = password or getpass.getpass("Administrator password (min 12 chars): ")
    if len(pwd) < 12:
        raise SystemExit("Error: password must be at least 12 characters.")

    db = SessionLocal()
    try:
        org = db.scalar(select(Organization).where(Organization.slug == "default"))
        if org is None:
            org = Organization(name="VIGIL Enterprise", slug="default")
            db.add(org)
            db.flush()

        norm_email = email.strip().lower()
        existing = db.scalar(select(User).where(User.email == norm_email))
        if existing is not None:
            raise SystemExit(f"Error: user {norm_email} already exists.")

        admin = User(
            organization_id=org.id,
            email=norm_email,
            full_name=full_name.strip(),
            password_hash=hash_password(pwd),
            role="administrator",
            is_active=True,
        )
        db.add(admin)
        db.commit()
        print(f"Created administrator account: {admin.email} (org={org.slug})")
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(prog="vigil")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init-demo")
    sub.add_parser("evaluate")
    ca = sub.add_parser("create-admin")
    ca.add_argument("--email", required=True)
    ca.add_argument("--name", required=True)

    args = parser.parse_args()
    if args.command == "init-demo":
        init_demo()
    elif args.command == "evaluate":
        evaluate()
    elif args.command == "create-admin":
        create_admin(args.email, args.name)


if __name__ == "__main__":
    main()
