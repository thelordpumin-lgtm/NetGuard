# NetGuard — Defensive Network Monitoring & Authorized Security Assessment Platform

![Status](https://img.shields.io/badge/Status-Local%20MVP%20Complete-0ea5e9)
![Safety](https://img.shields.io/badge/Default%20Mode-DEMO%20RFC%205737-06b6d4)
![Backend Tests](https://img.shields.io/badge/Backend%20Pytest-34%20Passed-22c55e)
![Frontend Tests](https://img.shields.io/badge/Frontend%20Vitest-13%20Passed-22c55e)
![Test Plan](https://img.shields.io/badge/Test%20Plan-20%2F20%20Passed-22c55e)
![Checklist](https://img.shields.io/badge/Portfolio%20Checklist-7%2F10-8CEB34)
![Python](https://img.shields.io/badge/Python-3.12-3b82f6)
![React](https://img.shields.io/badge/React-19-3b82f6)

**NetGuard** is an internal network observability and authorized security posture assessment platform built as a **9-Layer Modular Monolith** with Python 3.12, FastAPI, SQLAlchemy 2.x, SQLite (PostgreSQL-ready), and a React 19 + TypeScript + Tailwind CSS v4 operational dashboard.

> [!IMPORTANT]
> **Safe-by-Default Execution:** NetGuard starts in **`DEMO_MODE=true`** using **RFC 5737 (`192.0.2.0/24`)** simulated lab assets and enforces a strict server-side **`ScopeGuard`** allowlist. Public IP ranges are hard-blocked (`403 Forbidden`), private RFC 1918 networks are never auto-allowed, and zero offensive/exploitation capabilities exist anywhere in the codebase.

---

## 1. Problem Statement & Objectives

### Problem Statement
Small IT teams, internal lab administrators, and security operations learners often rely on disconnected scripts for reachability monitoring (`ping`), ad-hoc port checks (`nmap` / sockets), and spreadsheets for asset tracking. Without unified visibility, server-side scope governance, and deduplicated alerting, teams face:
- Fragmented health metrics (latency, packet loss, availability) separated from host/port exposure data
- Accidental out-of-scope scanning risks when tools lack enforced allowlists
- Confusing failure states where a probe tool failure (`monitoring_failed`) is misreported as a downed host (`offline`)
- Missing audit trails for configuration changes, scope authorizations, and blocked targets

### Objectives
1. **Unify Defensive Monitoring & Authorized Assessment:** Combine scheduled/on-demand reachability checks, time-series metrics, host discovery, and non-offensive port/service auditing in a single local-first platform.
2. **Enforce Fail-Closed Server-Side Safety (`ScopeGuard`):** Validate all scope definitions and target specs on the backend via Python's `ipaddress` module, blocking public/global/multicast/link-local/reserved/IPv6 ranges with HTTP `403` and persisting blocked attempts in `audit_logs`.
3. **Separate Probe Failures from Target Downtime:** Classify tool/OS errors as `monitoring_failed` and exclude them from host `offline` states and availability percentages.
4. **Provide Actionable Triage & Reporting:** Deduplicate recurring alerts (`dedup_key`, `occurrence_count`), classify open-port findings deterministically against scope `expected_services`, and export 8-section operational/security reports with formula-safe CSV downloads and explicit limitations.

---

## 2. Key Features (`FR-01` – `FR-12`)

| ID | Feature | Summary |
| :--- | :--- | :--- |
| **FR-01** | **Device Inventory** | CRUD, search (`q`), type/status filters, pagination, IP uniqueness (`409`), MAC normalization |
| **FR-02** | **Monitoring Jobs** | Configurable `icmp`, `tcp`, and `demo` monitoring jobs with latency & packet-loss thresholds |
| **FR-03** | **Automated & On-Demand Probing** | `asyncio` background scheduler (`MonitoringScheduler`) + manual `POST /monitoring/run` |
| **FR-04** | **Time-Series Metrics** | Availability %, avg/min/max latency, jitter, packet loss excluding `monitoring_failed`/`unknown` |
| **FR-05** | **Authorized Scope Allowlists** | Explicit CIDR scopes (`>= /24`, `max_hosts <= 254`) with expected services baseline |
| **FR-06** | **Server-Side `ScopeGuard`** | Blocks public/reserved/IPv6 (`403`), requires explicit allowlist for RFC 1918, audits blocks |
| **FR-07** | **Pluggable Assessments** | `demo` (zero-packet), `tcp_socket` fallback, and `nmap` (`shell=False`, safe flags only) + `429`/`504` guards |
| **FR-08** | **Risk Findings & Triage** | Deterministic rules (`high`/`medium`/`low`/`informational`) with `evidence`, `remediation`, and `risk_note` |
| **FR-09** | **Deduplicated Alerting** | `dedup_key` grouping (`occurrence_count`) + `new` -> `acknowledged` -> `resolved` workflow |
| **FR-10** | **Reporting & CSV Exports** | 8-section summary JSON, `@media print` PDF-ready view, and formula-safe CSV exports |
| **FR-11** | **Settings & Demo Mode Seed** | Typed runtime settings + idempotent seeding of `RFC 5737 Demo Lab` and 6 simulated devices |
| **FR-12** | **Immutable Audit Trail** | Filterable `audit_logs` recording inventory, monitoring, assessment, scope, and block events |

---

## 3. Mandatory Safety & Ethical Scope

- **Default `DEMO_MODE=true`:** Restricted exclusively to RFC 5737 documentation subnets (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`) with simulated profiles and zero real credentials.
- **No Auto-Allowed RFC 1918:** Even in `AUTHORIZED LAB MODE` (`demo_mode=false`), private IPv4 targets (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `127.0.0.0/8`) are rejected (`403`) unless covered by an active `authorized_scopes` record.
- **Hard-Blocked Ranges (`403`):** Public/Global IPv4, IPv6, Multicast (`224.0.0.0/4`), Link-Local (`169.254.0.0/16`), Unspecified (`0.0.0.0/8`), and Reserved addresses.
- **Non-Offensive Guarantee:** No exploit payloads, no credential brute-forcing, no DoS/flooding, and `shell=False` on all subprocess invocations (`ping`, `nmap`).
- **Observational Integrity:** Open ports are treated strictly as **observational exposure evidence**, never as proof of confirmed exploitable vulnerabilities.

See [docs/SECURITY_SCOPE.md](docs/SECURITY_SCOPE.md) and [docs/LIMITATIONS.md](docs/LIMITATIONS.md) for full details.

---

## 4. System Architecture

```mermaid
flowchart TD
    UI["Layer 1: React 19 + TypeScript Dashboard (Vite / Tailwind v4 / Recharts)"]
    API["Layer 2: FastAPI REST API (/api/v1 Routers & Standard Error Envelope)"]
    SCHEMAS["Layer 3: Pydantic v2 Schemas (Validation & Serialization)"]
    SERVICES["Layer 4: Application Services (Monitoring, Assessment, Alerts, Reports, Audit, Seed)"]
    CORE["Layer 5: Core Governance (Settings, SQLite WAL Engine, Exceptions, ScopeGuard)"]
    MON["Layer 6: Monitoring Engine (asyncio Scheduler + demo/icmp/tcp Probers)"]
    ASSESS["Layer 7: Assessment Engine (demo/tcp_socket/nmap shell=False + Risk Rules + Rate Limiter)"]
    REPO["Layer 8: Repository Layer (Parameterized SQLAlchemy 2.x Queries)"]
    DB["Layer 9: Relational Database (10 Tables: SQLite WAL / PostgreSQL-ready)"]
    TARGETS["Authorized Lab Targets (RFC 5737 Demo / Approved RFC 1918 Scopes)"]

    UI -->|"HTTP/JSON + CSV (/api/v1)"| API
    API --> SCHEMAS
    SCHEMAS --> SERVICES
    SERVICES --> CORE
    CORE -->|"Fail-Closed 403 / 422 Block"| API
    SERVICES --> MON
    SERVICES --> ASSESS
    SERVICES --> REPO
    MON --> REPO
    ASSESS --> REPO
    MON -->|"Bounded Reachability Probes"| TARGETS
    ASSESS -->|"Non-Offensive Discovery & Port Checks"| TARGETS
    REPO --> DB
```

---

## 5. Tech Stack & Pinned Versions

### Backend (`backend/requirements.txt` & `backend/requirements-dev.txt`)
- **Runtime:** Python `3.12.5`
- **Web Framework:** `fastapi==0.166.0`, `uvicorn==0.56.0`, `starlette==1.10.0`, `anyio==4.16.0`
- **ORM & Validation:** `SQLAlchemy==2.1.10`, `pydantic==2.14.4`, `pydantic-settings==2.16.4`, `pydantic_core==2.50.5`
- **Utilities:** `python-dotenv==1.2.4`, `PyYAML==6.0.4`, `opentelemetry-api==1.46.1`
- **Testing:** `pytest==9.2.0`, `httpx==0.29.0`, `httpcore==1.0.9`

### Frontend (`frontend/package.json`)
- **Runtime / Tooling:** Node `24`, npm `11`, `vite@^8.4.0`, `typescript@~7.0.2`
- **UI & Charts:** `react@^19.3.1`, `react-dom@^19.3.1`, `react-router-dom@^7.18.7`, `recharts@^2.15.4`, `lucide-react@^1.89.0`, `tailwindcss@^4.3.5`, `@tailwindcss/vite@^4.3.5`
- **Testing:** `vitest@^5.1.2`, `@testing-library/react@^16.3.3`, `@testing-library/jest-dom@^8.0.0`, `@testing-library/user-event@^14.6.14`, `jsdom@^31.0.1`

---

## 6. Quickstart

### Windows PowerShell (Local Development)
```powershell
# 1. Clone and enter project directory
cd NetGuard
Copy-Item .env.example .env

# 2. Backend setup & run (127.0.0.1:8000)
python -m venv backend\.venv
.\backend\.venv\Scripts\pip.exe install -r backend\requirements-dev.txt
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload

# 3. Frontend setup & run (in a second terminal, 127.0.0.1:5173)
cd ..\frontend
npm ci
npm run dev
```

### Linux / macOS
```bash
cd NetGuard
cp .env.example .env

python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements-dev.txt
(cd backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload) &

cd frontend && npm ci && npm run dev
```

### Docker Compose (Containerized Localhost Stack)
`backend/Dockerfile`, `frontend/Dockerfile`, and `docker-compose.yml` bind strictly to `127.0.0.1` (`127.0.0.1:8000` and `127.0.0.1:5173`) with `DEMO_MODE=true` and persistent SQLite volume `netguard_data`:
```bash
docker compose up --build
```
*(Note: On the current local Windows workstation, Docker Desktop and Nmap are pending Administrator UAC installation; local `.venv` + Vite dev servers are verified directly.)*

---

## 7. Running Automated Tests

```powershell
# Backend unit & integration tests (34 passed; full-stack live test skips cleanly unless NETGUARD_LIVE_URL is set)
.\backend\.venv\Scripts\pytest.exe -v backend\tests tests\test_integration_fullstack.py

# Frontend typecheck, production build, and Vitest (6 test files / 13 tests passed)
cd frontend
npx tsc --noEmit
npm run build
npx vitest run
```

*(Note: All `20/20` critical test cases in [docs/TEST_PLAN.md](docs/TEST_PLAN.md) pass (`TC-01`–`TC-20`). A live proxy smoke check against `http://127.0.0.1:5173` also passed via `python tests/test_integration_fullstack.py --base-url http://127.0.0.1:5173`, and clean-room `TC-20` installation passed `34/34` pytest in a fresh temp venv.)*

---

## 8. Screenshot Gallery *(Live Headless Chrome Verified)*

All 7 views below were captured from the live running Vite + FastAPI stack (`http://127.0.0.1:5173`, `DEMO_MODE=true`) and visually inspected across Desktop (`1440px`), Tablet (`768px`), and Mobile (`390px` CDP mobile emulation, `scrollWidth === 390px`, `0px` horizontal overflow):

| View | File | Preview |
| :--- | :--- | :--- |
| **Overview Dashboard (Desktop `1440px`)** | [screenshots/01-overview-desktop.png](screenshots/01-overview-desktop.png) | ![Overview Dashboard](screenshots/01-overview-desktop.png) |
| **Device Inventory & CRUD** | [screenshots/02-devices.png](screenshots/02-devices.png) | ![Device Inventory](screenshots/02-devices.png) |
| **Network Monitoring & Time-Series** | [screenshots/03-monitoring.png](screenshots/03-monitoring.png) | ![Network Monitoring](screenshots/03-monitoring.png) |
| **Security Assessment & Findings** | [screenshots/04-assessments-findings.png](screenshots/04-assessments-findings.png) | ![Security Assessment](screenshots/04-assessments-findings.png) |
| **8-Section Audit Reports & CSV Exports** | [screenshots/05-reports.png](screenshots/05-reports.png) | ![Audit Reports](screenshots/05-reports.png) |
| **Tech Stack & Runtime Diagnostics (`/tech-stack`)** | [screenshots/06-tech-stack.png](screenshots/06-tech-stack.png) | ![Tech Stack](screenshots/06-tech-stack.png) |
| **Mobile Responsive Layout (`390x844`)** | [screenshots/07-mobile-responsive.png](screenshots/07-mobile-responsive.png) | ![Mobile Responsive](screenshots/07-mobile-responsive.png) |

---

## 9. Honest Limitations Summary

1. **Open Ports $\neq$ Confirmed Exploitable Vulnerabilities:** Findings indicate exposure/configuration observations only.
2. **ICMP Limitations:** Host firewalls may drop ICMP Echo; Windows `ping` reports integer milliseconds (`<1ms` normalized to `0.5ms`); ICMP reachability does not prove Layer-7 application health.
3. **`tcp_socket` Fallback:** When `nmap` is absent (`nmap_available=false`), TCP connect fallback cannot fingerprint banners/versions or scan UDP ports.
4. **Localhost Single-Operator MVP:** No user authentication or RBAC is enabled in this MVP; bind to `127.0.0.1` only until auth and TLS are added.

---

## 10. Documentation Index

| Document | Description |
| :--- | :--- |
| [README.md](README.md) | Project overview, quickstart, architecture, and documentation index |
| [CHANGELOG.md](CHANGELOG.md) | Keep a Changelog version history |
| [docs/PROJECT_SPECIFICATION.md](docs/PROJECT_SPECIFICATION.md) | Problem statement, objectives, FR-01..FR-12, NFRs, and MVP scope |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | 9-layer architecture, Mermaid flowchart, data flows, ADRs, and folder layout |
| [docs/DATABASE_DESIGN.md](docs/DATABASE_DESIGN.md) | Mermaid ERD for all 10 tables, constraints, indexes, retention, and PostgreSQL path |
| [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md) | Full `/api/v1` specification across all 10 resource groups and error envelopes |
| [docs/SECURITY_SCOPE.md](docs/SECURITY_SCOPE.md) | Mandatory Safety Scope, `ScopeGuard` allowlist rules, and non-offensive guarantees |
| [docs/LIMITATIONS.md](docs/LIMITATIONS.md) | ICMP, port-scan/`tcp_socket`, host-tool UAC, and localhost MVP boundaries |
| [docs/INSTALLATION_GUIDE.md](docs/INSTALLATION_GUIDE.md) | Clean setup guide for Python `.venv`, Node 24, optional Nmap/Docker, and troubleshooting |
| [docs/USER_GUIDE.md](docs/USER_GUIDE.md) | Thai + English UI guide covering all 9 sidebar pages (`/`, `/devices`, ..., `/tech-stack`), `NetworkTopologyHero`, `DeviceDetailDrawer`, and safe mode switching |
| [docs/ROADMAP.md](docs/ROADMAP.md) | 7-Day Roadmap across Phases 0–6 with current honest status |
| [docs/TEST_PLAN.md](docs/TEST_PLAN.md) | 20-case Master Test Plan (`TC-01`–`TC-20`: **20/20 Passed**) |
| [docs/TEST_REPORT.md](docs/TEST_REPORT.md) | Verbatim pytest, clean-room TC-20, live proxy smoke, TypeScript, Vite build, Vitest (`13/13`), and Chrome visual verification report |
| [docs/PROJECT_CHECKLIST.md](docs/PROJECT_CHECKLIST.md) | 10-item Portfolio Completion Checklist (**`7/10`** completed; 3 user-gated items pending) |
| [docs/HANDOVER.md](docs/HANDOVER.md) | Section 21 engineering handover document |
| [docs/PORTFOLIO_CONTENT.md](docs/PORTFOLIO_CONTENT.md) | Resume bullets, CV summary, interview talking points, and demo video script |
| [docs/CODE_WALKTHROUGH_TH.md](docs/CODE_WALKTHROUGH_TH.md) | Deep Thai code walkthrough across all 13 system sections *(mentor-writer)* |
| [docs/INTERVIEW_QA_TH_EN.md](docs/INTERVIEW_QA_TH_EN.md) | 28+ bilingual Thai/English technical interview Q&A pairs *(mentor-writer)* |
