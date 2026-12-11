# VIGIL

Insider threat and ransomware detection, built as a FastAPI service with a company website and an analyst dashboard.

- **Website:** `site/index.html` (served at `/`)
- **Analyst dashboard:** `site/dashboard.html` (served at `/dashboard.html`)
- **API:** FastAPI, interactive docs at `/docs`
- **Detection:** explainable rules, a personal baseline per user, and an Isolation Forest, combined into one risk score

## Project layout

```
VIGIL/
├── README.md
├── site/                      # static website and dashboard (served by the API)
│   ├── index.html
│   ├── dashboard.html
│   └── assets/vigil-logo.png
└── backend/
    ├── requirements.txt
    ├── requirements-dev.txt
    ├── app/
    │   ├── config.py          # thresholds, policy, paths (override with env vars)
    │   ├── db.py              # SQLAlchemy engine and session
    │   ├── models.py          # events, user-days, alerts, audit log, contact messages
    │   ├── schemas.py         # request validation (pydantic)
    │   ├── features.py        # events -> one feature row per user per day; baselines
    │   ├── rules.py           # explainable rules with plain-English reasons
    │   ├── ml.py              # Isolation Forest wrapper (unsupervised)
    │   ├── scoring.py         # combines rules + ML into a 0-100 risk score
    │   ├── pipeline.py        # ingest events, rescore, raise and update alerts
    │   ├── evaluation.py      # cross-validated evaluation against labels
    │   ├── cli.py             # init-demo and evaluate commands
    │   └── main.py            # HTTP API and static site
    ├── data/
    │   ├── generate_dataset.py
    │   ├── vigil_events.csv   # raw events (what the platform ingests)
    │   └── vigil_labels.csv   # ground truth, used only for evaluation
    ├── models/
    │   ├── isolation_forest.joblib
    │   └── evaluation.json
    └── tests/                 # unit and API tests
```

## Quick start

Requires Python 3.12+ and Node.js 20+.

### 1. Frontend (React + TypeScript + Tailwind CSS)

```bash
cd frontend
npm install
npm run build                        # outputs to frontend/dist/ (served by FastAPI)
# Or for hot-reload development alongside FastAPI:
npm run dev                          # http://127.0.0.1:5173 (proxies /api to :8000)
```

Run frontend tests with `npm test` (Vitest) and type-checking with `npm run typecheck`.

### 2. Backend (FastAPI)

```bash
cd backend
source venv/bin/activate
pip install -r requirements-dev.txt

alembic upgrade head                 # apply schema migrations
python -m app.cli create-admin --email admin@company.com --name "SOC Admin"
uvicorn app.main:app --reload        # http://127.0.0.1:8000
```

Then open:

- http://127.0.0.1:8000/ for the public VIGIL homepage
- http://127.0.0.1:8000/login to sign in to the Unified Security Command Center
- http://127.0.0.1:8000/docs for the OpenAPI documentation

Run backend tests with `pytest -v` from `backend/`.

Note: `python -m app.cli init-demo` resets the target database; never run it against live data.

## Documentation & Expo Demo

- [Expo Demonstration Guide](docs/EXPO_DEMO_GUIDE.md) — repeatable 5-scenario walkthrough
- [Security Validation & Assessment](docs/SECURITY_ASSESSMENT.md) — security controls, fixes, and residual limitations

## How detection works

For each user and day, the pipeline builds ten features: logons, after-hours logons, unfamiliar devices, unauthorised sensitive access, megabytes downloaded, external transfers, file modifications, file renames, changes with ransomware-style extensions, and canary-file hits.

Three layers feed one risk score from 0 to 100:

1. **Rules (up to 70 points).** Each rule has a plain-English reason, for example "Downloaded 1027 MB (+5.8 std devs vs. personal average of 147 MB)". Rules compare each day with that user's own earlier days, so there is no look-ahead. A user needs five prior days before z-score rules apply.
2. **Isolation Forest (up to 45 points).** It is unsupervised and fitted on features only. It adds points when a day is unusual compared with all users. Its reason lists the features that deviate most.
3. **Alert threshold (60).** The ML layer can add at most 45 points, so it cannot raise an alert on its own. Pure model signals are often noisy, and this rule keeps them from flooding analysts.

