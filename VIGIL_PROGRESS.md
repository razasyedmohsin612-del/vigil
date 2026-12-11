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
    ├── alembic.ini                  # Alembic migration configuration (added in P1.3)
    ├── alembic/                     # Alembic environment & versioned migrations (added in P1.3)
    │   ├── env.py                   # Uses DATABASE_URL/VIGIL_DB_URL + Base.metadata
    │   ├── script.py.mako
    │   └── versions/
    │       └── 0001_baseline_and_platform_foundation.py
    ├── requirements.txt             # Runtime dependencies (FastAPI, SQLAlchemy, Alembic, scikit-learn, etc.)
    ├── requirements-dev.txt         # Dev dependencies (httpx==0.28.1, pytest==8.3.4)
    ├── vigil.db                     # Existing SQLite database (~2.99 MB, preserved)
    ├── venv/                        # Local Python 3.12.1 virtual environment
    ├── app/
    │   ├── __init__.py
    │   ├── main.py                  # FastAPI app, lifespan, api_router, StaticFiles mount
    │   ├── cli.py                   # init-demo and evaluate CLI commands
    │   ├── core/                    # Centralized config, database engine/session, security boundary
    │   │   ├── config.py
    │   │   ├── database.py
    │   │   └── security.py
    │   ├── api/                     # Central API router, system & website routes
    │   │   ├── router.py
    │   │   ├── system.py
    │   │   └── website.py
    │   ├── models/                  # Domain ORM models (legacy + platform foundation)
    │   │   ├── __init__.py
    │   │   ├── organization.py
    │   │   ├── user.py
    │   │   ├── subject.py
    │   │   ├── device.py
    │   │   ├── event.py
    │   │   ├── alert.py
    │   │   ├── audit.py
    │   │   └── incident.py          # Architectural placeholder docstring for future entities
    │   ├── schemas/                 # Modular Pydantic schemas
    │   ├── modules/
    │   │   ├── insider_threat/      # Canonical detection engine (features, rules, ml, scoring, pipeline, evaluation, router)
    │   │   └── ...                  # Planned domain module boundaries (auth, users, devices, events, ransomguard, incidents, copilot, knowledge, pqc, audit, reports)
    │   ├── services/                # Shared cross-module service boundary (planned)
    │   └── [compat wrappers]        # config.py, db.py, features.py, rules.py, ml.py, scoring.py, pipeline.py, evaluation.py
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
- **Development Dependencies (`backend/venv/`):** Installed `backend/requirements-dev.txt` (`httpx==0.28.1`, `pytest==8.3.4`, and required sub-dependencies `certifi`, `httpcore`, `iniconfig`, `packaging`, `pluggy`) without upgrading or modifying runtime dependencies.
- **Baseline Test Execution (`cd backend && venv/bin/pytest -v`):**
  - **Total tests:** 25
  - **Passed:** 25
  - **Failed:** 0
  - **Skipped:** 0
  - **Warnings:** 1 (`starlette/testclient.py:40: DeprecationWarning: The anyio.abc.BlockingPortal alias is deprecated, use anyio.from_thread.BlockingPortal instead.`)
  - **Execution time:** 2.51s
- **Application Startup Status:** `from app.main import app` succeeded cleanly in `backend/venv/bin/python` (Python 3.12.1), loading `VIGIL API 1.0.0`.
- **Git Status:** Initialized on branch `main`. Initial baseline commit `5f6523e66e30e5edf310c547703a3729d82b0d58` (`5f6523e`) created with 31 safe repository files (excluding `backend/venv/`, `backend/vigil.db`, `backups/`, `__pycache__/`, `.pytest_cache/`).

---

## 7. Current Known Security Issues

*All four baseline security gaps from P1.1 have been resolved in P1.6:*
1. ~~Fail-open Admin Authentication~~ — **Resolved (P1.6):** Replaced `X-Admin-Key` with fail-closed HTTP-only session cookie authentication (`vigil_session`) backed by `user_sessions`.
2. ~~Client-Supplied Analyst Identity~~ — **Resolved (P1.6):** `POST /api/alerts/{alert_id}/review` ignores any `body.analyst` field and derives `reviewed_by` and `AuditLog.actor` strictly from the authenticated session (`current_user.email`).
3. ~~No User Accounts / RBAC / Session Auth~~ — **Resolved (P1.6):** Implemented Argon2id password hashing (`argon2-cffi==23.1.0`), `users` + `user_sessions` tables, admin-controlled provisioning, session expiry/revocation, and 3-role RBAC (`administrator`, `security_analyst`, `employee`).
4. ~~Unauthenticated Read Endpoints~~ — **Resolved (P1.6):** `/api/stats`, `/api/user-days`, `/api/alerts`, `/api/alerts/{id}`, `/api/audit`, `/api/export/alerts`, `/api/evaluation`, `/api/users`, `/api/organization`, `/api/devices`, `/api/employee/me`, and `GET /api/contact` now enforce authentication and role checks.

