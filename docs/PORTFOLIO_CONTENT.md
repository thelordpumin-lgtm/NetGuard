# NetGuard — Portfolio Content & Career Presentation Kit (Section 18)

> **Status Legend (ซื่อสัตย์และตรวจสอบได้):**  
> - **Implemented & Verified:** Core, 10-Table DB, `ScopeGuard`, Monitoring Engine & Scheduler, Assessment Engines & Risk Rules, Alert Deduplication, 8-Section Reports + CSV Exports, React 19 + TS Obsidian-Grid Dashboard (`9` routes incl. `/tech-stack`, `34/34` backend pytest + clean-room `TC-20` `34/34` + live proxy smoke `[PASS]` + `6 files / 13 tests` frontend Vitest + `0` tsc errors + clean Vite build + `20/20` Master Test Cases Passed + `7` Chrome visual screenshots verified across Desktop `1440px`, Tablet `768px`, Mobile `390px`)  
> - **Implemented / Pending Host Runtime Verification:** Dockerfiles, `docker-compose.yml`, GitHub Actions CI, `scripts/start-dev.ps1` *(Nmap & Docker Desktop awaiting Admin UAC install on Windows host)*  
> - **Pending User-Gated Actions (`7 / 10` -> `10 / 10`):** Remote GitHub Publish, Demo Video Recording, Owner Code Walkthrough Review

---

## 1. Project Title
**NetGuard — Defensive Network Monitoring & Authorized Security Assessment Platform**

## 2. Short Description
A local-first, full-stack network observability and authorized security posture assessment platform built with Python (FastAPI, SQLAlchemy 2.x) and React 19 (TypeScript, Tailwind CSS v4, Recharts), featuring fail-closed server-side `ScopeGuard` enforcement, deduplicated alerting, and safe RFC 5737 demo simulation.

## 3. Detailed Description
NetGuard unifies two workflows that are normally fragmented across ad-hoc scripts: continuous host availability/latency/packet-loss monitoring and non-offensive port/service exposure assessment. Designed as a 9-layer Modular Monolith, it starts safely in `DEMO_MODE=true` using RFC 5737 (`192.0.2.0/24`) simulated devices, enforces strict server-side IP/CIDR allowlisting via `ScopeGuard` (hard-blocking public IPs with `403` and requiring explicit authorization even for RFC 1918 networks), isolates probe failures (`monitoring_failed`) from true target outages (`offline`), deduplicates recurring alerts, and generates 8-section operational & security reports with sanitized CSV exports.

## 4. Problem Statement
Internal IT teams and network/security learners lack a single, safety-governed tool that connects network reachability metrics with authorized exposure checks. Ad-hoc scripts frequently risk accidental out-of-scope scanning, confuse probe tool errors with host downtime, lack alert deduplication, and omit audit trails.

## 5. Objectives
1. Consolidate device inventory, async monitoring, time-series metrics, authorized discovery/port checks, and alerting into one maintainable 9-layer codebase.
2. Enforce fail-closed server-side scope authorization (`ScopeGuard`) with zero offensive/exploitation features.
3. Deliver accurate availability analytics that exclude `monitoring_failed` and `unknown` states.
4. Provide portfolio-ready documentation, reproducible tests, and clear limitation disclosures.

## 6. Key Features
- **Implemented & Verified:** Device Inventory CRUD (`409` duplicate IP guard, MAC normalization), `asyncio` Monitoring Scheduler & Probers (`demo`, `icmp`, `tcp`), Availability/Latency/Packet-Loss/Jitter analytics, Server-side `ScopeGuard` (`403`/`422` + persisted audit logs), Pluggable Assessment Engines (`demo`, `tcp_socket`, `nmap` `shell=False`) with `429` rate-limiting & `504` timeout bounds, Rule-based Risk Classification (`high`/`medium`/`low`/`informational`), Alert Deduplication (`dedup_key`, `occurrence_count`), 8-Section Reports + Print CSS + Formula-safe CSV exports, React 19 Obsidian-Grid Dashboard (`9` views incl. `/tech-stack`, `NetworkTopologyHero`, `DeviceDetailDrawer`, `Auto-Refresh`, and `DEMO DATA MODE (RFC 5737)` badge).
- **Pending Host Runtime Verification:** Local Docker build and live Nmap binary execution (pending Admin UAC installation).

