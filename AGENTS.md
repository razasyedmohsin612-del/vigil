# AGENTS.md — VIGIL Project Instructions

## 1. Product Identity

**VIGIL** — Intelligent Enterprise Threat Defense Platform.

## 2. Approved Target Architecture

- **Frontend:** React + TypeScript + Tailwind CSS
- **Backend:** Python + FastAPI (modular monolith)
- **Database:** Neon PostgreSQL
- **ORM:** SQLAlchemy
- **Database Migrations:** Alembic
- **Endpoint Agent:** Python-based macOS agent
- **AI Provider:** OpenAI API
- **Knowledge Retrieval:** RAG with local embeddings
- **Post-Quantum Cryptography:** ML-KEM and ML-DSA

## 3. Core Capabilities

- Insider-threat detection
- Real-time macOS endpoint monitoring
- RansomGuard
- AI-assisted security investigation
- Knowledge Intelligence and RAG
- Post-Quantum Cryptography
- Threat correlation and incident management
- Enterprise Security Command Center

## 4. Engineering Principles

- **Preserve existing working functionality:** Refactor incrementally; never break or discard the working insider-threat detection pipeline, scoring logic, datasets, trained models, evaluation artifacts, or static site assets without an explicit, verified replacement.
- **Prefer incremental refactoring:** Evolve the modular monolith step by step rather than rewriting everything from scratch.
- **Avoid unnecessary dependencies:** Keep the dependency footprint minimal and justified.
- **Follow secure coding practices:** Validate all inputs, sanitize outputs, use parameterized queries via SQLAlchemy, and enforce least privilege.
- **Use typed interfaces and clear module boundaries:** Use Python type hints, Pydantic schemas, and TypeScript types across module and API boundaries.
- **Keep detection independent of OpenAI availability:** Core rule-based and ML threat detection must operate deterministically and locally even if external AI APIs are unavailable.
- **Keep simulated events distinguishable from genuine endpoint events:** Clearly tag and separate synthetic/demo telemetry from live macOS endpoint agent telemetry.
- **Enforce permissions on the backend:** Never rely on frontend checks for authorization or access control.
- **Never trust client-supplied analyst identities:** Derive actor/analyst identity exclusively from verified backend authentication/session state.
- **Never expose secrets in frontend code:** Keep API keys, database URLs, signing keys, and credentials strictly on the backend.
- **Never silently discard existing database records:** Protect historical events, user-days, alerts, and audit logs; never run destructive resets on live or baseline data.
- **Do not claim functionality is implemented unless it has been tested:** Verify behavior with actual test execution or observed runtime checks before reporting completion.

## 5. Development Rules

- **Inspect before modifying:** Always read existing code, configuration, and tests before making changes.
- **Group related changes into meaningful milestones:** Keep each milestone focused and verifiable.
- **Run relevant tests after changes:** Execute the test suite after modifications and report exact results.
- **Do not modify unrelated modules:** Keep changes tightly scoped to the current milestone.
- **Do not introduce fake security functionality:** Do not stub out security checks, auth, or cryptography with mock/no-op implementations presented as real.
- **Document important architectural decisions:** Record decisions, trade-offs, and progress in `VIGIL_PROGRESS.md`.
- **Avoid unnecessary refactoring:** Do not churn working code outside the task scope.
- **Use environment variables for configuration:** Never hardcode environment-specific URLs, secrets, or credentials.
- **Never commit sensitive or generated artifacts:** Never commit `.env` files, database credentials, API keys, virtual environments, local databases, backups, or generated sensitive data.
