# NetGuard — 7-Day Roadmap (แผนการพัฒนา 7 วันตาม Phases 0–6)

> **Current Honest Status:** **Phase 1 — Complete** (Core Backend Scaffolding, 10 SQLAlchemy Models, `ScopeGuard`, Seed Service, Phase 1 APIs, 13 Passing Pytest Cases, and Documentation Baseline) · **Phase 2 — Pending Approval**  
> **Last Updated:** Phase 1 Baseline

---

## Phase Overview & Progress Table

| Day | Phase | Focus Area | Key Deliverables | Current Status |
| :--- | :--- | :--- | :--- | :--- |
| **Day 1** | **Phase 0 & Phase 1** | **Workspace, Core Guard, Database Models, Phase 1 APIs & Docs Baseline** | Virtual environment, `.env.example`, `core/*`, 10 SQLAlchemy models, `seed_service.py`, Phase 1 APIs (`/health`, `/devices`, `/settings`, `/settings/scopes`, `/audit-logs`), 13 passing tests, docs + `CHANGELOG.md` | **Completed** |
| **Day 2** | **Phase 2** | **Monitoring Engine, Repositories & CRUD APIs** | Repositories + Services สำหรับ `devices`, `monitoring_jobs`, `monitoring_results`, `authorized_scopes`, `alerts`, `settings`, `audit_logs`; Async monitoring scheduler & Probers (`demo`, `ping`, `tcp_port`, `http`); Metrics endpoints | Pending |
| **Day 3** | **Phase 3** | **Pluggable Assessment Runner, Findings & Reporting** | Assessment engines (`demo`, `tcp_socket`, `nmap` safe `shell=False`), Findings & Unexpected-Port rule engine, Alert auto-triggering, `/assessments`, `/findings`, `/reports` (JSON + Markdown export) | Pending |
| **Day 4** | **Phase 4** | **Frontend Dashboard & Core Views (React + TypeScript)** | Vite + React + TS + Tailwind setup, API client + error banner, Dashboard overview (KPI cards + charts), Devices & Monitoring views, Scope & Settings views | Pending |
| **Day 5** | **Phase 4–5** | **Assessment UI, Alerts, Audit Logs & Report Export UI** | Assessments trigger & findings triage UI, Alert Ack/Resolve workflow, Audit Log viewer, Report preview & download, Demo mode badge & Scope disclaimers | Pending |
| **Day 6** | **Phase 5** | **Automated Testing (`TC-01` – `TC-20`) & Hardening** | Pytest unit + FastAPI integration tests covering `ScopeGuard`, CRUD, Monitoring, Assessment engines, Error envelopes, Timeout & Security checks; update `TEST_PLAN.md` with actual results | Pending |
| **Day 7** | **Phase 6** | **Portfolio Polish, Screenshots & Final Verification** | End-to-end verification run, UI screenshots in `screenshots/`, final `README.md`, `PROJECT_CHECKLIST.md` sign-off (`10/10`), release tag in `CHANGELOG.md` | Pending |

---

## Phase 1 Exit Criteria (เกณฑ์ผ่าน Phase 1)
- [x] `backend/app/core/` (`config.py`, `database.py`, `exceptions.py`, `scope_guard.py`) ทำงานและ Import ผ่านสมบูรณ์
- [x] All 10 SQLAlchemy 2.x models + `seed_service.py` สร้างตารางและ Seed Demo Lab (`192.0.2.0/24`) ได้แบบ Idempotent
- [x] เอกสาร Baseline ทั้งหมดใน `docs/` และ `CHANGELOG.md` ครบถ้วนและตรงกับโค้ดจริง
- [x] Phase 1 APIs (`/health`, `/devices`, `/settings`, `/settings/scopes`, `/audit-logs`) และชุดทดสอบ `pytest` (`13 passed, 0 failed`) ผ่านสมบูรณ์

> หมายเหตุ: สถานะของแต่ละ Phase จะถูกอัปเดตตามผลการรันจริงและการตรวจรับงานในแต่ละวันเท่านั้น