## 7. Tech Stack
- **Backend:** Python 3.12.5, FastAPI 0.166.0, SQLAlchemy 2.1.10, Pydantic 2.14.4, Uvicorn 0.56.0, SQLite WAL (PostgreSQL-ready), Pytest 9.2.0, HTTPX 0.29.0
- **Frontend:** React 19.3.1, TypeScript ~7.0.2, Vite 8.4.0, Tailwind CSS 4.3.5, Recharts 2.15.4, Lucide React, Vitest 5.1.2, React Testing Library

## 8. Architecture
9-Layer Modular Monolith: Presentation (`frontend/src/`) -> API Routers (`api/v1/`) -> Pydantic Schemas (`schemas/`) -> Services (`services/`) -> Core & `ScopeGuard` (`core/`) -> Monitoring (`monitoring/`) & Assessment (`assessment/`) Engines -> Repositories (`repositories/`) -> SQLAlchemy ORM (`models/`, 10 tables) -> SQLite WAL / PostgreSQL.

## 9. Technical Challenges & Solutions
1. **Challenge:** Preventing accidental scans of public IPs or unauthorized private subnets from direct API calls.  
   **Solution:** Implemented server-side `ScopeGuard` using `ipaddress.ip_network`, blocking public/global/multicast/link-local/reserved/IPv6 ranges (`403`), rejecting `< /24` or oversized targets (`422`), requiring explicit allowlist + mode match (`is_demo_scope == demo_mode`) even for RFC 1918, and committing `audit_logs` before raising rejections.
2. **Challenge:** Distinguishing probe tool/OS failures (`FileNotFoundError`, permission error) from host downtime so availability SLA isn't distorted.  
   **Solution:** Introduced `monitoring_failed` status in `MonitoringResult` and `calculate_availability_pct()`, which preserves prior device status instead of marking the host `offline` and excludes `monitoring_failed`/`unknown` from availability %.
3. **Challenge:** Alert storming when a host stays offline or high-latency across repeated scheduler cycles.  
   **Solution:** Built `AlertService.trigger_alert()` with composite `dedup_key` lookup (`status IN ('new', 'acknowledged')`), incrementing `occurrence_count` and updating `last_triggered_at` instead of inserting duplicate rows.
4. **Challenge:** Running assessments on workstations where `nmap` is not installed (e.g., Windows without Admin UAC install).  
   **Solution:** Implemented `detect_nmap_path()` capability discovery + pluggable `demo` and `tcp_socket` fallback scanners with explicit `limitations_note` propagation.

## 10. Testing Methodology
- Isolated per-test SQLite databases (`tmp_path` + `engine.dispose()` cleanup) with FastAPI `TestClient`
- Injected deterministic scanner/probe callables to test timeout (`504`), rate-limiter (`429`), and failure classification (`monitoring_failed`) without external network flakiness
- Live `127.0.0.1` loopback ICMP/TCP ephemeral socket verification + Nmap XML parser unit tests
- Frontend component tests via Vitest + React Testing Library + `jsdom` mocking `/api/v1` responses