*Remaining operational note:* Set `VIGIL_COOKIE_SECURE=true` in production HTTPS deployments (defaults to `false` for local HTTP development).

---

## 8. Migration Requirements & Database/Security Design Rules

### Migration Architecture & Commands
- **Alembic Configuration:** `backend/alembic.ini` + `backend/alembic/env.py` bound to `app.core.database.Base.metadata` and `DATABASE_URL` (with `VIGIL_DB_URL` and local SQLite fallback).
- **Initial Revision (`0001_baseline`):** Distinguishes:
  - **A. Legacy tables preserved:** `events`, `user_days`, `alerts`, `audit_log`, `contact_messages`.
  - **B. New platform foundation tables:** `organizations`, `users`, `subjects`, `devices`, `endpoint_agents`.
  - **C. Future entities (deferred to respective milestones):** `incidents`, `incident_evidence`, `investigation_notes`, `response_actions`, `protected_folders`, `agent_configurations`, `knowledge_documents`, `knowledge_chunks`, `ai_investigations`, `pqc_keys`, `pqc_operations`.
- **Commands (from `backend/`):**
  - Generate offline PostgreSQL SQL: `venv/bin/alembic -x url=postgresql://user:pass@localhost/vigil upgrade head --sql`
  - Apply migrations: `venv/bin/alembic upgrade head`
  - Roll back one revision: `venv/bin/alembic downgrade -1`
- **Neon PostgreSQL Status:** **Connected & Schema Migrated.**
  - Driver: `psycopg==3.2.3` with system `libpq` (`140021`, `pq.__impl__ == 'python'`).
  - `DATABASE_URL` stored securely in gitignored `backend/.env` (`.env.example` restored to placeholder) and loaded via `python-dotenv` (`override=False`) in `app/core/config.py`.
  - Live Server: `PostgreSQL 18.7 (1a43115) on aarch64-unknown-linux-gnu` (`neondb`, schema `public`).
  - Initial inspection confirmed `neondb` was completely empty (`Tables: []`, no `alembic_version`).
  - Applied `venv/bin/alembic upgrade head` -> `0002_auth_sessions (head)` (`0001_baseline` + `0002_auth_sessions`); all 11 domain/legacy tables + `alembic_version` exist in `public` with `0` rows imported.
- **Data Migration Pending Approval:** Historical SQLite records (`11,732` events, `880` user-days, `24` alerts, `4` audit logs, `2` contact messages) remain preserved in `backend/vigil.db` and have **not** been imported into `neondb` yet (awaiting explicit import approval).

### Legacy-to-New Migration Mapping (`backend/scripts/migrate_legacy.py`)
| Source (`vigil.db`) | Target Table(s) | Mapping & Provenance Rules |
|---|---|---|
| `events` (11,732) | `events` | Preserves `id`, `timestamp`, `user_id`, `department`, `role`, `event_type`, `device_id`, `resource`, `sensitivity`, `size_mb`, `file_ext`. Idempotent via `ON CONFLICT (id) DO NOTHING` + PG sequence sync. |
| `user_days` (880) | `user_days` | Preserves `id`, `user_id`, `department`, `role`, `day`, `features`, `rule_points`, `ml_percentile`, `risk_score`, `severity`, `reasons`, `updated_at`. |
| `alerts` (24) | `alerts` | Preserves `id`, `user_id`, `department`, `day`, `risk_score`, `severity`, `status`, `reasons`, `created_at`, `reviewed_by`, `review_notes`, `reviewed_at`. |
| `audit_log` (4) | `audit_log` | Preserves `id`, `at`, `actor` (as historical text), `action`, `target`, `detail`. |
| `contact_messages` (2) | `contact_messages` | Preserves `id`, `at`, `name`, `email`, `company`, `subject`, `message`. |
| Distinct `events.user_id` (40) | `subjects` | Derives monitored `subjects` (`subject_key = user_id`), marking `is_synthetic = True` only when `user_id` is present in `backend/data/vigil_events.csv`. Never creates login `users`. |
| Distinct `events.device_id` (95) | `devices` | Derives `devices` (`device_key = device_id`) linked to `subjects.id` when single-owner. Never invents `endpoint_agents`. |

