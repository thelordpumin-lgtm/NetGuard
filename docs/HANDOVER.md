# NetGuard — Phase 1 Handover Document (Section 21)

---

## 1. Current Project Status
- **Current Phase:** **Phase 1 Complete** — **Phase 2 Pending Approval**
- **Summary:** วางโครงสร้าง Backend Core, ฐานข้อมูล SQLAlchemy 2.x (10 ตาราง), Server-side `ScopeGuard`, Seed Service (RFC 5737 Demo Lab), Phase 1 REST APIs (`/health`, `/devices`, `/settings`, `/settings/scopes`, `/audit-logs`), เอกสารออกแบบ/แผนทดสอบครบชุด, และชุดทดสอบ Phase 1 (`13 passed, 0 failed`)

---

## 2. Completed Features (Phase 1)
- **Core Configuration & Database (`backend/app/core/`):**
  - `config.py`: `Settings` (`pydantic_settings.BaseSettings`), `get_settings()`, `cors_origins_list`, `detect_nmap_path()`
  - `database.py`: SQLAlchemy 2.x `Base(DeclarativeBase)`, `utc_now()`, `create_engine_from_url()` (SQLite `PRAGMA foreign_keys=ON` & `PRAGMA journal_mode=WAL`), `SessionLocal`, `get_db()`, `init_db()`
  - `exceptions.py`: `NetGuardError` hierarchy (`404`/`409`/`403`/`422`/`429`/`504`) + global handlers returning uniform `{"error": {"code", "message", "details"}}` without traceback leaks
  - `scope_guard.py`: Server-side `ScopeGuard` enforcing `DEMO_MODE` RFC 5737 bounds (`192.0.2.0/24`), explicit RFC 1918 allowlisting (no auto-allow), hard `403` block on public/multicast/link-local/unspecified/reserved/IPv6 ranges, CIDR size (`>= /24`), and per-run host caps (`<= 64`)
- **10-Table Relational Schema (`backend/app/models/`):**
  - `devices`, `monitoring_jobs`, `monitoring_results`, `authorized_scopes`, `assessments`, `assessment_results`, `security_findings`, `alerts`, `settings`, `audit_logs` พร้อม PK/FK Cascade rules, Check/Unique Constraints และ Composite Indexes
- **Idempotent Seeding (`backend/app/services/seed_service.py`):**
  - สร้าง 6 Default Settings, Scope `RFC 5737 Demo Lab` (`192.0.2.0/24`), และ 6 Demo Devices (`192.0.2.1`–`192.0.2.30`, `is_demo=True`, no real credentials)
- **Phase 1 REST APIs & App Entrypoint (`backend/app/api/v1/`, `schemas/`, `repositories/`, `services/`, `main.py`):**
  - `GET /api/v1/health`
  - `GET/POST/PATCH/DELETE /api/v1/devices` (search `q`, filters, pagination, duplicate IP `409`, audit logging)
  - `GET/PUT /api/v1/settings`
  - `GET/POST/PATCH/DELETE /api/v1/settings/scopes` (`ScopeGuard` validation + committed `rejected` audit logs on `403`/`422`)
  - `GET /api/v1/audit-logs` (filtering & pagination)