## 11. Actual Results (Verified)
- **Backend Pytest (`pytest -v backend/tests tests/test_integration_fullstack.py`):** **34 passed, 1 skipped** (`34/34` in `backend/tests`, `TC-01`–`TC-18` passing)
- **Clean-Room Installation Check (`TC-20`):** Fresh temp venv -> `pip install -r backend/requirements-dev.txt` -> **34 passed, 1 warning in 10.04s**
- **Live Full-Stack Proxy Integration (`http://127.0.0.1:5173`):** `[PASS] NetGuard full-stack smoke checks succeeded: url=http://127.0.0.1:5173 devices=6 monitored=6 assessment_id=3 findings=4` (`GET /` returned `200`)
- **Frontend Build & Typecheck:** `npx tsc --noEmit` (0 errors), `npm run build` (`tsc -b && vite build`, `3.71s`, clean production bundle with 0 chunk warnings)
- **Frontend Vitest (`npx vitest run`):** **Test Files 6 passed (6)**, **Tests 13 passed (13)** (including responsive mobile drawer, `LoadingState`/`EmptyState`/`ErrorState`, `SettingsPage` Demo Mode/403 tests, `NetworkTopologyHero`, `DeviceDetailDrawer`, `AssessmentsPage` flicker fix, `DevicesPage` debounce, and `TechStackPage`)
- **Live Chrome Visual Verification (`TC-19` — `20/20` Passed):** Verified Desktop `1440px`, Tablet `768px`, and Mobile `390x844` (`scrollWidth === 390px`, `0px` horizontal overflow) across 7 archived PNGs in `screenshots/`
- **Secret & File Hygiene:** `161` scanned files, `0` `.env`/`.db`/`.sqlite` files, `0` hardcoded secrets; `docker-compose.yml` & `.github/workflows/ci.yml` valid YAML (`yaml.safe_load`)
- **Checklist Status:** **`7 / 10`** honest completion (3 user-gated items remaining: GitHub publish, Demo Video recording, Owner Code Walkthrough)

## 12. Limitations
- Open ports are observational evidence, not proof of exploitable vulnerabilities (no exploit/brute-force/DoS).
- `tcp_socket` fallback cannot fingerprint service versions or scan UDP ports.
- ICMP reachability != application availability; Windows `ping` reports integer milliseconds.
- MVP binds to `127.0.0.1` without multi-user RBAC/auth (planned Post-MVP).

## 13. Personal Contribution
End-to-end architecture, safety governance (`ScopeGuard`), 10-table SQLAlchemy schema design, async monitoring & pluggable assessment workflows, alert deduplication, React + TypeScript operational dashboard, Docker/CI configurations, 34 backend + 13 frontend automated tests, Chrome responsive visual verification, and 18-file bilingual technical documentation.

## 14. GitHub URL
`(Pending remote publish by user)` — Local Git repository initialized at `C:\Users\thelo\.gemini\antigravity\scratch\NetGuard` on branch `main` (`gh` CLI authenticated as `thelordpumin-lgtm`, awaiting user permission to publish).

## 15. Screenshot Gallery *(7 Live Chrome Verified Captures)*
Captured from the running `http://127.0.0.1:5173/` stack (`DEMO_MODE=true`) and visually inspected:
- [screenshots/01-overview-desktop.png](../screenshots/01-overview-desktop.png) — Overview Dashboard & `NetworkTopologyHero` (`1440px`)
- [screenshots/02-devices.png](../screenshots/02-devices.png) — Device Inventory CRUD (`1440px`)
- [screenshots/03-monitoring.png](../screenshots/03-monitoring.png) — Network Monitoring & Time-Series Charts (`1440px`)
- [screenshots/04-assessments-findings.png](../screenshots/04-assessments-findings.png) — Security Assessments & Classified Findings (`1440px`)
- [screenshots/05-reports.png](../screenshots/05-reports.png) — 8-Section Audit Report & CSV Exports (`1440px`)
- [screenshots/06-tech-stack.png](../screenshots/06-tech-stack.png) — Tech Stack & Live Runtime Diagnostics (`/tech-stack`, `1440px`)
- [screenshots/07-mobile-responsive.png](../screenshots/07-mobile-responsive.png) — Mobile Responsive Layout (`390x844` CDP emulation, `scrollWidth === 390px`)

