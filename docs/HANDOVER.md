# NetGuard — Phases 2–4 Handover Document (Section 21)

---

## 1. Current Project Status
- **Current Phase:** **Phases 1–4 Complete** — **Phases 5–6 Remaining** (Live Browser E2E, Clean-Install Check, Screenshots & Portfolio Sign-off)
- **Summary:** Backend ทั้งหมด (Core, 10-Table DB, `ScopeGuard`, Monitoring Engine + Async Scheduler, Pluggable Assessment Engines, Risk Classification, Alert Deduplication, 8-Section Reports + Sanitized CSV Exports) และ Frontend Dashboard (React 19 + TypeScript + Tailwind v4 + Recharts ครบ 8 หน้า) ทำงานและผ่านการทดสอบอัตโนมัติแล้ว (`34` backend pytest + `5` frontend vitest)

---

## 2. Completed Features (Phases 1–4)
- **Phase 1 Core & Inventory:** `config.py`, `database.py` (SQLite WAL + FK), `exceptions.py` (uniform error envelope), `scope_guard.py`, 10 SQLAlchemy 2.x models, `seed_service.py` (settings, `RFC 5737 Demo Lab`, 6 demo devices, `Default Demo Lab Monitor`), `/health`, `/devices`, `/settings`, `/settings/scopes`, `/audit-logs`
- **Phase 2 Monitoring, Metrics & Deduplicated Alerts:**
  - `backend/app/monitoring/` (`models.py`, `icmp_probe.py` `shell=False`, `tcp_probe.py`, `demo_probe.py`, `engine.py`, `scheduler.py`)
  - `/api/v1/monitoring/{summary,run,jobs,results,results/export.csv}`, `/api/v1/metrics/{overview,devices/{id}}`
  - `monitoring_failed` isolated from `offline` and excluded from availability %; `AlertService` deduplication (`dedup_key`, `occurrence_count`) + `/api/v1/alerts/{id}/{acknowledge,resolve}`
- **Phase 3 Pluggable Assessments, Findings & Reports:**
  - `backend/app/assessment/` (`demo_scanner.py`, `nmap_scanner.py` `shell=False`, `tcp_scanner.py`, `discovery.py`, `risk_rules.py`, `rate_limiter.py`, `engine.py`)
  - `/api/v1/assessments/{discovery,port-scan,,{id},{id}/import-devices}`, `/api/v1/findings/*`, `/api/v1/reports/{summary,export/csv}` (all 8 sections + formula-safe CSV)
- **Phase 4 React + TypeScript Dashboard (`frontend/`):**
  - 8 routes: `Overview` (`/`), `Devices` (`/devices`), `Network Monitoring` (`/monitoring`), `Security Assessment` (`/assessments`), `Alerts` (`/alerts`), `Reports` (`/reports` with `@media print` & CSV downloads), `Audit Logs` (`/audit-logs`), `Settings` (`/settings`)
  - Persistent header badge (`DEMO DATA MODE (RFC 5737)` / `AUTHORIZED LAB MODE`), shared `LoadingState`/`EmptyState`/`ErrorState`/`ConfirmDialog`/`ToastProvider`, contract-synced with backend schemas

---

## 3. Incomplete Features (Phases 5–6)
- **TC-19 (Live Browser Responsive UI Verification):** ทดสอบการใช้งานจริงผ่าน Browser ทั้ง Desktop และ Mobile drawer พร้อมบันทึกภาพหน้าจอลง `screenshots/`
- **TC-20 (Clean Installation Check):** ทดสอบติดตั้งและรันตั้งแต่ต้นตามคู่มือ
- **Phase 6 Portfolio Polish:** `README.md` ฉบับสมบูรณ์ที่ root, ตรวจรับ `docs/PROJECT_CHECKLIST.md` (`10/10`) หลังครบทุกข้อ

---

## 4. Architecture Summary
NetGuard ใช้โครงสร้าง **9-Layer Modular Monolith**:
- `frontend/src/` (React 19 + Vite SPA) -> `backend/app/api/v1/` (FastAPI Routers) -> `schemas/` (Pydantic v2) -> `services/` -> `core/` (`ScopeGuard`, `exceptions`) -> `monitoring/` (`asyncio` scheduler + probers) & `assessment/` (`demo`/`nmap`/`tcp_socket` + risk rules + rate limiter) -> `repositories/` -> `models/` (10 tables) -> SQLite WAL / PostgreSQL-ready

---

## 5. Technology & Dependency Versions

### Backend (`backend/requirements.txt` & `backend/requirements-dev.txt`)
- `Python`: `3.12.5` (`backend/.venv`)
- `fastapi`: `0.166.0`, `uvicorn`: `0.56.0`, `starlette`: `1.10.0`
- `SQLAlchemy`: `2.1.10`, `pydantic`: `2.14.4`, `pydantic-settings`: `2.16.4`
- `anyio`: `4.16.0`, `python-dotenv`: `1.2.4`, `PyYAML`: `6.0.4`, `opentelemetry-api`: `1.46.1`
- `pytest`: `9.2.0`, `httpx`: `0.29.0`, `httpcore`: `1.0.9`

