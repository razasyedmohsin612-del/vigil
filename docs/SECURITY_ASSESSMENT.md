# VIGIL — Security Validation & Assessment (P1.11)

*Scope:* Static code review, dependency audit, automated security/RBAC test suite, and architectural verification of VIGIL through P1.11. This is an engineering security validation, not a third-party penetration test or production certification.

---

## 1. Controls Verified

- **Authentication & Sessions:** Argon2id password hashing (`argon2-cffi==23.1.0`), server-side `user_sessions` storing SHA-256 token hashes, HTTP-only `SameSite=Lax` cookies, session expiry, explicit logout revocation, and session-fixation prevention (prior token revoked on re-login).
- **Authorization (RBAC):** Backend-enforced `require_roles(...)` across all sensitive endpoints (`administrator`, `security_analyst`, `employee`), fail-closed `401`/`403` responses, and strict employee isolation (`/api/employee/me`).
- **Audit Integrity:** `Alert.reviewed_by`, `ContainmentAction.requested_by`/`decided_by`, `InvestigationNote.author`, and `AuditLog.actor` are derived exclusively from the verified backend session.
- **Endpoint Agent Auth & Path Safety:** Per-device `X-Device-Key` + `X-Agent-Key` verified via `hmac.compare_digest` on SHA-256 hashes; protected-folder validation blocks relative paths, `/`, and OS system directories.
- **SQL Injection & XSS:** Parameterized SQLAlchemy queries throughout; React JSX auto-escaping; zero `dangerouslySetInnerHTML`, `innerHTML`, or `eval()` sinks.
- **Prompt-Injection & AI Cost Controls:** RAG text sanitization (`[filtered-instruction]`), untrusted evidence block framing, `max_retries=0`, bounded input/output tokens, request caching, and graceful degradation when OpenAI is unavailable.
- **PQC Key Protection:** `private_key_b64` is never serialized in any API response or audit log.

---

## 2. Issues Found & Remediated in P1.11

| Severity | Finding | Remediation |
|---|---|---|
| Medium | Missing HTTP security response headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control: no-store` on auth) | Added `add_security_headers` HTTP middleware in `backend/app/main.py` |
| Medium | No configurable CORS policy for separate-origin dev/deployments | Added `VIGIL_CORS_ORIGINS` (`CORS_ORIGINS`) with explicit `CORSMiddleware` (disabled by default for same-origin) |
| Low/Medium | No brute-force throttling on `POST /api/auth/login` | Added sliding-window failed-login rate limiter (`10` attempts / `5` min per `(ip, email)` -> `429`) |

---

## 3. Residual Limitations & Production Recommendations

1. **In-Memory Login Rate Limiter:** `_FAILED_LOGINS` is process-local; use Redis/shared store in multi-worker production deployments.
2. **PQC Key Storage at Rest:** `PQCKey.private_key_b64` is stored base64-encoded in the DB for demonstration; wrap with KMS/HSM envelope encryption before production use.
3. **Pure-Python PQC (`kyber-py`, `dilithium-py`):** Suitable for demonstration and workflow validation, not FIPS-certified HSM cryptography.
4. **HTTPS Cookie Flag:** Set `VIGIL_COOKIE_SECURE=true` behind TLS in production.
5. **macOS Agent Polling:** `FolderMonitor` uses `os.scandir` polling rather than kernel EndpointSecurity/FSEvents.
6. **Dependency Audit:** `pip check` reported `No broken requirements found`; `npm audit --omit=dev` reported `0` production vulnerabilities (`{}`).
