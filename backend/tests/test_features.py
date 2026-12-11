import pandas as pd

from app.features import FEATURES, baseline_for, build_user_days


def ev(ts, user="U1", dept="Engineering", etype="logon", device="", res="", sens="",
       size=0.0, ext=""):
    return {"timestamp": ts, "user_id": user, "department": dept, "role": "Engineer",
            "event_type": etype, "device_id": device, "resource": res, "sensitivity": sens,
            "size_mb": size, "file_ext": ext}


def frame(rows):
    return pd.DataFrame(rows)


def test_after_hours_and_downloads_are_counted():
    df = frame([
        ev("2026-10-01T23:10", etype="logon", device="D1"),
        ev("2026-10-01T09:00", etype="logon", device="D1"),
        ev("2026-10-01T10:00", etype="download", size=120),
        ev("2026-10-01T10:05", etype="download", size=30),
    ])
    row = build_user_days(df).iloc[0]
    assert row["after_hours_logons"] == 1
    assert row["logons"] == 2
    assert row["downloads_mb"] == 150


def test_unauthorized_sensitive_access_depends_on_department():
    rows = [ev("2026-10-01T10:00", dept="Engineering", etype="file_access", res="HR-DB", sens="sensitive")]
    assert build_user_days(frame(rows)).iloc[0]["unauthorized_sensitive_access"] == 1
    rows = [ev("2026-10-01T10:00", dept="HR", etype="file_access", res="HR-DB", sens="sensitive")]
    assert build_user_days(frame(rows)).iloc[0]["unauthorized_sensitive_access"] == 0


def test_suspicious_extensions_and_canary():
    df = frame([
        ev("2026-10-01T10:00", etype="file_modify", ext=".locked"),
        ev("2026-10-01T10:01", etype="file_rename", ext=".docx"),
        ev("2026-10-01T10:02", etype="canary_hit", res="CANARY-DOC"),
    ])
    row = build_user_days(df).iloc[0]
    assert row["suspicious_ext_changes"] == 1
    assert row["canary_hits"] == 1
    assert row["file_renames"] == 1


def test_new_device_not_flagged_during_warm_up():
    # Day 2 is inside the warm-up window (fewer than 3 earlier active days): no novelty alert
    rows = [ev("2026-10-01T09:00", device="DEV-A"), ev("2026-10-02T09:00", device="DEV-NEW")]
    out = build_user_days(frame(rows)).reset_index().sort_values("day")
    assert out["unfamiliar_devices"].tolist() == [0, 0]


def test_new_device_flagged_after_warm_up():
    rows = [ev(f"2026-10-0{d}T09:00", device="DEV-A") for d in range(1, 6)]
    rows.append(ev("2026-10-06T23:00", device="DEV-UNK"))
    out = build_user_days(frame(rows)).reset_index()
    last = out.sort_values("day").iloc[-1]
    assert last["unfamiliar_devices"] == 1


def test_baseline_needs_enough_history():
    hist = pd.DataFrame({f: [1.0, 2.0, 3.0] for f in FEATURES})
    assert baseline_for(hist) is None
    hist = pd.DataFrame({f: [1.0, 2.0, 3.0, 4.0, 5.0] for f in FEATURES})
    stats = baseline_for(hist)
    assert stats["logons"]["mean"] == 3.0
    assert stats["logons"]["std"] > 0
