# VIGIL_PROGRESS.md

## 1. Project Overview

**VIGIL** is an Intelligent Enterprise Threat Defense Platform. The repository currently contains an operational insider-threat and ransomware detection foundation built on FastAPI, SQLAlchemy (SQLite), a synthetic dataset generator, a trained Isolation Forest model, 5-fold cross-validation evaluation outputs, a static company website with an embedded video and logo, an analyst dashboard, and a pytest test suite.

The platform is undergoing a controlled, incremental architectural transformation into a full-featured Enterprise Threat Defense Platform without breaking or losing existing functionality.

---

## 2. Approved Architecture

- **Frontend:** React + TypeScript + Tailwind CSS
- **Backend:** Python + FastAPI (modular monolith)
- **Database:** Neon PostgreSQL
- **ORM:** SQLAlchemy (2.0)
- **Database Migrations:** Alembic
- **Endpoint Agent:** Python-based macOS agent
- **AI Provider:** OpenAI API
- **Knowledge Retrieval:** RAG with local embeddings
- **Post-Quantum Cryptography:** ML-KEM and ML-DSA

---

## 3. Current Repository Structure

```text
VIGIL/
├── AGENTS.md                        # Project-wide engineering & development instructions (added in P1.1)
├── VIGIL_PROGRESS.md                # Project progress & architecture tracking (added in P1.1)
├── .gitignore                       # Repository hygiene rules (added in P1.1)
├── README.md                        # Existing project documentation
├── backups/
│   └── vigil_baseline_2026-12-11.db # Verified SQLite baseline backup (added in P1.1)
├── site/
│   ├── index.html                   # Static website (~9.79 MB, includes embedded base64 MP4 video)
│   ├── dashboard.html               # Static analyst dashboard
│   └── assets/
│       └── vigil-logo.png           # VIGIL logo (~850 KB)
└── backend/
    ├── requirements.txt             # Runtime dependencies (FastAPI, SQLAlchemy, scikit-learn, etc.)
    ├── requirements-dev.txt         # Dev dependencies (httpx==0.28.1, pytest==8.3.4)
    ├── vigil.db                     # Existing SQLite database (~2.99 MB, preserved)
    ├── venv/                        # Local Python 3.12.1 virtual environment
    ├── app/
    │   ├── __init__.py
    │   ├── cli.py                   # init-demo and evaluate CLI commands
    │   ├── config.py                # Central configuration & env var overrides
    │   ├── db.py                    # SQLAlchemy engine & session management
    │   ├── evaluation.py            # 5-fold stratified CV evaluation
    │   ├── features.py              # Per-user-day feature extraction & baselines
    │   ├── main.py                  # FastAPI HTTP API & StaticFiles mount
    │   ├── ml.py                    # Isolation Forest wrapper
    │   ├── models.py                # ORM models (Event, UserDay, Alert, AuditLog, ContactMessage)
    │   ├── pipeline.py              # Event ingestion, rescoring, alert lifecycle
    │   ├── rules.py                 # Explainable rule engine
    │   ├── schemas.py               # Pydantic request schemas
    │   └── scoring.py               # Combined rules + ML 0–100 risk scoring
    ├── data/
    │   ├── generate_dataset.py      # Synthetic dataset generator
    │   ├── vigil_events.csv         # Raw synthetic events (~11,732 rows)
    │   └── vigil_labels.csv         # Ground-truth labels (evaluation only)
    ├── models/
    │   ├── evaluation.json          # Saved 5-fold CV evaluation results
    │   └── isolation_forest.joblib  # Trained Isolation Forest model
    └── tests/
        ├── conftest.py
        ├── test_api.py              # 8 API tests
        ├── test_features.py         # 6 feature-extraction tests
        └── test_rules.py            # 11 rules & scoring tests
```

---

## 4. Existing Functional Capabilities

- **Event Ingestion & Rescoring (`POST /api/events`):** Ingests activity batches, computes 10 per-user-day features, compares against personal baselines (minimum 5 prior days), applies explainable rules (up to 70 pts) + Isolation Forest anomaly score (up to 45 pts, capped below alert threshold of 60), and raises/updates alerts.
- **Alert Management (`GET /api/alerts`, `GET /api/alerts/{id}`, `POST /api/alerts/{id}/review`):** Lists/filters alerts, exposes plain-English reasons, and supports analyst review (`approved`, `dismissed`, `escalated`) while preserving reviewed decisions across rescores.
- **Audit Logging & Export (`GET /api/audit`, `GET /api/export/alerts`):** Records analyst actions and exports alerts in CSV or JSON.
- **Stats, User-Days, Evaluation, Contact (`GET /api/stats`, `GET /api/user-days`, `GET /api/evaluation`, `POST/GET /api/contact`):** Operational metrics, scored user-days, model evaluation reporting, and website contact form persistence.
- **Static Website & Dashboard:** Served from the same FastAPI origin (`/` and `/dashboard.html`), including logo (`site/assets/vigil-logo.png`) and embedded base64 MP4 video in `site/index.html`.

---

## 5. Existing Database Record Counts