Severity: 80 and above is critical, 60 and above is high, 40 and above is medium, and below 40 is low.

Analysts can confirm, escalate, or dismiss an alert. Every decision is written to the audit log, and rescoring never overwrites a reviewed alert.

## Evaluation

`python -m app.cli evaluate` (or `init-demo`) runs 5-fold stratified cross-validation. The Isolation Forest is refitted in each fold, and labels are used only for scoring. Results are in `backend/models/evaluation.json` and on the dashboard.

On the demo data, the combined score at threshold 60 gives precision 0.80 and recall 1.00 across 880 user-days with 20 malicious. ML alone has precision about 0.43 at the top 5%, which is why it is capped below the threshold.

**These numbers are optimistic.** The data is synthetic, and the rules were written around the same signals the generator produces. Treat them as a check that the pipeline works. Real accuracy needs labelled real logs.

## Dataset

The demo dataset is generated by `backend/data/generate_dataset.py`. It has 40 users over 22 weekdays, about 11,700 events, six insiders, and two ransomware episodes. The ground-truth labels are in a separate file that the detection code never reads.

The public CMU CERT insider-threat dataset was the first choice, but it could not be downloaded in the build environment. To use real or CERT-format data, write events in the same columns as `vigil_events.csv`, then run `init-demo`.

## API

| Method | Path | Purpose | Auth |
|---|---|---|---|
| GET | `/api/health` | Health check | No |
| GET | `/api/stats` | Counts of events, user-days, and alerts | No |
| POST | `/api/events` | Ingest a batch of events and rescore affected users | Admin key |
| GET | `/api/user-days` | Scored user-days, filter by user or minimum risk | No |
| GET | `/api/alerts` | List alerts, filter by status or severity | No |
| GET | `/api/alerts/{id}` | One alert with its reasons | No |
| POST | `/api/alerts/{id}/review` | Confirm, escalate, or dismiss an alert | Admin key |
| GET | `/api/audit` | Audit log of analyst actions | Admin key |
| GET | `/api/export/alerts?format=csv\|json` | Export alerts | Admin key |
| GET | `/api/evaluation` | Latest evaluation results | No |
| POST | `/api/contact` | Website contact form | No |
| GET | `/api/contact` | Read contact messages | Admin key |

Admin endpoints check the `X-Admin-Key` header against the `VIGIL_ADMIN_KEY` environment variable. If that variable is not set, admin endpoints are open, which is fine for local demos only. Set it before any deployment.

## Configuration

Settings live in `backend/app/config.py`. The main ones are:

| Setting | Default | Meaning |
|---|---|---|
| `ALERT_THRESHOLD` | 60 | Risk score that raises an alert |
| `ML_WEIGHT` | 45 | Maximum points the ML layer adds |
| `MIN_BASELINE_DAYS` | 5 | Prior days needed before personal baselines apply |
| `BULK_DOWNLOAD_MB` | 500 | Absolute bulk-download trigger |
| `EXTERNAL_TRANSFER_MB` | 50 | External transfer trigger |
| `SENSITIVE_AUTHORIZED_DEPTS` | Finance, HR, IT and Security | Departments allowed to read sensitive resources |

Environment variables: `VIGIL_DB_URL` (defaults to SQLite in `backend/`) and `VIGIL_ADMIN_KEY`.

## Not included yet

- **Login and user accounts.** The dashboard uses a shared admin key for now.
- **Deployment and the QR code.** These come later. The app already serves the website and API from one origin, so it will work behind any HTTPS host.
- **Real data.** See the dataset note above.

## Contact

Email: razasyedmohsin612@gmail.com · Hours: 24/7