## 16. Demo Video Script & Video Link
- **Video Link:** `(Pending user recording)`
- **90-Second Demo Script:**
  1. **[0:00–0:15] Intro & Safety Banner:** Show `Overview` (`/`) highlighting the **`DEMO DATA MODE (RFC 5737)`** badge, 8 KPI cards, and explain why NetGuard defaults to safe RFC 5737 simulation.
  2. **[0:15–0:35] Monitoring & Alert Deduplication:** Click **`Run Monitoring Check`**, navigate to **`Network Monitoring`** to show latency/loss/availability charts and `monitoring_failed` vs `offline` distinction, then show **`Alerts`** (`occurrence_count` badge) and acknowledge/resolve an alert.
  3. **[0:35–0:60] Server-Side `ScopeGuard` & Assessments:** Open **`Settings` -> Authorized Lab Scopes**, attempt to add `8.8.8.8/32` to demonstrate the live `403` block and corresponding entry in **`Audit Logs`**. Then open **`Security Assessment`**, run discovery on `192.0.2.0/26`, and run a port assessment showing `192.0.2.20` findings (`23/telnet` High vs `22/ssh` Informational) with explicit limitations.
  4. **[0:60–0:90] Reporting & Engineering Rigor:** Open **`Reports`**, review the 8-section summary + Limitations disclaimer, trigger CSV export / Print view, and conclude with the `34` passing pytest + `5` passing vitest verification results.

## 17. Five English Resume Bullet Points
- Architected **NetGuard**, a 9-layer Modular Monolith network monitoring and authorized security assessment platform using **Python 3.12, FastAPI, SQLAlchemy 2.x, and React 19 (TypeScript)** across 10 relational tables.
- Engineered a fail-closed server-side **`ScopeGuard`** (`ipaddress`) that enforces RFC 5737 demo boundaries (`192.0.2.0/24`), requires explicit allowlists for RFC 1918 networks, blocks public/reserved IP ranges (`403`), and records rejected attempts in an immutable audit log.
- Built an `asyncio` monitoring scheduler and pluggable non-offensive assessment runner (`demo`, `tcp_socket`, `nmap` with `shell=False`), enforcing rate limits (`429`), execution timeouts (`504`), and `monitoring_failed` isolation from availability SLAs.
- Implemented composite `dedup_key` alert deduplication, deterministic risk classification rules against expected service baselines, and an 8-section operational/security report generator with formula-safe CSV exports.
- Validated reliability and safety controls with **34 Pytest** backend tests, clean-room **TC-20** setup verification, live proxy smoke checks, **13 Vitest** frontend component tests, Chrome Desktop/Tablet/Mobile visual verification (**`20/20` Master Test Cases Passed**), strict TypeScript typechecking, and zero-secret repository hygiene checks.

## 18. CV Description (Compact Paragraph)
**NetGuard — Defensive Network Monitoring & Authorized Security Assessment Platform** (`Python, FastAPI, SQLAlchemy, SQLite, React, TypeScript, Tailwind CSS, Recharts, Docker`)  
Built a local-first network observability and authorized port/service auditing suite featuring a 10-table SQLAlchemy schema, `asyncio` monitoring scheduler, pluggable `demo`/`tcp_socket`/`nmap` (`shell=False`) assessment engines, server-side `ScopeGuard` CIDR allowlist enforcement, deduplicated alerting, and a 9-view React + TypeScript dashboard verified by 47 automated tests (34 Pytest, 13 Vitest), live proxy integration checks, and cross-viewport browser visual verification (`20/20` test cases passed).

## 19. Interview Summary (30-Second Pitch)
"NetGuard is a defensive network monitoring and authorized security assessment platform I built to unify host health monitoring and non-offensive port exposure checks in one safety-governed system. The core engineering focus was safety and accuracy: a server-side `ScopeGuard` blocks public IPs and unlisted private ranges with `403` and logs every attempt; monitoring separates probe tool errors (`monitoring_failed`) from real host outages (`offline`) so availability metrics stay accurate; alerts deduplicate automatically; and assessments run bounded with `shell=False` and explicit `Open ports != vulnerabilities` disclosures."