Verified read-only from `backend/vigil.db` and `backups/vigil_baseline_2026-12-11.db` (integrity check: `ok`):

| Table | Record Count |
|---|---|
| `events` | 11,732 |
| `user_days` | 880 |
| `alerts` | 24 |
| `audit_log` | 4 |
| `contact_messages` | 2 |

---

## 6. Existing Test & Startup Status

- **Test Suite Inventory:** 25 tests across 3 files (`test_features.py`: 6, `test_api.py`: 8, `test_rules.py`: 11).
- **Test Execution Status:** **Blocked by missing dev dependencies in `backend/venv`**.
  - Total executed: 0 / 25 (Passed: 0, Failed: 0).
  - Reason: `pytest==8.3.4` and `httpx==0.28.1` (listed in `backend/requirements-dev.txt`) are not installed in `backend/venv` (nor in system Python 3.13). Per P1.1 scope restrictions, packages were not modified or installed.
- **Application Startup Status:** `from app.main import app` succeeded cleanly in `backend/venv/bin/python` (Python 3.12.1), loading `VIGIL API 1.0.0`.
- **Git Status:** Repository is not currently initialized as a Git repository (`fatal: not a git repository`).

---

## 7. Current Known Security Issues

1. **Fail-open Admin Authentication:** In `backend/app/config.py` and `backend/app/main.py`, `VIGIL_ADMIN_KEY` defaults to `""`. When unset, `require_admin` permits unauthenticated access to admin endpoints (`/api/events`, `/api/alerts/{id}/review`, `/api/audit`, `/api/export/alerts`, `GET /api/contact`) as `"anonymous"`.
2. **Client-Supplied Analyst Identity:** `POST /api/alerts/{alert_id}/review` trusts `body.analyst` directly (`a.reviewed_by = body.analyst` and `_audit(db, body.analyst, ...)`), allowing identity spoofing in alerts and audit logs.
3. **No User Accounts / RBAC / Session Auth:** Uses a single shared static header (`X-Admin-Key`) with no user management, roles, or JWT/session tokens.
4. **Unauthenticated Read Endpoints:** `/api/stats`, `/api/user-days`, `/api/alerts`, `/api/alerts/{id}`, and `/api/evaluation` require no authentication and expose user IDs, departments, roles, risk scores, and alert reasons.

---

## 8. Migration Requirements

- Introduce Alembic for schema versioning and migrations.
- Migrate schema and existing baseline records from SQLite (`backend/vigil.db`) to Neon PostgreSQL without data loss (`11,732` events, `880` user-days, `24` alerts, `4` audit logs, `2` contact messages).
- Add source/provenance tagging to distinguish synthetic/simulated events from genuine macOS endpoint agent events.
- Add authentication, RBAC, and backend-derived analyst identity tables/columns.

---

## 9. Phase & Milestone Tracking

- **Current Phase:** Phase 1 — Foundation, Protection, and Core Backend Modernization *(In Progress)*
- **Completed Phases:** None yet
- **Completed Milestones:**
  - **P1.1 — Repository Foundation and Baseline Protection** *(Completed)*
    - Repository structure, dependencies, database, models, datasets, and assets inspected.
    - Verified SQLite backup created at `backups/vigil_baseline_2026-12-11.db` (`PRAGMA integrity_check` = `ok`, exact row counts verified).
    - `AGENTS.md`, `VIGIL_PROGRESS.md`, and `.gitignore` created.
    - Baseline test inventory and dependency gap documented without modifying detection logic or existing data.
- **Pending Tasks:**
  - Install `backend/requirements-dev.txt` in `backend/venv` (in next milestone) and run full baseline pytest suite to confirm 25/25 pass.
  - Initialize Git repository (if desired by project owner) with `.gitignore` already in place.
  - Design and implement modular monolith backend structure, Alembic + Neon PostgreSQL migration, authentication/RBAC, macOS endpoint agent, RansomGuard, OpenAI-assisted investigation, RAG with local embeddings, ML-KEM/ML-DSA PQC layer, and React + TypeScript + Tailwind CSS Command Center.

---

## 10. Known Technical Risks

- **No Git history yet:** Because `.git` is not initialized, file recovery relies on backups (`backups/vigil_baseline_2026-12-11.db`) until Git is initialized.
- **Missing dev test dependencies:** `pytest` and `httpx` must be installed in `backend/venv` before automated regression testing can run.
- **Large embedded video in `site/index.html`:** `site/index.html` is ~9.79 MB due to an embedded base64 MP4 video; must be preserved carefully during future frontend work.
- **Synthetic evaluation optimism:** As documented in `README.md` and `evaluation.json`, current ML/rule metrics reflect synthetic data and must not be treated as real-world detection accuracy.

---

## 11. Important Decisions

- **Backup Strategy:** Stored SQLite baseline backup in `backups/vigil_baseline_2026-12-11.db` using `sqlite3 .backup` and excluded `backups/` and `*.db` in `.gitignore` so local databases and backups remain preserved on disk while never being committed to Git.
- **Strict Baseline Preservation:** Kept `backend/vigil.db`, `backend/data/*`, `backend/models/*`, `site/*`, and `backend/app/*` completely untouched during P1.1.