### Isolated Migration Rehearsal Results (SQLite & PostgreSQL 18.7)
- **SQLite Fixture (`tests/rehearsal_target.db`, removed):**
  - Run 1 imported all 5 legacy tables (`11,732` events, `880` user_days, `24` alerts, `4` audit_log, `2` contact_messages) + `40` subjects + `95` devices (`0` login users, `0` endpoint agents).
  - Run 2 (Idempotency): `inserted = 0` across all 7 tables; `PRAGMA integrity_check` = `ok`; `PRAGMA foreign_key_check` = `[]`.
- **PostgreSQL 18.7 Isolated Temp DB (`vigil_rehearsal_tmp` on Neon, dropped cleanly after verification):**
  - Applied `0001_baseline`, ran `migrate_legacy_db` twice:
    - Run 1 & Run 2 target counts identical: `events`: 11,732, `user_days`: 880, `alerts`: 24, `audit_log`: 4, `contact_messages`: 2, `subjects`: 40, `devices`: 95 (`0` login users, `0` endpoint agents).
    - Verified sample Event #1 (`id=1, user=U007, ts=2026-10-01T08:01:00`), Alert #1 (`id=1, user=U006, status=open, score=67.5`), AuditLog #1 (`id=1, actor=Analyst, action=alert_reviewed`), `0` FK orphans across 95 linked devices, and `events_id_seq = 11732`.
    - Fixed `migrate_legacy.py` `_insert_ignore` to compute `inserted = after - before` instead of relying on `cursor.rowcount` (which psycopg3 returns as `-1` on multi-row `ON CONFLICT DO NOTHING`).

### Database & Security Design Rules
- Actual login `users` (Administrator, Security Analyst, Employee) and monitored `subjects` (e.g., `U001`) are strictly separate entities.
- Event origin (`simulated` vs `endpoint_agent`) must be explicit and traceable.
- Event identifiers must support idempotent ingestion.
- Agent credentials (`endpoint_agents.api_key_hash`) are per-device and never stored in plaintext.
- User passwords (`users.password_hash`) must never be stored in plaintext.
- Audit actors must be derived from authenticated sessions once authentication is implemented in P1.4.
- Analyst approval is required for containment except for narrowly defined safe automatic responses.
- Database migrations must be reversible where practical.
- Existing historical data must never be silently discarded, and production initialization must not reset existing records.

---

## 9. Phase & Milestone Tracking