### Frontend (`frontend/package.json`)
- `Node`: `24`, `npm`: `11`
- `react` / `react-dom` / `react-is`: `^19.3.1`, `react-router-dom`: `^7.18.7`
- `recharts`: `^2.15.4`, `lucide-react`: `^1.89.0`
- `tailwindcss` / `@tailwindcss/vite`: `^4.3.5`, `typescript`: `~7.0.2`, `vite`: `^8.4.0`
- `vitest`: `^5.1.2`, `@testing-library/react`: `^16.3.3`, `@testing-library/jest-dom`: `^8.0.0`, `@testing-library/user-event`: `^14.6.14`, `jsdom`: `^31.0.1`

---

## 6. Important Files
- `backend/app/main.py` — FastAPI factory (`create_app(enable_scheduler=True)`), lifespan (`init_db` + `seed_defaults` + `MonitoringScheduler`), CORS, exception handlers
- `backend/app/core/scope_guard.py` — Server-side allowlist & network range enforcement
- `backend/app/monitoring/scheduler.py` & `engine.py` — Async scheduler & scope-checked probe orchestration
- `backend/app/assessment/engine.py` & `risk_rules.py` — Timeout-bounded, rate-limited assessment runner & deterministic rule classification
- `backend/app/services/report_service.py` — 8-section summary + formula-safe CSV exports
- `frontend/src/services/api.ts` & `frontend/src/types/api.ts` — Locked `/api/v1` client & TypeScript types
- `docs/TEST_PLAN.md` & `docs/TEST_REPORT.md` — Master 20-case plan & verbatim verification outputs

---

## 7. Setup Instructions
```powershell
cd C:\Users\thelo\.gemini\antigravity\scratch\NetGuard
Copy-Item .env.example .env
# Backend venv already provisioned at backend\.venv; to install frontend deps if needed:
# cd frontend; npm install
```

---

## 8. Run Instructions
1. **Start Backend (`127.0.0.1:8000`):**
```powershell
cd C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```
2. **Start Frontend (`127.0.0.1:5173`, proxies `/api` to `127.0.0.1:8000`):**
```powershell
cd C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\frontend
npm run dev
```
3. **Run Automated Tests & Build:**
```powershell
C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\.venv\Scripts\pytest.exe -v C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\tests
cd C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\frontend
npx tsc --noEmit; npm run build; npx vitest run
```

---

## 9. Actual Test Results
- **Backend Pytest:** `34 passed, 1 warning in 8.52s` (`TC-01`–`TC-18` all passing)
- **Frontend Typecheck / Build:** `npx tsc --noEmit` (0 errors), `npm run build` (`tsc -b && vite build`, built in `773ms`)
- **Frontend Vitest:** `Test Files 4 passed (4)`, `Tests 5 passed (5)` in `4.58s` (`overview.test.tsx`, `reports.test.tsx`, `alerts.test.tsx`, `devices.test.tsx`)
- **Pending:** `TC-19` (Live Browser UI + Screenshots) and `TC-20` (Clean Installation Check)

---

## 10. Known Bugs & Environment Notes
- **Known Bugs:** None observed across automated backend (`34/34`) and frontend (`5/5`) suites.
- **Host Tooling Note:** `nmap` and `docker` (Docker Desktop) are still not installed on the local Windows host (awaiting Administrator PowerShell installation due to Windows UAC). NetGuard gracefully detects `nmap_available=false` and operates safely using `demo` or `tcp_socket` fallback engines.

---

## 11. Security Limitations
- **Open Ports $\neq$ Confirmed Exploitable Vulnerabilities:** All findings are observational exposure indicators, never exploitation proof.
- **Localhost-Only MVP (`127.0.0.1`):** No multi-user authentication / RBAC in MVP; add authentication + TLS before exposing beyond localhost.
- **Demo Mode Default (`DEMO_MODE=true`):** Defaults to RFC 5737 (`192.0.2.0/24`) and enforces strict `ScopeGuard` allowlists (`403` on public or unlisted private ranges).

---

## 12. Remaining Tasks & Recommended Next Steps
1. Run live full-stack server (`uvicorn` + `vite`), verify all 8 UI pages in desktop and mobile viewports (`TC-19`), and capture portfolio screenshots in `screenshots/`.
2. Perform clean-installation verification (`TC-20`) and write final root `README.md`.
3. Update `docs/TEST_PLAN.md`, `docs/TEST_REPORT.md`, and `docs/PROJECT_CHECKLIST.md` to `10 / 10` only after `TC-19` and `TC-20` pass.

---

## 13. Current Checklist Score
- **Portfolio Completion Checklist (`docs/PROJECT_CHECKLIST.md`):** **`0 / 10`** *(kept honestly at `0/10` until Phases 5–6 — live browser E2E `TC-19`, clean-install check `TC-20`, screenshots, and final `README.md` — are completed)*.