- **Phase 1 Documentation & Test Suite:**
  - `docs/` (`PROJECT_SPECIFICATION.md`, `ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `API_DOCUMENTATION.md`, `SECURITY_SCOPE.md`, `ROADMAP.md`, `TEST_PLAN.md`, `TEST_REPORT.md`, `PROJECT_CHECKLIST.md`, `HANDOVER.md`) + `CHANGELOG.md`
  - `backend/tests/` (`conftest.py`, `test_health.py`, `test_devices.py`, `test_scope_guard.py`, `test_settings_and_audit.py`, `test_persistence.py`)

---

## 3. Incomplete Features (Phases 2–6)
- **Phase 2:** Monitoring Repositories/Services, Async Background Scheduler, Probers (`demo`, `icmp`, `tcp`), `/api/v1/monitoring/*`, `/api/v1/metrics/*`, and Monitoring Threshold Alerting
- **Phase 3:** Pluggable Assessment Runners (`demo`, `tcp_socket`, `nmap` with `shell=False`), Unexpected-Port & Risk Rule Engine, `/api/v1/assessments/*`, `/api/v1/findings/*`, `/api/v1/alerts/*`, and `/api/v1/reports/*` (JSON + Markdown/HTML export)
- **Phase 4:** React + TypeScript + Tailwind Frontend Dashboard (`frontend/`)
- **Phase 5:** Full Test Suite (`TC-07`–`TC-15`, `TC-18`–`TC-20`) + Security & Error Hardening
- **Phase 6:** Portfolio Polish, UI Screenshots (`screenshots/`), `README.md`, Checklist `10/10` sign-off

---

## 4. Architecture Summary
NetGuard ใช้โครงสร้าง **9-Layer Modular Monolith** แยกPresentation (`frontend/`, Phase 4) -> FastAPI Routers (`api/v1/`) -> Pydantic v2 Schemas (`schemas/`) -> Application Services (`services/`) -> Core & `ScopeGuard` (`core/`) -> Monitoring Engine (`monitoring/`, Phase 2) & Assessment Engine (`assessment/`, Phase 3) -> Repositories (`repositories/`) -> SQLAlchemy 2.x Models (`models/`) -> SQLite WAL (รองรับการย้ายไป PostgreSQL)

---

## 5. Technology & Dependency Versions

### Runtime (`backend/requirements.txt`)
- `Python`: `3.12.5` (`.venv`)
- `fastapi`: `0.166.0`
- `uvicorn`: `0.56.0`
- `SQLAlchemy`: `2.1.10`
- `pydantic`: `2.14.4` (`pydantic_core==2.50.5`)
- `pydantic-settings`: `2.16.4`
- `starlette`: `1.10.0`
- `anyio`: `4.16.0`
- `python-dotenv`: `1.2.4`
- `PyYAML`: `6.0.4`
- `opentelemetry-api`: `1.46.1`

### Dev / Test (`backend/requirements-dev.txt`)
- `pytest`: `9.2.0`
- `httpx`: `0.29.0`
- `httpcore`: `1.0.9`

---

## 6. Important Files
- `backend/app/main.py` — FastAPI factory, lifespan (`init_db` + `seed_defaults`), CORS, global exception handlers
- `backend/app/core/scope_guard.py` — Server-side allowlist & network range enforcement
- `backend/app/core/exceptions.py` — Uniform error envelope (`{"error": {"code", "message", "details"}}`)
- `backend/app/models/__init__.py` — Exports all 10 ORM models
- `backend/app/services/seed_service.py` — Idempotent RFC 5737 Demo Lab seeder
- `backend/tests/conftest.py` — Isolated per-test SQLite fixture with clean `.dispose()` teardown
- `.env.example` — Default safe environment template (`DEMO_MODE=true`)
- `docs/TEST_PLAN.md` & `docs/TEST_REPORT.md` — Test tracking & verbatim Phase 1 results

---

## 7. Setup Instructions
```powershell
cd C:\Users\thelo\.gemini\antigravity\scratch\NetGuard
Copy-Item .env.example .env
# Optional if recreating venv:
# python -m venv backend\.venv
# backend\.venv\Scripts\pip install -r backend\requirements-dev.txt
```

---

## 8. Run Instructions
```powershell
cd C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```
- OpenAPI Docs: `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/api/v1/health`

Run Phase 1 Tests:
```powershell
C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\.venv\Scripts\pytest.exe -v C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\tests
```

---

## 9. Actual Test Results
- **Command:** `backend\.venv\Scripts\pytest.exe -v backend\tests`
- **Outcome:** **13 passed, 0 failed** in `2.47s` (1 `StarletteDeprecationWarning` regarding `httpx` with `starlette.testclient`)
- **Passed TC IDs:** `TC-01, TC-02, TC-03, TC-04, TC-05, TC-06, TC-16, TC-17` (plus `/health`, `/openapi.json`, `404` missing device, valid scope authorization, and settings/audit filtering)
- **Pending TC IDs:** `TC-07..TC-15, TC-18..TC-20` (awaiting Phases 2–5)

---

## 10. Known Bugs & Environment Notes
- **Known Bugs in Phase 1 APIs:** None observed (`13/13` tests pass).
- **Host Tooling Note:** External host tools `nmap` and `docker` are not currently installed on this workstation (they require Administrator PowerShell installation due to Windows UAC). `detect_nmap_path()` gracefully reports `nmap_available=false`, and `demo` / planned `tcp_socket` modes operate without `nmap`.

---

## 11. Security Limitations
- **Open Ports $\neq$ Confirmed Exploitable Vulnerabilities:** NetGuard performs defensive visibility and configuration/exposure checks only (no exploitation, no brute-force, no DoS).
- **Demo Mode Default:** With `DEMO_MODE=true`, NetGuard restricts scope and targets strictly to RFC 5737 (`192.0.2.0/24` etc.) and simulated results.
- **No Auth / RBAC in MVP Phase 1:** APIs are intended for local loopback (`127.0.0.1`) operator use; multi-user authentication is scoped for Post-MVP.

---

## 12. Remaining Tasks & Recommended Next Steps
1. Approve transition to **Phase 2 (Monitoring Engine, Probers, Metrics & Threshold Alerts)**.
2. Implement `monitoring` repositories, services, async scheduler, `demo`/`icmp`/`tcp` probers, `/api/v1/monitoring/*`, `/api/v1/metrics/*`, and `/api/v1/alerts/*` (monitoring alert trigger + ack/resolve).
3. Add Phase 2 unit & integration tests covering `TC-07`, `TC-08`, `TC-09`, `TC-13`, and `TC-18`.

---

## 13. Current Checklist Score
- **Portfolio Completion Checklist (`docs/PROJECT_CHECKLIST.md`):** **`0 / 10`** *(kept honestly at `0/10` until all MVP phases, frontend, full 20-case test suite, and screenshots are completed)*.
