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


def main() -> None:
    parser = argparse.ArgumentParser(prog="vigil")
    parser.add_argument("command", choices=["init-demo", "evaluate"])
    args = parser.parse_args()
    {"init-demo": init_demo, "evaluate": evaluate}[args.command]()


if __name__ == "__main__":
    main()
