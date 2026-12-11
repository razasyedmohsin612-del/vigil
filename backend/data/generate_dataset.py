"""Generate a reproducible, labelled synthetic activity dataset for VIGIL.

Outputs (written next to this script):
  vigil_events.csv  - raw activity events. This is what the platform ingests.
  vigil_labels.csv  - ground truth per user-day. Used ONLY to evaluate models.
                      Nothing in the detection pipeline reads this file.

Why synthetic?  The CMU CERT insider-threat dataset is the public benchmark, but
it was not reachable from the build environment. This generator produces the same
kind of signals (after-hours logons, unfamiliar devices, sensitive access, bulk
downloads, external transfers, ransomware-style file churn) so the platform can be
run end to end. Swap in real logs by writing them in the same CSV format.

Run:  python data/generate_dataset.py
"""
from __future__ import annotations

import csv
import datetime as dt
import random
from pathlib import Path

SEED = 42
N_USERS = 40
DAYS = 30                      # calendar days, weekdays only produce events
START = dt.date(2026, 10, 1)
INSIDER_USERS = 6
INSIDER_DAYS_EACH = 3
RANSOM_USERS = 2

DEPARTMENTS = {
    "Engineering": ["Engineer", "Senior Engineer"],
    "Finance": ["Finance Analyst"],
    "HR": ["HR Specialist"],
    "IT and Security": ["Security Engineer"],
    "Management": ["Manager"],
}
# Roles that normally touch sensitive systems. Anyone else doing so is a signal.
SENSITIVE_ROLE_DEPTS = {"Finance", "HR", "IT and Security"}
SENSITIVE_RESOURCES = ["HR-DB", "FIN-LEDGER", "SOURCE-REPO"]
NORMAL_RESOURCES = ["SHARED-DRIVE", "WIKI", "TICKETS"]
NORMAL_EXT = [".docx", ".xlsx", ".pdf", ".py"]
RANSOM_EXT = [".locked", ".encrypted", ".crypt"]
EXTERNAL_DEST = "CLOUD-EXT"

HEADER = [
    "timestamp", "user_id", "department", "role", "event_type",
    "device_id", "resource", "sensitivity", "size_mb", "file_ext",
]


