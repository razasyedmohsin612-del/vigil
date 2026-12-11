# VIGIL — University Expo Demonstration Guide

## 1. Prerequisites & Startup Commands

- Python 3.12+ (`backend/venv/`)
- Node.js 20+ (`frontend/`)
- `backend/.env` configured locally with `DATABASE_URL` (and optional `OPENAI_API_KEY`)

```bash
# 1. Build React Command Center
cd frontend && npm install && npm run build

# 2. Apply migrations & ensure an administrator account exists
cd ../backend
source venv/bin/activate
alembic upgrade head
python -m app.cli create-admin --email admin@example.com --name "SOC Admin"

# 3. Start FastAPI (serves React SPA + API on :8000)
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/` for the public site and `http://127.0.0.1:8000/login` for the Command Center.

## 2. Demo Accounts & Roles

Provision these accounts in **Administration** (`/app/admin`) while signed in as `administrator`:
- **Administrator:** `admin@example.com` (manages users, devices, protected folders, org settings)
- **Security Analyst:** `analyst@example.com` (investigates alerts/incidents, runs Copilot/RAG, approves containment, runs PQC lab)
- **Employee:** `employee@example.com` (views only `/app/employee` self-service account & assigned devices)

---

## 3. Repeatable 5-Scenario Demo Sequence

### Scenario 1 — Insider Threat Detection (Simulated Telemetry)
1. As `administrator`, ingest a clearly labelled `origin: "simulated"` batch via `POST /api/events` (e.g., 8 days of normal baseline + 1 after-hours bulk download + external transfer for `U900`).
2. Sign in as `security_analyst` and open **Overview & Alerts** (`/app/overview`).
3. **Expected Result:** Alert appears with severity `high`/`critical`, plain-English rule + Isolation Forest explanations. Confirm or Escalate the alert via the modal; verify `reviewed_by` and **Audit & Reports** (`/app/reports`) record `analyst@example.com`.

### Scenario 2 — RansomGuard & macOS Endpoint Monitoring
1. Create a temporary harmless folder: `mkdir -p /tmp/vigil_expo_test`.
2. As `administrator`:
   - Add `/tmp/vigil_expo_test` in **Endpoints & RansomGuard** (`/app/endpoints`).
   - Register device `MAC-EXPO-01` in **Administration** (`/app/admin`) and copy the one-time `api_key`.
3. Start the macOS agent in a separate terminal:
   ```bash
   cd agent
   VIGIL_SERVER_URL="http://127.0.0.1:8000" \
   VIGIL_DEVICE_KEY="MAC-EXPO-01" \
   VIGIL_AGENT_KEY="<paste_api_key>" \
   VIGIL_SUBJECT_ID="U950" \
   python3 -m vigil_agent.runner
   ```
4. Create and modify 1 benign `.txt` file in `/tmp/vigil_expo_test` -> verify `endpoint_agent` event is ingested without false-positive RansomGuard alert.
5. Create 10 harmless files and rename them to `*.locked` inside `/tmp/vigil_expo_test` (never touch real user files).
6. **Expected Result:** RansomGuard triggers an alert (`origin: "endpoint_agent"`). Note that the agent uses polling-based monitoring (`os.scandir`) and never deletes files or kills processes automatically.

### Scenario 3 — Incident Management & Threat Correlation
1. Open **Incidents** (`/app/incidents`) as `security_analyst` and click **Correlate Open Alerts**.
2. Click the generated incident (`INC-...`) to inspect:
   - Linked alerts and deterministic correlation explanation
   - Event-origin breakdown (`endpoint_agent` vs `simulated`)
   - Chronological timeline
3. Add an investigation note (`finding`), update status to `investigating`, request `isolate_folder` containment, and click **Approve**.
4. **Expected Result:** Containment status transitions `pending_approval` -> `approved`, and every action is recorded in the audit log under `analyst@example.com`.

### Scenario 4 — AI Security Copilot & Local RAG
1. Open **AI Copilot & RAG** (`/app/copilot`), upload a `.txt` or `.pdf` incident playbook, and search it via **Local-Embedding RAG Search**.
2. Open an incident in **Incidents** (`/app/incidents`) and click **Analyze Incident**.
3. **Expected Result:**
   - If `OPENAI_API_KEY` is configured: displays structured **Observed Facts**, **AI Interpretations (Advisory)**, and **Evidence References**.
   - If `OPENAI_API_KEY` is unset: clearly displays `unavailable` while RAG search and core detection continue working normally.

### Scenario 5 — Post-Quantum Cryptography (PQC) Demonstration
1. Open **PQC Lab** (`/app/pqc`) as `security_analyst`.
2. Generate an `ML-KEM-768` keypair and click **Run KEM Demo** -> verify `shared_secret_match=true`.
3. Generate an `ML-DSA-65` keypair and click **Sign & Verify** -> verify `valid=true`.
4. **Expected Result:** Demonstrates NIST FIPS 203/204 workflows with public-key fingerprints only (private keys never leave the backend) and clear demonstration labeling.

---

## 4. Cleanup After Demo

```bash
rm -rf /tmp/vigil_expo_test ~/.vigil/agent_queue.db
```
Stop the agent with `Ctrl+C` (graceful `SIGINT` shutdown).