- **Current Phase:** Phase 1 — Foundation, Protection, and Core Backend Modernization *(Completed)*
- **Completed Phases:** Phase 1 (P1.1–P1.11)
- **Completed Milestones:**
  - **P1.1 — Repository Foundation and Baseline Protection** *(Completed)*
    - Repository structure, dependencies, database, models, datasets, and assets inspected.
    - Verified SQLite backup created at `backups/vigil_baseline_2026-12-11.db` (`PRAGMA integrity_check` = `ok`, exact row counts verified).
    - `AGENTS.md`, `VIGIL_PROGRESS.md`, and `.gitignore` created.
    - Baseline test inventory and dependency gap documented without modifying detection logic or existing data.
  - **P1.2 — Git Initialization and Verified Test Baseline** *(Completed)*
    - Initialized Git repository on `main`, verified `.gitignore` exclusions, and created initial baseline commit `5f6523e` (31 files).
    - Installed `backend/requirements-dev.txt` (`httpx==0.28.1`, `pytest==8.3.4`) into `backend/venv/`.
    - Executed full backend test suite (`25 passed, 0 failed, 0 skipped, 1 warning in 2.51s`) with zero source code modifications required.
    - Re-verified `backend/vigil.db`, `backups/vigil_baseline_2026-12-11.db`, datasets, trained model, and `app.main:app` import.
  - **P1.3 — Modular Monolith and Database Migration Foundation** *(Completed, commit `875f4bd`)*
    - Refactored `backend/app/` into a modular monolith (`core/`, `api/`, `models/`, `schemas/`, `modules/insider_threat/`, `modules/` boundaries, `services/`) while preserving all legacy import paths via compatibility wrappers.
    - Centralized `DATABASE_URL` / `VIGIL_DB_URL` configuration with PostgreSQL pooling and SQLite fallback, plus `.env.example` with placeholders only.
    - Added foundational domain models (`Organization`, `User`, `Subject`, `Device`, `EndpointAgent`) alongside preserved legacy models (`Event`, `UserDay`, `Alert`, `AuditLog`, `ContactMessage`).
    - Installed `alembic==1.14.0`, configured `backend/alembic.ini` and `backend/alembic/env.py`, created reversible baseline revision `0001_baseline`, verified offline PostgreSQL SQL generation and temporary SQLite fixture `upgrade head` / `downgrade base`.
    - Verified `25 passed, 1 warning in 2.99s` via `pytest`, verified `app.main:app` import, and verified `backend/vigil.db` + `backups/vigil_baseline_2026-12-11.db` remain untouched.
  - **P1.4 — Neon PostgreSQL Readiness and Legacy Migration** *(Completed, commit `25d9860`)*
    - Committed P1.3 baseline (`875f4bd`).
    - Installed `psycopg==3.2.3` in `backend/venv/`, updated `backend/requirements.txt`, normalized `postgres://` and `postgresql://` to `postgresql+psycopg://` in `app/core/config.py` and `alembic/env.py`, and verified offline PostgreSQL engine construction (`Dialect: postgresql Driver: psycopg`).
    - Reviewed `0001_baseline_and_platform_foundation.py` (all 10 tables, FKs, indexes, unique constraints, and downgrade ordering verified).
    - Implemented idempotent legacy migration script `backend/scripts/migrate_legacy.py` and completed isolated SQLite rehearsal + idempotency verification (`inserted=0` on second run, `PRAGMA integrity_check` = `ok`, `PRAGMA foreign_key_check` = `[]`).
    - Verified `25 passed, 1 warning in 1.63s` via `pytest` and verified `backend/vigil.db` + `backups/vigil_baseline_2026-12-11.db` remain unchanged.
  - **P1.5 — Live Neon PostgreSQL Integration and Migration Verification** *(Completed, commit `a5d9f2d`)*
    - Committed P1.4 baseline (`25d9860`).
    - Moved Neon `DATABASE_URL` from `.env.example` into gitignored `backend/.env` and restored `.env.example`; updated `app/core/config.py` (`load_dotenv`) and `tests/conftest.py` (ensures pytest always uses `test_vigil.db`).
    - Verified `psycopg==3.2.3` with system `libpq` (`140021`) and live Neon `PostgreSQL 18.7` connectivity.
    - Inspected `neondb` (`public` empty, `0` tables), applied `alembic upgrade head` -> `0001_baseline (head)`, and verified all 10 tables exist with `0` rows.
    - Executed isolated PostgreSQL rehearsal on temporary `vigil_rehearsal_tmp` DB (Run 1 + Run 2 idempotency, sequence sync `events_id_seq=11732`, `0` FK orphans) and dropped `vigil_rehearsal_tmp`.
    - Final verification: `25 passed, 1 warning in 2.04s` via `pytest`, `app.main:app` import OK, `backend/vigil.db` + `backups/vigil_baseline_2026-12-11.db` intact, and Git history/remotes confirmed free of committed real credentials.
  - **P1.6 — Complete Authentication and RBAC Implementation** *(Completed, commit `c8c65d3`)*
    - Installed `argon2-cffi==23.1.0` in `backend/venv/` and updated `backend/requirements.txt`.
    - Added `UserSession` model and `User.subject_id` in `app/models/user.py` + Alembic migration `0002_auth_sessions_and_rbac.py`; applied to Neon `neondb` (`0002_auth_sessions (head)`, `0` rows).
    - Implemented Argon2id password hashing, HTTP-only session cookies (`vigil_session`), session expiry & revocation, session-fixation protection, and 3-role RBAC (`administrator`, `security_analyst`, `employee`) in `app/core/security.py`, `app/modules/auth/router.py`, and `app/modules/users/router.py`.
    - Protected all sensitive APIs (fail-closed `401`/`403`) and derived `reviewed_by` and `AuditLog.actor` strictly from authenticated sessions; added `create-admin` CLI command in `app/cli.py`.
    - Built `site/login.html` and updated `site/dashboard.html` with authenticated route protection, logout/expiry handling, and role-aware views.
    - Updated `test_api.py` and added `test_auth_rbac.py`; full backend test suite: `32 passed, 1 warning in 3.46s`.
  - **P1.7 — Endpoint Agent, RansomGuard and Insider Threat Integration** *(Completed, commit `bc551e1`)*
    - Added `Event.origin` (`simulated` vs `endpoint_agent`), `Event.external_event_id` (deduplication), `ProtectedFolder`, and `ContainmentAction` models + Alembic migration `0003_endpoint_agent_and_ransomguard.py`; applied to Neon `neondb` (`0003_endpoint_ransomguard (head)`, `0` rows).
    - Implemented per-device agent authentication (`require_agent`), admin agent registration (`POST /api/agents/register`), agent health (`GET /api/agents`), protected folder CRUD (`GET/POST/DELETE /api/protected-folders`), and agent sync/heartbeat (`GET /api/agent/config`, `POST /api/agent/heartbeat`).
    - Implemented RansomGuard burst detector (`app/modules/ransomguard/detector.py`) with noise filtering and analyst-approved containment workflow (`/api/ransomguard/status`, `/api/ransomguard/containment`, `/api/ransomguard/containment/{id}/decide`), integrated with the existing insider-threat scoring pipeline via `POST /api/agent/events`.
    - Built Python stdlib macOS endpoint agent under `agent/vigil_agent/` (`config.py`, `queue.py` SQLite offline queue, `monitor.py` low-resource snapshot diffing, `client.py`, `runner.py`, and `agent/README.md` install/run/manual-test guide).
    - Added `backend/tests/test_agent_ransomguard.py`; full backend test suite: `36 passed, 1 warning in 4.39s`.
  - **P1.8 — Incident Management, Threat Correlation and Investigation Workflow** *(Completed, commit `fa79730`)*
    - Added `Incident`, `IncidentAlert`, `InvestigationNote` models and `ContainmentAction.incident_id` + Alembic migration `0004_incidents_and_correlation.py`; applied to Neon `neondb` (`0004_incidents_correlation (head)`, `0` historical rows).
    - Implemented deterministic, explainable threat correlation engine (`app/modules/incidents/correlator.py`) clustering open/escalated alerts within a 3-day window by shared monitored subject, shared device, and shared indicators, preserving `Event.origin` (`endpoint_agent` vs `simulated`) and preventing duplicate incidents via `correlation_key`.
    - Implemented full incident lifecycle, search/filtering/sorting/pagination, chronological investigation timeline, investigation notes, manual alert link/unlink, and containment integration (`app/modules/incidents/router.py`), enforcing `security_analyst`/`administrator` RBAC (`403` for `employee`) and session-derived audit actors.
    - Extended `site/dashboard.html` with Incident & Correlation list, filters, detail timeline, assignment/status/severity controls, investigation notes, and containment decision actions.
    - Added `backend/tests/test_incidents_correlation.py`; full backend test suite: `39 passed, 1 warning in 5.04s`.
  - **P1.9 — AI Security Copilot, RAG and Post-Quantum Cryptography** *(Completed, commit `5da7760`)*
    - Installed `openai==1.58.1`, `pypdf==5.1.0`, `kyber-py==1.2.0`, `dilithium-py==1.5.1`, and `python-multipart==0.0.19` in `backend/venv/` and updated `backend/requirements.txt`.
    - Added `KnowledgeDocument`, `KnowledgeChunk`, `AIInvestigation`, `PQCKey`, and `PQCOperation` models + Alembic migration `0005_rag_copilot_and_pqc.py`; applied to Neon `neondb` (`0005_rag_copilot_pqc (head)`, `0` historical rows).
    - Implemented local-embedding RAG (`app/modules/knowledge/rag.py`, `router.py`) using `HashingVectorizer` (256-dim L2-normalized) + `numpy` cosine similarity over `.txt`/`.md`/`.pdf` documents (with page numbers, 5 MB limit, path-traversal sanitization, re-indexing, deletion) and RBAC-gated operational VIGIL context, with prompt-injection neutralization.
    - Implemented AI Security Copilot (`app/modules/copilot/service.py`, `router.py`) with configurable `OPENAI_MODEL` (default `gpt-4o-mini`), `OPENAI_MAX_INPUT_CHARS=6000`, `OPENAI_MAX_OUTPUT_TOKENS=600`, `OPENAI_TIMEOUT_SECONDS=20.0`, `max_retries=0`, request-hash caching, and graceful `unavailable`/`quota_exhausted` handling.
    - Implemented PQC demonstration module (`app/modules/pqc/service.py`, `router.py`) using `kyber_py.ml_kem.ML_KEM_768` (FIPS 203) and `dilithium_py.ml_dsa.ML_DSA_65` (FIPS 204), storing private keys server-side only and never returning them in API responses.
    - Extended `site/dashboard.html` with Incident AI Copilot panel, Knowledge Base upload/delete table, and PQC demonstration controls.
    - Added `backend/tests/test_ai_rag_pqc.py` (with mocked OpenAI client, zero live API expenditure); full backend test suite: `42 passed, 1 warning in 6.21s`.
  - **P1.10 — Complete React Frontend & Unified Security Command Center** *(Completed, commit `519bfc8`)*
    - Created unified React + TypeScript + Vite + Tailwind CSS application under `frontend/` (`src/app/`, `src/components/`, `src/layouts/`, `src/pages/`, `src/features/`, `src/services/`, `src/types/`, `src/styles/`).
    - Extracted embedded base64 intro video from `site/index.html` into `frontend/public/assets/vigil-intro.mp4` (5.79 MB) and preserved `vigil-logo.png` in `frontend/public/assets/vigil-logo.png`.
    - Implemented centralized `apiFetch` (`credentials: "include"`), `AuthContext` (`/api/auth/me`, `/api/auth/login`, `/api/auth/logout`), `ProtectedRoute`, and role-aware `CommandLayout` for `administrator`, `security_analyst`, and `employee`.
    - Built Public `HomePage`, `LoginPage`, `OverviewPage`, `IncidentsPage`, `EndpointsPage`, `CopilotPage`, `PqcPage`, `ReportsPage`, `AdminPage`, and `EmployeePage` wired to all live FastAPI endpoints.
    - Updated `backend/app/main.py` and `backend/app/core/config.py` to serve `frontend/dist/` with SPA fallback (retaining `site/` as fallback if `dist` is absent).
    - Verified `tsc --noEmit` (0 errors), `vitest run` (`5 passed`), `vite build`, and `pytest -v` (`42 passed, 1 warning in 6.65s`).
  - **P1.11 — Final Integration, Security Validation & Expo Readiness** *(Completed)*
    - Conducted security audit (`pip check` clean, `npm audit --omit=dev` 0 prod vulnerabilities, zero dangerous DOM/SQL sinks).
    - Added HTTP security headers middleware (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `Cache-Control: no-store` on `/api/auth/`), configurable `VIGIL_CORS_ORIGINS`, and sliding-window login brute-force rate limiting (`10` attempts / `5` min -> `429`).
    - Added `backend/tests/test_e2e_security_expo.py` and fixed async test assertion in `frontend/src/test/app.test.tsx`.
    - Created `docs/EXPO_DEMO_GUIDE.md` (5-scenario expo walkthrough) and `docs/SECURITY_ASSESSMENT.md`.
    - Final verification: `44 passed, 1 warning in 8.39s` (backend pytest), `5 passed` (frontend Vitest), `tsc --noEmit` 0 errors, `vite build` clean, Neon `0005_rag_copilot_pqc (head)` (`0` historical rows), `backend/vigil.db` + `backups/vigil_baseline_2026-12-11.db` untouched.