def main() -> None:
    rng = random.Random(SEED)
    out_dir = Path(__file__).resolve().parent
    users = []
    for i in range(1, N_USERS + 1):
        dept = rng.choice(list(DEPARTMENTS))
        users.append({
            "id": f"U{i:03d}",
            "dept": dept,
            "role": rng.choice(DEPARTMENTS[dept]),
            "start": rng.choice([8, 8, 9, 9, 10]),
            "end": rng.choice([17, 17, 18]),
            "dl_mean": rng.uniform(15, 120),       # typical MB downloaded per day
            "devices": [f"DEV-{i:03d}-A", f"DEV-{i:03d}-B"],
        })

    insiders = {u["id"] for u in rng.sample(users, INSIDER_USERS)}
    remaining = [u["id"] for u in users if u["id"] not in insiders]
    ransomers = set(rng.sample(remaining, RANSOM_USERS))

    weekdays = [START + dt.timedelta(days=d) for d in range(DAYS)
                if (START + dt.timedelta(days=d)).weekday() < 5]

    labels: dict[tuple[str, str], tuple[int, str]] = {}
    events: list[list] = []

    def add(ts: dt.datetime, u: dict, etype: str, device="", resource="",
            sensitivity="", size_mb=0.0, ext=""):
        events.append([ts.isoformat(timespec="minutes"), u["id"], u["dept"], u["role"],
                       etype, device, resource, sensitivity, round(size_mb, 1), ext])

    for u in users:
        uid = u["id"]
        is_insider = uid in insiders
        is_ransom = uid in ransomers
        bad_days: dict[dt.date, str] = {}
        if is_insider:
            bad_days = {d: "insider" for d in rng.sample(weekdays, INSIDER_DAYS_EACH)}
        if is_ransom:
            bad_days[rng.choice(weekdays)] = "ransomware"

        for day in weekdays:
            scenario = bad_days.get(day, "")
            labels[(uid, day.isoformat())] = (1 if scenario else 0, scenario)
            base = dt.datetime.combine(day, dt.time())
            hour = u["start"] + rng.random()
            if scenario == "insider":
                _insider_day(rng, u, base, add)
            elif scenario == "ransomware":
                _normal_day(rng, u, base, hour, add)
                _ransomware_burst(rng, u, base, add)
            else:
                _normal_day(rng, u, base, hour, add)

    events.sort(key=lambda r: (r[0], r[1]))
    with open(out_dir / "vigil_events.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        w.writerows(events)

    with open(out_dir / "vigil_labels.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["user_id", "date", "label", "scenario"])
        for (uid, d), (lab, sc) in sorted(labels.items()):
            w.writerow([uid, d, lab, sc])

    n_pos = sum(lab for lab, _ in labels.values())
    print(f"users={N_USERS} weekdays={len(weekdays)} events={len(events)} "
          f"user_days={len(labels)} malicious_user_days={n_pos}")


def _normal_day(rng, u, base, hour, add):
    dev = u["devices"][0] if rng.random() < 0.9 else u["devices"][1]
    add(base.replace(hour=int(hour), minute=int((hour % 1) * 60)), u, "logon", device=dev)
    for _ in range(rng.randint(3, 8)):
        if u["dept"] in SENSITIVE_ROLE_DEPTS and rng.random() < 0.3:
            res, sens = rng.choice(SENSITIVE_RESOURCES), "sensitive"
        else:
            res, sens = rng.choice(NORMAL_RESOURCES), "normal"
        t = base.replace(hour=rng.randint(u["start"], u["end"] - 1), minute=rng.randint(0, 59))
        add(t, u, "file_access", resource=res, sensitivity=sens)
    for _ in range(rng.randint(1, 4)):
        size = max(0.5, rng.gauss(u["dl_mean"] / 2, u["dl_mean"] / 4))
        t = base.replace(hour=rng.randint(u["start"], u["end"] - 1), minute=rng.randint(0, 59))
        add(t, u, "download", resource=rng.choice(NORMAL_RESOURCES), size_mb=size)
    for _ in range(rng.randint(0, 4)):
        t = base.replace(hour=rng.randint(u["start"], u["end"] - 1), minute=rng.randint(0, 59))
        add(t, u, "file_modify", resource=rng.choice(NORMAL_RESOURCES),
            ext=rng.choice(NORMAL_EXT))
    add(base.replace(hour=u["end"], minute=rng.randint(0, 59)), u, "logoff", device=dev)


def _insider_day(rng, u, base, add):
    """Off-hours access from an unknown device, sensitive reads, bulk exfiltration.

    One in three insider days is 'subtle' (smaller volumes) to keep the task realistic.
    """
    subtle = rng.random() < 0.33
    scale = 0.3 if subtle else 1.0
    unknown = f"DEV-UNK-{rng.randint(1000, 9999)}"
    night = rng.randint(22, 23) if rng.random() < 0.5 else rng.randint(0, 3)
    add(base.replace(hour=night, minute=rng.randint(0, 59)), u, "logon", device=unknown)
    add(base.replace(hour=night, minute=rng.randint(0, 59)), u, "device_connect", device=unknown)
    for _ in range(max(2, int(rng.randint(8, 25) * scale))):
        t = base.replace(hour=night, minute=rng.randint(0, 59))
        add(t, u, "file_access", resource=rng.choice(SENSITIVE_RESOURCES), sensitivity="sensitive")
    for _ in range(max(1, int(rng.randint(5, 12) * scale))):
        size = rng.uniform(40, 140) * scale + 20
        t = base.replace(hour=night, minute=rng.randint(0, 59))
        add(t, u, "download", resource=rng.choice(SENSITIVE_RESOURCES), size_mb=size)
    for _ in range(rng.randint(1, 2)):
        t = base.replace(hour=night, minute=rng.randint(0, 59))
        add(t, u, "external_transfer", resource=EXTERNAL_DEST, size_mb=rng.uniform(80, 400) * scale)


def _ransomware_burst(rng, u, base, add):
    t0 = base.replace(hour=rng.randint(u["start"], u["end"] - 2), minute=rng.randint(0, 59))
    ext = rng.choice(RANSOM_EXT)
    for _ in range(rng.randint(200, 450)):
        t = t0 + dt.timedelta(seconds=rng.randint(0, 900))
        add(t, u, "file_modify", resource="SHARED-DRIVE", ext=ext)
    for _ in range(rng.randint(80, 180)):
        t = t0 + dt.timedelta(seconds=rng.randint(0, 900))
        add(t, u, "file_rename", resource="SHARED-DRIVE", ext=ext)
    for _ in range(rng.randint(1, 3)):
        t = t0 + dt.timedelta(seconds=rng.randint(0, 900))
        add(t, u, "canary_hit", resource="CANARY-DOC")


if __name__ == "__main__":
    main()