- **Pending Tasks:**
  - Execute approved legacy data import (`backend/scripts/migrate_legacy.py`) into live Neon `neondb` when authorized.

---

## 10. Known Technical Risks

- **Local-only Git repository:** Git is initialized locally with no remote configured yet; off-machine backups are recommended once a remote is set up.
- **Large embedded video in `site/index.html`:** `site/index.html` is ~9.79 MB due to an embedded base64 MP4 video; must be preserved carefully during future frontend work.
- **Synthetic evaluation optimism:** As documented in `README.md` and `evaluation.json`, current ML/rule metrics reflect synthetic data and must not be treated as real-world detection accuracy.
- **Initial Admin Bootstrap:** On a fresh Neon database, run `python -m app.cli create-admin --email ... --name ...` before signing in to `login.html` / `dashboard.html`.

---

## 11. Important Decisions

- **Backup Strategy:** Stored SQLite baseline backup in `backups/vigil_baseline_2026-12-11.db` using `sqlite3 .backup` and excluded `backups/` and `*.db` in `.gitignore` so local databases and backups remain preserved on disk while never being committed to Git.
- **Strict Baseline Preservation:** Kept `backend/vigil.db`, `backend/data/*`, `backend/models/*`, `site/*`, and `backend/app/*` completely untouched during P1.1.
