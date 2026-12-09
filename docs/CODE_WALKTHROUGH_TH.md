# NetGuard — Complete Code Walkthrough & Mentor Study Guide (คู่มือเจาะลึกโค้ดทีละไฟล์สำหรับเจ้าของโปรเจกต์)

> **Language:** ภาษาไทยพร้อม Technical Terms ภาษาอังกฤษที่ชัดเจน  
> **Target Audience:** Project Owner / Developer (เพื่อทำความเข้าใจโค้ดทุกบรรทัด ตั้งแต่ Entry Point จนถึง Tests และ Deployment โดยไม่พึ่งการท่องจำ)  
> **Ground Truth Policy:** ทุก File Path, ชื่อ Class, Function, Schema, HTTP Status Code, Error Code และ Logic ในเอกสารนี้อ้างอิงจากซอร์สโค้ดจริงของ NetGuard ณ ปัจจุบัน

---

## สารบัญ (13 Ordered Sections)

1. [System Overview](#1-system-overview)
2. [Architecture](#2-architecture)
3. [Project Folder Structure](#3-project-folder-structure)
4. [Application Entry Point (`main.py`, `App.tsx`)](#4-application-entry-point-mainpy-tsx)
5. [Database Models (All 10 Tables)](#5-database-models-all-10-tables)
6. [API Endpoints (`/api/v1`)](#6-api-endpoints-apiv1)
7. [Network Monitoring Engine (`monitoring/*`)](#7-network-monitoring-engine-monitoring)
8. [Authorized Assessment Engine (`assessment/*`)](#8-authorized-assessment-engine-assessment)
9. [Alert Deduplication & Risk Classification Logic](#9-alert-deduplication--risk-classification-logic)
10. [Frontend Components & State Management](#10-frontend-components--state-management)
11. [End-to-End Data Flow](#11-end-to-end-data-flow)
12. [Automated Tests (`backend/tests/*`, `frontend/src/__tests__/*`)](#12-automated-tests-backendtests-frontendsrc__tests__)
13. [Docker & CI/CD Deployment](#13-docker--cicd-deployment)
14. [Honest Self-Assessment Note](#14-honest-self-assessment-note)

---

## 1. System Overview

**NetGuard** คือแพลตฟอร์ม **Local-First Network Monitoring & Authorized Security Assessment Platform** ที่ออกแบบมาเพื่อแก้ปัญหา 2 ด้านควบคู่กันสำหรับห้องปฏิบัติการ (Lab) หรือเครือข่ายภายในขนาดเล็ก-กลาง:
1. **Network Health & Availability Monitoring:** ติดตามสถานะอุปกรณ์เครือข่าย (`online`, `degraded`, `offline`, `unknown`), วัดค่า Latency (Avg/Min/Max/Jitter), Packet Loss (%), และคำนวณ Network Availability (%) อย่างต่อเนื่องผ่าน `asyncio` Background Scheduler และ On-Demand Probes (`demo`, `icmp`, `tcp`)
2. **Authorized Non-Offensive Security Assessment:** ค้นหา Host (`discovery`) และตรวจสอบพอร์ต/บริการที่เปิดอยู่ (`port-scan`) ภายใต้การควบคุมขอบเขตอย่างเข้มงวดฝั่ง Server (`ScopeGuard`) พร้อมกฎการจำแนกความเสี่ยงเชิงกำหนด (`risk_rules.py`), การรวมแจ้งเตือนซ้ำ (`Alert Deduplication`), รายงานสรุป 8 ส่วน (`ReportSummaryRead`), และ `AuditLog` ที่แก้ไขย้อนหลังไม่ได้

**หลักความปลอดภัยสำคัญ (Safety-by-Default):**
- ค่าเริ่มต้นคือ `DEMO_MODE=true` ทำงานบน **RFC 5737 TEST-NET-1 (`192.0.2.0/24`)** พร้อมอุปกรณ์จำลอง 6 เครื่อง (`192.0.2.1`, `.2`, `.3`, `.10`, `.20`, `.30`) โดย **ส่ง Packet จริงเป็นศูนย์ (`0 packets`)**
- เมื่อเปลี่ยนเป็นโหมด Lab จริง (`demo_mode=false`) ระบบ **ไม่อนุญาตให้สแกน Public IP หรือ IPv6** และบังคับให้ต้องมี `AuthorizedScope` ที่ `is_active=True` และ `is_demo_scope=False` ครอบคลุมเป้าหมายก่อนเสมอ (Fail-Closed HTTP `403`)
- เป็นระบบ **Non-Offensive Assessment Only** — ไม่มีการส่ง Exploit, Brute-Force, Credential Guessing หรือ DoS

---

## 2. Architecture

NetGuard ใช้สถาปัตยกรรมแบบ **9-Layer Modular Monolith** แยกความรับผิดชอบของแต่ละชั้นชัดเจนเพื่อให้ง่ายต่อการ Test, เปลี่ยน Database (SQLite -> PostgreSQL), และสลับ Engine การสแกน (`demo` / `nmap` / `tcp_socket`):

```mermaid
flowchart TD
    UI["Layer 1: React + TypeScript SPA (frontend/src)"]
    API["Layer 2: FastAPI Routers (/api/v1/*) & Exception Handlers"]
    SCHEMA["Layer 3: Pydantic v2 Schemas (backend/app/schemas)"]
    SERVICE["Layer 4: Application Services (backend/app/services)"]
    CORE["Layer 5: Core & ScopeGuard (backend/app/core)"]
    MON["Layer 6: Monitoring Engine (backend/app/monitoring)"]
    ASSESS["Layer 7: Assessment Engine (backend/app/assessment)"]
    REPO["Layer 8: Repositories (backend/app/repositories)"]
    DB["Layer 9: SQLAlchemy 2.x Models & SQLite WAL (backend/app/models)"]

    UI -->|"HTTP/JSON (/api/v1)"| API
    API --> SCHEMA
    SCHEMA --> SERVICE
    SERVICE --> CORE
    CORE -->|"403 SCOPE_NOT_AUTHORIZED"| API
    SERVICE --> MON
    SERVICE --> ASSESS
    SERVICE --> REPO
    MON --> REPO
    ASSESS --> REPO
    REPO --> DB
```

**ข้อดีของสถาปัตยกรรมนี้ในโค้ดจริง:**
- **API Layer (`api/v1/*`) บางมาก:** แปลง HTTP Request/Query Params -> เรียก Service -> ห่อ Response ด้วย `ApiResponse[T]` หรือ `PaginatedResponse[T]`
- **Core Layer (`core/scope_guard.py`, `core/exceptions.py`) เป็น Single Source of Truth:** กฎ Scope และ Envelope Error Format (`{"error": {"code", "message", "details"}}`) ถูกบังคับที่จุดเดียว
- **Engine Layer (`monitoring/*`, `assessment/*`) เป็น Pure Domain + Async Execution:** สามารถฉีด Mock Runner เข้ามาทดสอบใน Pytest ได้โดยไม่ต้องต่อ SQLite หรือ Network จริง

---

## 3. Project Folder Structure

```text
NetGuard/
├── .env.example                          # ค่า Environment เริ่มต้น (DEMO_MODE=true, 127.0.0.1:8000)
├── .gitignore
├── CHANGELOG.md
├── backend/
│   ├── requirements.txt                  # FastAPI 0.166.0, SQLAlchemy 2.1.10, Pydantic 2.14.4, Uvicorn 0.56.0
│   ├── requirements-dev.txt              # pytest 9.2.0, httpx 0.29.0
│   ├── app/
│   │   ├── main.py                       # create_app() + lifespan + CORS + Scheduler
│   │   ├── core/                         # config.py, database.py, exceptions.py, scope_guard.py
│   │   ├── models/                       # 10 ORM tables ใน 8 ไฟล์ + __init__.py
│   │   ├── schemas/                      # Pydantic v2 DTOs + common.py (ApiResponse/PaginatedResponse)
│   │   ├── repositories/                 # 8 SQLAlchemy 2.x repository modules
│   │   ├── services/                     # 9 service modules (device, monitoring, assessment, alert, finding, report, settings, audit, seed)
│   │   ├── monitoring/                   # models.py, engine.py, demo_probe.py, icmp_probe.py, tcp_probe.py, scheduler.py
│   │   ├── assessment/                   # models.py, engine.py, discovery.py, demo_scanner.py, nmap_scanner.py, tcp_scanner.py, rate_limiter.py, risk_rules.py
│   │   └── api/
│   │       ├── deps.py                   # get_db, get_client_ip, build_pagination_meta
│   │       └── v1/                       # router.py + 10 endpoint routers
│   └── tests/                            # 9 Pytest files (34 test cases)
├── frontend/
│   ├── package.json                      # React 19.3.1, TypeScript ~7.0.2, Vite 8.4.0, Tailwind 4.3.5, Recharts 2.15.4, Vitest 5.1.2
│   ├── vite.config.ts                    # Dev proxy /api -> http://127.0.0.1:8000 & Vitest jsdom config
│   └── src/
│       ├── main.tsx & App.tsx            # React entry point & BrowserRouter + Providers
│       ├── context/ModeContext.tsx       # Global Demo/Authorized Lab mode & /health state
│       ├── services/api.ts               # Typed Fetch API Client + ApiClientError
│       ├── types/api.ts                  # TypeScript interfaces ตรงกับ Backend schemas
│       ├── utils/format.ts               # Error message extractor, metric & timestamp formatters
│       ├── components/
│       │   ├── layout/AppLayout.tsx      # Responsive Sidebar, Mobile Drawer, Top Mode Badge
│       │   └── ui/                       # Charts, Modal, ConfirmDialog, Pagination, StateViews, StatusBadge, ToastProvider
│       ├── pages/                        # 8 pages: Overview, Devices, Monitoring, Assessments, Alerts, Reports, AuditLogs, Settings
│       └── __tests__/                    # 4 Vitest component test files (5 test cases) + testUtils.tsx
├── docs/                                 # เอกสารสถาปัตยกรรม, DB, API, Spec, Test, Walkthrough, Q&A
└── screenshots/                          # ภาพหน้าจอสำหรับ Verification & Portfolio
```

---

## 4. Application Entry Point (`main.py`, `App.tsx`)

### 4.1 `backend/app/main.py`

#### หน้าที่ของไฟล์
เป็นจุดเริ่มต้น (Entry Point) ของ FastAPI Backend ทั้งหมด ทำหน้าที่สร้าง Application ผ่าน Factory Function `create_app()`, ผูก `lifespan` สำหรับ Initialize ฐานข้อมูล/Seed ข้อมูลเริ่มต้น/เริ่ม-หยุด `MonitoringScheduler`, ตั้งค่า CORS Middleware, ลงทะเบียน Global Exception Handlers, และ Mount Router `/api/v1`

#### Imports & Dependencies
- Standard library: `asynccontextmanager` (`contextlib`), `AsyncIterator` (`collections.abc`)
- Third-party: `FastAPI` (`fastapi`), `CORSMiddleware` (`fastapi.middleware.cors`)
- Internal modules: `api_v1_router` (`app.api.v1.router`), `get_settings` (`app.core.config`), `SessionLocal`, `init_db` (`app.core.database`), `register_exception_handlers` (`app.core.exceptions`), `MonitoringScheduler` (`app.monitoring.scheduler`), `monitoring_service`, `settings_service` (`app.services`), `seed_defaults` (`app.services.seed_service`)

#### Class & Function
- `create_app(*, enable_scheduler: bool = True) -> FastAPI`: Factory สำหรับสร้าง FastAPI instance (รองรับ `enable_scheduler=False` ใน Unit/Integration Tests เพื่อไม่ให้ Background loop รบกวน TestClient)
  - Inner async function `_scheduled_cycle() -> None`: เปิด `SessionLocal()` แล้วเรียก `monitoring_service.run_monitoring_cycle(db, actor="scheduler", source_ip="127.0.0.1")`
  - Inner function `_get_interval_seconds() -> int`: อ่าน `monitoring_interval_seconds` ล่าสุดจาก DB ผ่าน `settings_service.get_runtime_settings(db)`
  - Inner async context manager `lifespan(_app: FastAPI)`: ทำงานตอน Startup และ Shutdown
- Module-level instance: `app = create_app()` สำหรับ `uvicorn app.main:app`

#### Input/Output
- **Input:** Environment variables / `.env` ผ่าน `get_settings()`, parameter `enable_scheduler: bool`
- **Output:** Configured `FastAPI` application object พร้อม `app.state.scheduler` และ routes ใต้ `/api/v1`

#### อธิบาย Logic ทีละ Logical Block
1. **Load Config:** เรียก `cfg = get_settings()` เพื่ออ่านค่า App name, Version, Default interval และ CORS origins
2. **Prepare Scheduler Callbacks:** สร้าง `_scheduled_cycle()` และ `_get_interval_seconds()` โดยเปิด SQLAlchemy Session ใหม่ (`with SessionLocal() as db:`) ทุกครั้งที่ Scheduler ทำงาน เพื่อไม่ให้ถือ DB session ค้างข้าม Async cycle
3. **Instantiate `MonitoringScheduler`:** สร้าง Instance โดยส่ง callback ทั้งสองและ `default_interval_seconds=cfg.default_monitoring_interval_seconds`
4. **Define `lifespan`:**
   - Startup: เรียก `init_db()` (สร้าง Table ที่ยังไม่มี) -> เปิด `SessionLocal()` เพื่อเรียก `seed_defaults(db)` แบบ Idempotent -> ถ้า `enable_scheduler=True` ให้เรียก `await scheduler.start()`
   - `yield`: ส่งต่อให้แอปพลิเคชันรับ HTTP Request
   - Shutdown (`finally`): ถ้า `enable_scheduler=True` ให้เรียก `await scheduler.stop()` เพื่อ Cancel background task อย่างปลอดภัย
5. **Wire Middlewares, Exceptions & Routes:** เก็บ `application.state.scheduler = scheduler`, เพิ่ม `CORSMiddleware` จาก `cfg.cors_origins_list`, เรียก `register_exception_handlers(application)`, และ `application.include_router(api_v1_router, prefix="/api/v1")`

#### Error Handling
- Exception ระหว่าง HTTP request ถูกจับโดย `register_exception_handlers()` ซึ่งแปลง `NetGuardError`, `RequestValidationError`, และ `Exception` ให้เป็น Standard Error Envelope
- Exception ภายใน `_scheduled_cycle()` ถูก `MonitoringScheduler.run_once()` ดักจับและบันทึกลง `_last_error` โดยไม่ทำให้ Background loop ตาย

#### Security Considerations
- CORS ถูกจำกัดค่าเริ่มต้นเฉพาะ `http://127.0.0.1:5173` และ `http://localhost:5173` ไม่ได้เปิด `*` ใน `allow_origins`
- Scheduler ใช้ `actor="scheduler"` และ `source_ip="127.0.0.1"` ทำให้ Audit trail แยกออกชัดเจนระหว่างงานอัตโนมัติกับผู้ใช้งาน (`local_operator`)

#### ตัวอย่างการทำงาน
เมื่อรัน `uvicorn app.main:app --host 127.0.0.1 --port 8000` FastAPI จะรัน `lifespan` -> สร้างไฟล์ `netguard.db` พร้อม 10 ตาราง -> Seed settings 6 รายการ, Scope `192.0.2.0/24`, อุปกรณ์ Demo 6 เครื่อง, และ Default Demo Lab Monitor Job -> เริ่ม Scheduler loop

#### วิธีทดสอบ
```powershell
C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\.venv\Scripts\pytest.exe -v C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\tests\test_health.py
```
และใน `conftest.py` ทดสอบใช้ `create_app(enable_scheduler=False)` ร่วมกับ `TestClient`

#### คำถามทบทวน (Review Questions)
1. เหตุใด `create_app` จึงรับพารามิเตอร์ `enable_scheduler: bool = True` แทนการบังคับเปิด Scheduler ตลอดเวลา?
2. ทำไม `_scheduled_cycle()` และ `_get_interval_seconds()` จึงเปิด `with SessionLocal() as db:` ใหม่ทุกครั้งแทนการใช้ Session ตัวเดียวตลอดอายุแอป?
3. ถ้าเกิด Error ใน `_scheduled_cycle()` ระหว่างรัน Background loop จะเกิดอะไรขึ้นกับ FastAPI Server?

---

### 4.2 `frontend/src/App.tsx`

#### หน้าที่ของไฟล์
เป็น Root Component ของฝั่ง React SPA ทำหน้าที่ประกอบ Provider Layers (`BrowserRouter`, `ToastProvider`, `ModeProvider`) และกำหนด Client-Side Routing ทั้ง 8 หน้าภายใต้ Layout เดียวกัน (`AppLayout`)

#### Imports & Dependencies
- `react-router-dom`: `BrowserRouter`, `Navigate`, `Route`, `Routes`
- Layout & Context: `AppLayout`, `ToastProvider`, `ModeProvider`
- Pages: `OverviewPage`, `DevicesPage`, `MonitoringPage`, `AssessmentsPage`, `AlertsPage`, `ReportsPage`, `AuditLogsPage`, `SettingsPage`

#### Class & Function
- `AppRoutes()`: Component แยกส่วน `<Routes>` ออกมาจาก `<BrowserRouter>` เพื่อให้ Unit Tests (`testUtils.tsx`) สามารถห่อ `AppRoutes` ด้วย `<MemoryRouter>` ได้โดยไม่ชนกับ `BrowserRouter`
- `App()`: Default export สำหรับ `src/main.tsx`

#### Input/Output
- **Input:** Browser URL path (`/`, `/devices`, `/monitoring`, `/assessments`, `/alerts`, `/reports`, `/audit-logs`, `/settings`, หรือ path อื่นใด)
- **Output:** Rendered React Element Tree ภายใต้ Context Providers

#### อธิบาย Logic ทีละ Logical Block
1. **`App()` Provider Nesting:** ครอบ `BrowserRouter` -> `ToastProvider` -> `ModeProvider` -> `AppRoutes` เพื่อให้นำทาง, แสดง Toast notification, และเข้าถึง `demoMode`/`health` ได้จากทุกหน้า
2. **`AppRoutes()` Nested Route:** ใช้ `<Route element={<AppLayout />}>` เป็น Parent Layout Route แล้ว Render Page ทั้ง 8 หน้าใน `<Outlet />` พร้อม `<Route path="*" element={<Navigate to="/" replace />} />` เป็น Catch-all redirect

#### Error Handling
- Route ที่ไม่มีอยู่จริง (`*`) ถูก Redirect กลับ `/` แทนการแสดงหน้า Error 404 เปล่า
- Error จากการเรียก API ภายในแต่ละหน้าถูกจัดการในหน้าของตัวเองร่วมกับ `ErrorState` และ `ToastProvider`

#### Security Considerations
- ไม่มีการเก็บ Sensitive Credentials หรือ Token ใน Client Routing; การควบคุม Scope และ Mode ทั้งหมดบังคับซ้ำฝั่ง Backend เสมอ (Frontend เพียงแสดงสถานะและแจ้งเตือน)

#### ตัวอย่างการทำงาน
เมื่อผู้ใช้เข้า `/assessments` -> `AppLayout` render Sidebar + Header (`DEMO DATA MODE (RFC 5737)`) -> `AssessmentsPage` mount ใน `<Outlet />` และเรียก API โหลด Devices, Assessments, Findings

#### วิธีทดสอบ
```powershell
cd C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\frontend
npx vitest run src/__tests__/overview.test.tsx
```

#### คำถามทบทวน (Review Questions)
1. ทำไม `AppRoutes` ถึงถูก Export แยกจาก `App`?
2. ลำดับการครอบ `ToastProvider` กับ `ModeProvider` มีผลอย่างไรต่อการใช้งาน Hook ในหน้าต่างๆ?

---

## 5. Database Models (All 10 Tables)

### 5.1 `backend/app/core/database.py`

#### หน้าที่ของไฟล์
จัดการ SQLAlchemy 2.x `Engine`, `SessionLocal`, Declarative `Base`, ฟังก์ชัน `utc_now()`, FastAPI dependency `get_db()`, และ `init_db()` สำหรับสร้างตารางทั้งหมด

#### Imports & Dependencies
- `datetime`, `timezone` (`datetime`), `Generator` (`collections.abc`)
- `Engine`, `create_engine`, `event`, `DeclarativeBase`, `Session`, `sessionmaker` (`sqlalchemy` / `sqlalchemy.orm`)
- `get_settings` (`app.core.config`)

#### Class & Function
- `Base(DeclarativeBase)`: Base class ของ ORM models ทั้ง 10 ตาราง
- `utc_now() -> datetime`: คืนค่า Timezone-aware UTC datetime (`datetime.now(timezone.utc)`)
- `create_engine_from_url(url: str) -> Engine`: สร้าง Engine และผูก SQLite connect hook ตั้งค่า `PRAGMA foreign_keys=ON` และ `PRAGMA journal_mode=WAL`
- `get_db() -> Generator[Session, None, None]`: Dependency สำหรับ FastAPI (`yield db` แล้ว `db.close()` ใน `finally`)
- `init_db(bind_engine: Engine | None = None) -> None`: Import `app.models` เพื่อให้ Metadata ลงทะเบียนครบแล้วเรียก `Base.metadata.create_all()`

#### Input/Output
- **Input:** `DATABASE_URL` (เช่น `sqlite:///./netguard.db` หรือ PostgreSQL URL)
- **Output:** SQLAlchemy `Engine`, `Session` generator

#### อธิบาย Logic ทีละ Logical Block
1. ตรวจ `is_sqlite = url.startswith("sqlite")` เพื่อใส่ `{"check_same_thread": False}` เฉพาะ SQLite และตั้ง `pool_pre_ping=not is_sqlite` สำหรับ DB อื่น (เช่น PostgreSQL)
2. ถ้าเป็น SQLite จะลงทะเบียน Event listener `@event.listens_for(db_engine, "connect")` เพื่อเปิด Foreign Keys (SQLite ปิดไว้เป็นค่าเริ่มต้น!) และ WAL mode (ช่วยลด Lock contention ระหว่าง Scheduler กับ API)
3. สร้าง `SessionLocal` ด้วย `autocommit=False`, `autoflush=False`, `expire_on_commit=False` เพื่อป้องกัน DetachedInstanceError หลัง commit

#### Error Handling
- `get_db()` ใช้ `try ... finally: db.close()` รับประกันว่า Session ไม่รั่วแม้เกิด Exception ใน Route

#### Security Considerations
- SQLite `PRAGMA foreign_keys=ON` ป้องกันการสร้าง Orphan FK rows และ `PRAGMA journal_mode=WAL` ช่วยลด Lock contention

#### ตัวอย่างการทำงาน
เมื่อ FastAPI startup เรียก `init_db()` -> Import `app.models` -> สร้างตารางทั้ง 10 ตารางใน `netguard.db` หากยังไม่มี

#### วิธีทดสอบ
```powershell
C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\.venv\Scripts\pytest.exe -v C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\tests\test_persistence.py
```

#### คำถามทบทวน (Review Questions)
1. ทำไมต้องสั่ง `PRAGMA foreign_keys=ON` ทุกครั้งที่ Connect SQLite และ `journal_mode=WAL` ช่วยอะไรใน NetGuard?
2. `create_engine_from_url()` แยกพฤติกรรมระหว่าง SQLite กับ PostgreSQL อย่างไร?

---

### 5.2 สรุปโครงสร้าง ORM Models ทั้ง 10 ตาราง (`backend/app/models/*.py`)

#### หน้าที่ของไฟล์
นิยาม Schema ระดับ ORM ของฐานข้อมูลทั้ง 10 ตาราง พร้อม Primary Keys, Foreign Keys (`CASCADE` / `SET NULL`), `CheckConstraint`, `UniqueConstraint`, และ Composite `Index`

#### รายละเอียดทั้ง 10 ตาราง

| # | Model Class (`File`) | Table Name | Key Columns & Types | Constraints & Cascade Rules | Indexes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `Device` (`device.py`) | `devices` | `id`, `name`, `ip_address` (unique, 45), `hostname`, `mac_address`, `device_type`, `environment`, `os_guess`, `vendor`, `location`, `description`, `tags_json`, `status`, `is_monitored`, `is_demo`, `last_seen_at`, `last_latency_ms`, `last_packet_loss_pct`, `created_at`, `updated_at` | `status IN ('online','degraded','offline','unknown')`, `last_latency_ms >= 0`, `last_packet_loss_pct` 0..100; ลบ Device -> `CASCADE` ลบ `monitoring_jobs`, `monitoring_results`, `findings`, `alerts` | `ix_devices_status_monitored`, `ix_devices_demo_type`, `ip_address` |
| 2 | `MonitoringJob` (`monitoring.py`) | `monitoring_jobs` | `id`, `name`, `device_id` (FK -> `devices.id`), `target`, `probe_method`, `probe_port`, `interval_seconds`, `timeout_seconds`, `latency_threshold_ms`, `packet_loss_threshold_pct`, `is_active`, `is_demo`, `last_status`, `last_error`, `last_run_at`, `next_run_at` | `probe_method IN ('icmp','tcp','demo')`, `probe_port` 1..65535, `interval` 5..86400, `timeout` 1..60, `latency_threshold_ms > 0`, `loss_threshold` 0..100, `last_status IN ('idle','running','completed','failed','partial')` | `ix_monitoring_jobs_active_next_run` |
| 3 | `MonitoringResult` (`monitoring.py`) | `monitoring_results` | `id`, `device_id` (FK `CASCADE`), `job_id` (FK `SET NULL`), `status`, `probe_method`, `latency_ms`, `min_latency_ms`, `max_latency_ms`, `jitter_ms`, `packet_loss_pct`, `packets_sent`, `packets_received`, `error_message`, `is_demo`, `checked_at` | `status IN ('online','degraded','offline','monitoring_failed','unknown')`, `latency_ms >= 0`, `packet_loss_pct` 0..100, `packets_received <= packets_sent` | `ix_monitoring_results_device_checked`, `ix_monitoring_results_job_checked` |
| 4 | `AuthorizedScope` (`scope.py`) | `authorized_scopes` | `id`, `name` (unique), `cidr` (unique), `description`, `owner`, `max_hosts`, `expected_services_json`, `is_active`, `is_demo_scope`, `created_at`, `updated_at` | `max_hosts >= 1 AND max_hosts <= 254` | `ix_authorized_scopes_active_demo`, `cidr` |
| 5 | `Assessment` (`assessment.py`) | `assessments` | `id`, `scope_id` (FK `SET NULL`), `target_spec`, `profile`, `engine`, `status`, `is_demo`, `hosts_total`, `hosts_scanned`, `open_ports_count`, `findings_count`, `summary_json`, `limitations_note`, `error_message`, `started_at`, `completed_at`, `created_at` | `engine IN ('demo','nmap','tcp_socket')`, `status IN ('pending','running','completed','failed','cancelled','timed_out')`, counts `>= 0`; ลบ Assessment -> `CASCADE` `assessment_results` | `ix_assessments_status_created`, `ix_assessments_scope_created` |
| 6 | `AssessmentResult` (`assessment.py`) | `assessment_results` | `id`, `assessment_id` (FK `CASCADE`), `device_id` (FK `SET NULL`), `host_ip`, `port`, `protocol`, `state`, `service_name`, `service_version`, `banner`, `is_expected`, `discovered_at` | `UniqueConstraint(assessment_id, host_ip, port, protocol)`, `port` 1..65535, `protocol IN ('tcp','udp')` | `ix_assessment_results_assessment_host` |
| 7 | `SecurityFinding` (`finding.py`) | `security_findings` | `id`, `assessment_id` (FK `SET NULL`), `device_id` (FK `CASCADE`), `host_ip`, `port`, `protocol`, `service_name`, `rule_id`, `title`, `category`, `severity`, `status`, `evidence`, `remediation`, `risk_note`, `classification_reason`, `is_demo`, `detected_at`, `resolved_at`, `updated_at` | `severity IN ('critical','high','medium','low','informational','info')`, `status IN ('open','acknowledged','resolved','false_positive')`, `port` 1..65535 | `ix_security_findings_status_severity`, `ix_security_findings_device_status` |
| 8 | `Alert` (`alert.py`) | `alerts` | `id`, `device_id` (FK `CASCADE`), `assessment_id` (FK `SET NULL`), `alert_type`, `dedup_key`, `severity`, `status`, `title`, `message`, `metric_value`, `threshold_value`, `occurrence_count`, `first_triggered_at`, `last_triggered_at`, `is_demo`, `acknowledged_by`, `acknowledged_at`, `resolved_at`, `created_at` | `severity IN ('critical','high','warning','medium','low','info')`, `status IN ('new','acknowledged','resolved')` | `ix_alerts_status_severity_created`, `ix_alerts_device_status`, `ix_alerts_dedup_status` |
| 9 | `Setting` (`setting.py`) | `settings` | `id`, `key` (unique), `value`, `value_type`, `description`, `updated_at` | `value_type IN ('string','int','float','bool','json')` | `key` |
| 10 | `AuditLog` (`audit_log.py`) | `audit_logs` | `id`, `actor`, `action`, `resource_type`, `resource_id`, `status`, `details_json`, `created_at` | `status IN ('success','blocked','failed')` | `ix_audit_logs_action_created`, `ix_audit_logs_resource_created`, `created_at` |

#### ตัวอย่างการทำงาน & Security Considerations
- **Data Integrity:** `AssessmentResult` ใช้ `UniqueConstraint("assessment_id", "host_ip", "port", "protocol")` ป้องกันการบันทึกพอร์ตซ้ำในรอบการสแกนเดียวกัน
- **Audit Retention:** ตาราง `assessments` มีความสัมพันธ์กับ `authorized_scopes` แบบ `ondelete="SET NULL"` เพื่อไม่ให้ประวัติการประเมินหายเมื่อมีการลบ Scope, และ `audit_logs` ไม่มี Endpoint สำหรับแก้ไขหรือลบ

#### คำถามทบทวน (Review Questions)
1. ทำไม `monitoring_results.job_id` และ `assessments.scope_id` จึงใช้ `ondelete="SET NULL"` แทน `CASCADE`?
2. ทำไม `alerts.dedup_key` จึงไม่ใส่ `UNIQUE` constraint ตรงๆ บนคอลัมน์เดียว? *(Hint: เมื่อ Alert เดิมถูก `resolved` แล้วเกิดปัญหาซ้ำอีกรอบจะเกิดอะไรขึ้น?)*

---

## 6. API Endpoints (`/api/v1`)

### 6.1 `backend/app/core/config.py`
- **หน้าที่ของไฟล์:** โหลดการตั้งค่า Runtime จาก `.env` / Environment variables ผ่าน `BaseSettings` และตรวจจับ Nmap binary บน PATH หรือตำแหน่งติดตั้งมาตรฐานของ Windows
- **Imports & Dependencies:** `shutil`, `lru_cache` (`functools`), `Path` (`pathlib`), `BaseSettings`, `SettingsConfigDict` (`pydantic_settings`)
- **Class & Function:** `Settings(BaseSettings)` (`cors_origins_list` property), `get_settings() -> Settings`, `detect_nmap_path() -> str | None`
- **Input/Output:** Input คือตัวแปร Env (`.env.example`); Output คือ `Settings` singleton และ path ของ `nmap` (หรือ `None`)
- **อธิบาย Logic ทีละ Logical Block:** (1) โหลด `.env` จาก Root/Backend; (2) แปลง `cors_origins` string เป็น list ใน `cors_origins_list`; (3) `detect_nmap_path()` ตรวจ `shutil.which("nmap")` แล้วเช็ก `_WINDOWS_NMAP_CANDIDATES`
- **Error Handling:** `extra="ignore"` กัน Env var แปลกปลอมทำให้ App crash; คืน `None` อย่างปลอดภัยถ้าไม่พบ Nmap
- **Security Considerations:** `app_host="127.0.0.1"`, `demo_mode=True`, `max_assessment_hosts=64`, `max_cidr_prefix_len=24` เป็น Safety defaults
- **ตัวอย่างการทำงาน:** บนเครื่อง Windows ปัจจุบัน `detect_nmap_path()` คืน `None` ทำให้ `/api/v1/health` รายงาน `nmap_available: false`
- **วิธีทดสอบ:** รัน `pytest -v backend/tests/test_health.py`
- **คำถามทบทวน (Review Questions):** `detect_nmap_path()` ตรวจสอบตำแหน่งใดบ้าง และทำไม `get_settings()` จึงใช้ `@lru_cache`?

---

### 6.2 `backend/app/core/exceptions.py`
- **หน้าที่ของไฟล์:** นิยาม Domain Exception Hierarchy (`NetGuardError`) และ Global Exception Handlers เพื่อส่งคืน JSON Error Envelope มาตรฐานเดียวกันทั้งระบบ
- **Imports & Dependencies:** `logging`, `FastAPI`, `Request`, `RequestValidationError`, `JSONResponse`
- **Class & Function:** `NetGuardError` (`400`), `NotFoundError` (`404`), `ConflictError` (`409`), `ScopeNotAuthorizedError` (`403`), `ValidationDomainError` (`422`), `RateLimitExceededError` (`429`), `AssessmentTimeoutError` (`504`), `build_error_payload()`, `_sanitize_validation_errors()`, `register_exception_handlers()`
- **Input/Output:** Input คือ Domain/Validation/Runtime exceptions; Output คือ `JSONResponse` รูปแบบ `{"error": {"code", "message", "details"}}`
- **อธิบาย Logic ทีละ Logical Block:** (1) `_normalize_details()` แปลง `details` ให้เป็น list เสมอ; (2) `_sanitize_validation_errors()` แปลง Pydantic `ctx` เป็น string; (3) Handlers แยกจับ `NetGuardError`, `RequestValidationError` (`422`), และ `Exception` (`500`)
- **Error Handling:** ป้องกัน Stack trace รั่วไหลใน Handler 500 โดย Log ภายในเซิร์ฟเวอร์ผ่าน `logger.exception()` แล้วส่ง Generic message กลับ Client
- **Security Considerations:** ไม่เปิดเผย Internal DB schema หรือ File paths ใน HTTP `500` response
- **ตัวอย่างการทำงาน:** เมื่อส่ง IP ผิดรูปแบบมาที่ `/api/v1/devices` -> Pydantic/Service โยน `422` -> คืน `{"error": {"code": "REQUEST_VALIDATION_ERROR", ...}}`
- **วิธีทดสอบ:** รัน `pytest -v backend/tests/test_settings_and_audit.py`
- **คำถามทบทวน (Review Questions):** เหตุใด `_sanitize_validation_errors()` จึงต้องแปลง `ctx` เป็น `str` ก่อนคืน `JSONResponse`?

---

### 6.3 `backend/app/core/scope_guard.py`
- **หน้าที่ของไฟล์:** Gatekeeper บังคับ Mandatory Safety Scope ฝั่ง Server ป้องกันการสแกน Public IP, IPv6, Subnet ใหญ่เกิน `/24`, และ IP ที่ไม่อยู่ใน `authorized_scopes`
- **Imports & Dependencies:** `ipaddress`, `Mapping`, `Sequence` (`collections.abc`), `ScopeNotAuthorizedError`, `ValidationDomainError`
- **Class & Function:** `_parse_network()`, `_assert_safe_ipv4_range()`, `_expand_usable_hosts()`, `ScopeGuard.validate_scope_definition()`, `ScopeGuard.authorize_target()`
- **Input/Output:** Input คือ `target_spec`/`cidr_or_ip`, `active_scopes`, `demo_mode`, `max_hosts_per_run`; Output คือ `(normalized_target, matched_scope, expanded_hosts)`
- **อธิบาย Logic ทีละ Logical Block:** (1) Parse string ด้วย `ip_network(..., strict=False)`; (2) บล็อก IPv6, Global, Multicast, Link-Local, Unspecified, Reserved; (3) แยก Range ตามโหมด (`demo_mode=True` -> RFC 5737 เท่านั้น, `False` -> RFC 1918 + `127.0.0.0/8` เท่านั้น); (4) Expand hosts และเช็ก `<= max_hosts_per_run` (64) และ `<= 256`; (5) จับคู่ `network.subnet_of(scope_network)` กับ Scope ที่ `is_active=True` และ `is_demo_scope == demo_mode`
- **Error Handling:** Syntax ผิด -> `422 INVALID_TARGET_SYNTAX`; เกิน Host limit -> `422 TARGET_TOO_LARGE`; นอก Scope -> `403 TARGET_NOT_IN_ALLOWLIST`
- **Security Considerations:** ไม่มี Auto-allow แม้เป็น Private IP `192.168.x.x` เพื่อป้องกันการสแกนเครื่องอื่นใน LAN โดยไม่ได้ลงทะเบียน Scope ก่อน
- **ตัวอย่างการทำงาน:** `ScopeGuard.authorize_target("8.8.8.8", ...)` -> โยน `ScopeNotAuthorizedError` (`SCOPE_BLOCKED_RANGE`, `403`) ทันที
- **วิธีทดสอบ:** รัน `pytest -v backend/tests/test_scope_guard.py`
- **คำถามทบทวน (Review Questions):** ทำไม `ScopeGuard` ต้องตรวจทั้ง `is_demo_scope == demo_mode` และ `network.subnet_of(scope_network)`?

---

### 6.4 `backend/app/api/v1/router.py` & Representative Routers (`devices.py`, `monitoring.py`, `assessments.py`, `alerts.py`, `reports.py`, `settings.py`, `audit_logs.py`)
- **หน้าที่ของไฟล์:** `router.py` รวม Router ย่อยทั้ง 10 โมดูลเข้ากับ Prefix `/api/v1`; Router ย่อยแต่ละไฟล์ทำหน้าที่รับ HTTP request, Validate ผ่าน Pydantic v2 schema, Inject `db` (`get_db`) และ `client_ip` (`get_client_ip`), แล้วส่งต่อให้ Service Layer
- **Imports & Dependencies:** `APIRouter`, `Depends`, `Query`, `Request`, `Response`, `status` (`fastapi`), `Session` (`sqlalchemy.orm`), `app.api.deps`, `app.schemas.*`, `app.services.*`
- **Class & Function:** `api_v1_router` และ Route handlers หลัก เช่น `get_health`, `list_devices`, `create_device`, `run_monitoring_now`, `run_discovery_assessment`, `run_port_scan_assessment`, `import_discovered_devices`, `acknowledge_alert`, `resolve_alert`, `get_report_summary`, `export_report_csv`, `create_scope`, `list_audit_logs`
- **Input/Output:** Input คือ Query params, Path params, JSON payloads; Output คือ `ApiResponse[T]`, `PaginatedResponse[T]`, `204 No Content`, หรือ `text/csv` attachment

#### ตาราง Endpoints ทั้งหมดใน `/api/v1`

| Router File | Endpoint | Method | Response Schema | Key Service Function |
| :--- | :--- | :--- | :--- | :--- |
| `health.py` | `/api/v1/health` | `GET` | `ApiResponse[HealthRead]` | `settings_service.get_demo_mode`, `detect_nmap_path` |
| `devices.py` | `/api/v1/devices` | `GET` / `POST` | `PaginatedResponse` / `ApiResponse` (`201`) | `device_service.list_devices` / `create_device` |
| `devices.py` | `/api/v1/devices/{device_id}` | `GET` / `PATCH` / `DELETE` | `ApiResponse[DeviceRead]` / `204` | `device_service.get/update/delete_device` |
| `monitoring.py` | `/api/v1/monitoring/summary` | `GET` | `ApiResponse[MonitoringSummaryRead]` | `monitoring_service.get_monitoring_summary` |
| `monitoring.py` | `/api/v1/monitoring/run` | `POST` | `ApiResponse[MonitoringRunResponse]` | `monitoring_service.run_monitoring_cycle` |
| `monitoring.py` | `/api/v1/monitoring/jobs` | `GET` / `POST` | `PaginatedResponse` / `ApiResponse` (`201`) | `monitoring_service.list_jobs` / `create_job` |
| `monitoring.py` | `/api/v1/monitoring/jobs/{job_id}` | `PATCH` / `DELETE` | `ApiResponse[MonitoringJobRead]` / `204` | `monitoring_service.update_job` / `delete_job` |
| `monitoring.py` | `/api/v1/monitoring/results` | `GET` | `PaginatedResponse[MonitoringResultRead]` | `monitoring_service.list_results` |
| `monitoring.py` | `/api/v1/monitoring/results/export.csv` | `GET` | `text/csv` attachment | `monitoring_service.export_results_csv` |
| `metrics.py` | `/api/v1/metrics/overview` | `GET` | `ApiResponse[MetricsOverviewRead]` | `monitoring_service.get_metrics_overview` |
| `metrics.py` | `/api/v1/metrics/devices/{device_id}` | `GET` | `ApiResponse[DeviceMetricsRead]` | `monitoring_service.get_device_metrics` |
| `assessments.py` | `/api/v1/assessments/discovery` | `POST` | `ApiResponse[AssessmentDetailRead]` (`201`) | `assessment_service.run_discovery` |
| `assessments.py` | `/api/v1/assessments/port-scan` | `POST` | `ApiResponse[AssessmentDetailRead]` (`201`) | `assessment_service.run_port_scan` |
| `assessments.py` | `/api/v1/assessments` | `GET` | `PaginatedResponse[AssessmentSummaryRead]` | `assessment_service.list_assessments` |
| `assessments.py` | `/api/v1/assessments/{assessment_id}` | `GET` | `ApiResponse[AssessmentDetailRead]` | `assessment_service.get_assessment` |
| `assessments.py` | `/api/v1/assessments/{assessment_id}/import-devices` | `POST` | `ApiResponse[ImportDevicesResultRead]` (`201`) | `assessment_service.import_discovered_devices` |
| `findings.py` | `/api/v1/findings` & `/{finding_id}` | `GET` / `PATCH` | `PaginatedResponse` / `ApiResponse` | `finding_service.list/get/update_finding` |
| `alerts.py` | `/api/v1/alerts` & `/{id}/acknowledge`, `/resolve` | `GET` / `PATCH` | `PaginatedResponse` / `ApiResponse` | `alert_service.list/acknowledge/resolve_alert` |
| `reports.py` | `/api/v1/reports/summary` & `/export/csv` | `GET` | `ApiResponse[ReportSummaryRead]` / `text/csv` | `report_service.get_report_summary` / `export_report_csv` |
| `settings.py` | `/api/v1/settings` & `/scopes` & `/scopes/{id}` | `GET`/`PUT`/`POST`/`PATCH`/`DELETE` | `ApiResponse` / `PaginatedResponse` / `204` | `settings_service.*` |
| `audit_logs.py` | `/api/v1/audit-logs` | `GET` | `PaginatedResponse[AuditLogRead]` | `audit_service.list_audit_logs` |

- **อธิบาย Logic ทีละ Logical Block:** (1) `router.py` ผูกทั้ง 10 Routers เข้าด้วยกัน; (2) แต่ละ Endpoint แปลง Enum/Query params แล้วเรียก Service โดยส่ง `source_ip=get_client_ip(request)`; (3) Endpoints ที่สร้าง Resource (`POST`) ตั้ง Header `Location` และคืน `201 Created`
- **Error Handling:** ปล่อย Domain exceptions จาก Service ให้ Global Exception Handler ใน `exceptions.py` แปลงเป็น HTTP Status + Error Envelope อัตโนมัติ
- **Security Considerations:** Validation Bounds (`page >= 1`, `per_page <= 100`, `window_hours <= 8760`) กัน Query abuse; AuditLog มีเฉพาะ `GET` ไม่มี Endpoint แก้ไข/ลบ
- **ตัวอย่างการทำงาน:** `POST /api/v1/devices` -> Validate `DeviceCreate` -> `device_service.create_device()` -> คืน `201` พร้อม `Location: /api/v1/devices/{id}`
- **วิธีทดสอบ:** `pytest -v backend/tests/test_devices.py backend/tests/test_health.py`
- **คำถามทบทวน (Review Questions):** ทำไม Router Layer ถึงไม่ควรเขียน SQLAlchemy Query โดยตรง แต่ส่งต่อให้ Service และ Repository?

---

## 7. Network Monitoring Engine (`monitoring/*`)

### 7.1 `backend/app/monitoring/models.py`
- **หน้าที่ของไฟล์:** เก็บ Immutable Dataclass `ProbeResult` และ Pure Helper Functions สำหรับคำนวณ Packet Loss, Latency/Jitter, Availability % และ Probe Status
- **Imports & Dependencies:** `Sequence` (`collections.abc`), `dataclass` (`dataclasses`), `Literal` (`typing`)
- **Class & Function:** `ProbeResult`, `calculate_packet_loss_pct()`, `calculate_latency_stats()`, `calculate_availability_pct()`, `classify_probe_status()`, Constants `OBSERVABLE_STATUSES` & `UP_STATUSES`
- **Input/Output:** Input คือ `packets_sent`, `packets_received`, `samples_ms`, `statuses`, Thresholds; Output คือ Metrics ปัดเศษ 2 ตำแหน่งหรือ `ProbeStatus`
- **อธิบาย Logic ทีละ Logical Block:** (1) `calculate_packet_loss_pct()` กันหารด้วย 0 และ Clamp `[0.0, 100.0]`; (2) `calculate_latency_stats()` คำนวณ Avg/Min/Max/Jitter; (3) `calculate_availability_pct()` กรองเฉพาะ `OBSERVABLE_STATUSES` (`online`, `degraded`, `offline`) แล้วนับ `UP_STATUSES` (`online`, `degraded`); (4) `classify_probe_status()` แยก `offline` / `degraded` / `online`
- **Error Handling:** คืน `None` เมื่อไม่มี Samples และคืน `100.0` loss เมื่อ `packets_sent <= 0`
- **Security Considerations:** เป็น Pure functions ไม่มี Side-effect หรือ I/O
- **ตัวอย่างการทำงาน:** `calculate_availability_pct(["online", "monitoring_failed", "offline"])` -> ตัด `monitoring_failed` ออก -> เหลือ 2 ตัว (`online`, `offline`) -> คืน `50.0`
- **วิธีทดสอบ:** `pytest -v backend/tests/test_monitoring_probes.py`
- **คำถามทบทวน (Review Questions):** เหตุใด `calculate_availability_pct()` จึงตัด `monitoring_failed` และ `unknown` ออก?

---

### 7.2 `backend/app/monitoring/demo_probe.py`
- **หน้าที่ของไฟล์:** จำลองผล Monitoring Probe แบบ Deterministic สำหรับ RFC 5737 Demo Lab โดยไม่ส่ง Packet จริง (`0 packets`)
- **Imports & Dependencies:** `hashlib`, `ipaddress`, `app.monitoring.models`
- **Class & Function:** `_deterministic_samples_for_ip()`, `run_demo_probe(ip_address, count, latency_threshold_ms, packet_loss_threshold_pct, scenario)`
- **Input/Output:** Input คือ `ip_address`, `count`, thresholds, optional `scenario`; Output คือ `ProbeResult(probe_method="demo", is_demo=True)`
- **อธิบาย Logic ทีละ Logical Block:** (1) Validate IP และ `scenario` (`online`, `offline`, `high_latency`, `packet_loss`, `monitoring_failed`); (2) คืนผลจำลองตาม Scenario หรือ Baseline คงที่ของ `_DEMO_HOST_BASELINES_MS` / SHA-256 hash ของ IP
- **Error Handling:** โยน `ValueError` เมื่อ IP ว่าง, `count < 1`, หรือ `scenario` ไม่รู้จัก
- **Security Considerations:** Zero-packet simulation ป้องกันการยิง Traffic จริงระหว่าง Demo
- **ตัวอย่างการทำงาน:** `run_demo_probe("192.0.2.20", scenario="high_latency")` -> คืน `status="degraded"` พร้อม `latency_ms >= 145.0`
- **วิธีทดสอบ:** `pytest -v backend/tests/test_monitoring_probes.py -k demo`
- **คำถามทบทวน (Review Questions):** `run_demo_probe` สร้างค่า RTT ที่คงที่สำหรับ IP ที่ไม่ได้อยู่ใน `_DEMO_HOST_BASELINES_MS` ได้อย่างไร?

---

### 7.3 `backend/app/monitoring/icmp_probe.py`
- **หน้าที่ของไฟล์:** รัน ICMP Echo Request (`ping`) แบบ Asynchronous บน Windows/POSIX โดยไม่ใช้ `shell=True` และ Parse ผลเป็น `ProbeResult`
- **Imports & Dependencies:** `asyncio`, `ipaddress`, `re`, `sys`, `app.monitoring.models`
- **Class & Function:** `_extract_latency_samples()`, `parse_windows_ping_output()`, `parse_posix_ping_output()`, `_failed_icmp_result()`, `run_icmp_probe()`
- **Input/Output:** Input คือ `ip_address`, `count`, `timeout_seconds`, thresholds; Output คือ `ProbeResult(probe_method="icmp")`
- **อธิบาย Logic ทีละ Logical Block:** (1) Validate IP ด้วย `ipaddress.ip_address()`; (2) สร้าง Argument list ตาม OS (`-n`/`-w` บน Windows, `-c`/`-W` บน POSIX); (3) เรียก `asyncio.create_subprocess_exec(*cmd)` ภายใต้ `wait_for`; (4) Parse output ด้วย Regex; (5) คำนวณ stats และ `classify_probe_status()`
- **Error Handling:** `FileNotFoundError`, `PermissionError`, `TimeoutError`, หรือ Output parse ไม่ได้ -> คืน `status="monitoring_failed"` แทนการโยน Crash หรือ mark `offline`
- **Security Considerations:** Validate IP + ใช้ `create_subprocess_exec` (`shell=False`) ป้องกัน OS Command Injection 100% และไม่ต้องใช้ Raw socket root privilege
- **ตัวอย่างการทำงาน:** ถ้า `ping` คืน `time<1ms` บน Windows -> `_extract_latency_samples()` แปลงเป็น `0.5 ms`
- **วิธีทดสอบ:** `pytest -v backend/tests/test_monitoring_probes.py`
- **คำถามทบทวน (Review Questions):** เหตุใดจึงแยกความผิดพลาดตอนเรียก `ping` ออกเป็น `monitoring_failed` แทนที่จะตีความเป็น `offline`?

---

### 7.4 `backend/app/monitoring/tcp_probe.py`
- **หน้าที่ของไฟล์:** วัด TCP Handshake RTT ไปยัง `(ip_address, port)` สำหรับอุปกรณ์ที่บล็อก ICMP
- **Imports & Dependencies:** `asyncio`, `errno`, `ipaddress`, `time`, `app.monitoring.models`
- **Class & Function:** `_is_target_unreachable_error()`, `_close_writer_cleanly()`, `run_tcp_probe()`
- **Input/Output:** Input คือ `ip_address`, `port` (`1..65535`), `count`, `timeout_seconds`, thresholds; Output คือ `ProbeResult(probe_method="tcp")`
- **อธิบาย Logic ทีละ Logical Block:** (1) Validate IP, port, count, timeout; (2) วน `count` รอบเรียก `asyncio.open_connection(validated_ip, port)` จับเวลาด้วย `time.perf_counter()` แล้วปิด Writer; (3) แยก Target errors vs OS errors; (4) สรุปเป็น `ProbeResult`
- **Error Handling:** `TimeoutError`, `ConnectionRefusedError`, และ `_TARGET_UNREACHABLE_ERRNOS` (รวม Windows WSA `10050..10065`) ถือเป็น packet ไม่ตอบกลับ; Error อื่นคืน `monitoring_failed`
- **Security Considerations:** ปิด `StreamWriter` ใน `_close_writer_cleanly()` ทุกครั้งเพื่อกัน Socket file descriptor leak
- **ตัวอย่างการทำงาน:** ยิง TCP probe ไปพอร์ตเปิดบน `127.0.0.1` -> ได้ `packets_received == count` และ `latency_ms` จริง
- **วิธีทดสอบ:** `test_local_loopback_tcp_probe_open_and_closed_ports` ใน `test_monitoring_probes.py`
- **คำถามทบทวน (Review Questions):** `_is_target_unreachable_error()` มีไว้เพื่อแยกปัญหาประเภทใดออกจากกัน?

---

### 7.5 `backend/app/monitoring/engine.py`
- **หน้าที่ของไฟล์:** Dispatcher กลางของ Monitoring Engine ที่ตรวจ `ScopeGuard` ก่อนเลือกเรียก `demo_probe`, `icmp_probe`, หรือ `tcp_probe`
- **Imports & Dependencies:** `inspect`, `ipaddress`, `ValidationDomainError`, `ScopeGuard`, probe runners
- **Class & Function:** `_call_runner()`, `_validate_single_host_ip()`, `MonitoringEngine.__init__()`, `MonitoringEngine.probe_target()`
- **Input/Output:** Input คือ `ip_address`, `probe_method`, `active_scopes`, `demo_mode`, thresholds, `probe_port`; Output คือ `ProbeResult`
- **อธิบาย Logic ทีละ Logical Block:** (1) Validate `probe_method` (`icmp`/`tcp`/`demo`) และ single IP (ห้าม CIDR `/`); (2) ถ้า `demo_mode` หรือ `method=="demo"` เช็ก Demo scope แล้วเรียก `_demo_runner`; (3) ถ้าโหมดจริง บังคับเรียก `ScopeGuard.authorize_target(..., demo_mode=False)` แล้ว Dispatch ไป `_icmp_runner` หรือ `_tcp_runner`
- **Error Handling:** Method ผิดหรือ IP มี `/` -> `422`; Port นอก `1..65535` -> `422 INVALID_PROBE_PORT`; นอก Scope -> `403`
- **Security Considerations:** รับ Injectable runners ใน `__init__` เพื่อ Test ได้ง่าย โดยไม่เปิดช่อง Bypass `ScopeGuard` ใน Real mode
- **ตัวอย่างการทำงาน:** `MonitoringEngine().probe_target("192.0.2.1", "demo", active_scopes, demo_mode=True)`
- **วิธีทดสอบ:** `test_demo_probe_scenarios_and_monitoring_engine_scope_guard`
- **คำถามทบทวน (Review Questions):** หาก `demo_mode=False` และเรียก `probe_target()` โดยไม่มี Active scope ใน DB จะเกิดอะไรขึ้น?

---

### 7.6 `backend/app/monitoring/scheduler.py`
- **หน้าที่ของไฟล์:** `asyncio` Background Scheduler รันรอบ Monitoring อัตโนมัติตาม Interval โดยแยกจาก FastAPI routes
- **Imports & Dependencies:** `asyncio`, `inspect`, `logging`, `datetime`, `timezone`
- **Class & Function:** `MonitoringScheduler` (`start()`, `stop()`, `run_once()`, `_loop()`, `_resolve_interval()`, `get_status()`)
- **Input/Output:** Input คือ `cycle_callback`, `interval_provider`, `default_interval_seconds=60`, `min_interval_seconds=5`; Output คือ Periodic cycle executions และ `get_status()` dict
- **อธิบาย Logic ทีละ Logical Block:** (1) `start()` สร้าง `asyncio.Event` และ `asyncio.create_task(_loop())`; (2) `_loop()` เรียก `run_once()` ภายใต้ `asyncio.Lock` แล้วรอด้วย `asyncio.wait_for(_stop_event.wait(), timeout=interval)`; (3) `stop()` set event และ Shield/Cancel task ภายใน 0.5s
- **Error Handling:** `run_once()` จับ `Exception` (ยกเว้น `CancelledError`) เพื่อไม่ให้ Background loop หยุดทำงาน
- **Security Considerations:** มี `asyncio.Lock` ป้องกันการยิง Probe ซ้อนทับกันเมื่อรอบก่อนหน้ายังไม่เสร็จ
- **ตัวอย่างการทำงาน:** `main.py` เรียก `await scheduler.start()` ตอนเปิดเซิร์ฟเวอร์ และ `get_health()` อ่าน `scheduler.get_status()`
- **วิธีทดสอบ:** `test_monitoring_scheduler_start_tick_error_isolation_and_stop` ใน `test_monitoring_api.py`
- **คำถามทบทวน (Review Questions):** ทำไม `_loop()` จึงใช้ `asyncio.wait_for(self._stop_event.wait(), timeout=interval)` แทน `asyncio.sleep(interval)`?

---

### 7.7 `backend/app/services/monitoring_service.py`
- **หน้าที่ของไฟล์:** Service หลักจัดการรอบ Monitoring (`run_monitoring_cycle`), `MonitoringJob` CRUD, Summary KPIs (`get_monitoring_summary`), Time-series metrics (`get_metrics_overview`, `get_device_metrics`), และ Export CSV (`export_results_csv`)
- **Imports & Dependencies:** `csv`, `io`, `OrderedDict`, `datetime`, `timedelta`, `ScopeGuard`, `MonitoringEngine`, Repositories, `alert_service`, `settings_service`, `record_audit`
- **Class & Function:** `_sanitize_csv_cell()`, `serialize_result()`, `list/get/create/update/delete_job()`, `_resolve_target_devices()`, `run_monitoring_cycle()`, `get_monitoring_summary()`, `list_results()`, `export_results_csv()`, `get_metrics_overview()`, `get_device_metrics()`
- **Input/Output:** Input คือ `Session` + Job/Run parameters; Output คือ `MonitoringRunResponse`, `MonitoringSummaryRead`, `MetricsOverviewRead`, `DeviceMetricsRead`, หรือ CSV string
- **อธิบาย Logic ทีละ Logical Block:** (1) อ่าน `runtime_settings` (`demo_mode`, thresholds); (2) Pre-flight `ScopeGuard` check ทุกเครื่องเมื่อ `not demo_mode`; (3) รัน Probe และบันทึก `MonitoringResult`; (4) อัปเดต `Device.status` ยกเว้นเมื่อ `monitoring_failed`; (5) ยิง Alert (`device_unavailable`, `monitoring_failure`, `high_latency`, `packet_loss`); (6) อัปเดต `MonitoringJob` และ `record_audit("monitoring.run")`
- **Error Handling:** Device/Job ไม่พบ -> `404`; Scope ไม่ผ่าน -> บันทึก `AuditLog(outcome="rejected")` + Commit ก่อน Raise `403`
- **Security Considerations:** `_sanitize_csv_cell()` เติม `'` นำหน้าเซลล์ที่ขึ้นต้นด้วย `=`, `+`, `-`, `@`, `\t`, `\r` ป้องกัน CSV Formula Injection
- **ตัวอย่างการทำงาน:** เมื่อ `POST /api/v1/monitoring/run` ทำงานใน Demo mode -> ตรวจ 6 อุปกรณ์ -> สร้าง 6 `MonitoringResult` -> คืน `checked_count: 6`
- **วิธีทดสอบ:** `pytest -v backend/tests/test_monitoring_api.py`
- **คำถามทบทวน (Review Questions):** เหตุใด Pre-flight ScopeGuard check จึงต้อง Commit `AuditLog(outcome="rejected")` ก่อน Raise exception?

---

## 8. Authorized Assessment Engine (`assessment/*`)

### 8.1 `backend/app/assessment/models.py`
- **หน้าที่ของไฟล์:** กำหนด Profiles (`TOP_PORTS`, `COMMON_WEB_PORTS`), `PORT_SERVICE_MAP`, `DEFAULT_ASSESSMENT_RISK_NOTE`, Domain Dataclasses และ Validators
- **Imports & Dependencies:** `ipaddress`, `Sequence`, `dataclass`, `ValidationDomainError`
- **Class & Function:** `DiscoveredHost`, `PortObservation`, `ClassifiedFinding`, `AssessmentRunOutput`, `validate_host_ips()`, `validate_custom_ports()`, `resolve_profile_ports()`
- **Input/Output:** Input คือรายการ Host IPs, Profile name, Custom ports; Output คือ Validated IPv4 list และ Port list (`<= 100`)
- **อธิบาย Logic ทีละ Logical Block:** `validate_host_ips()` ปฏิเสธ CIDR `/`, flag `-`, และ IPv6; `validate_custom_ports()` เช็ก `1..65535` และจำกัดสูงสุด `100` พอร์ต
- **Error Handling:** โยน `ValidationDomainError` (`422`) พร้อมรหัสเฉพาะ (`EMPTY_TARGET_HOSTS`, `INVALID_PORT`, `TOO_MANY_CUSTOM_PORTS`)
- **Security Considerations:** ปฏิเสธ IP ที่ขึ้นต้นด้วย `-` กัน Argument injection เมื่อส่งให้ Nmap
- **ตัวอย่างการทำงาน:** `resolve_profile_ports("common_web")` คืน `[80, 443, 8000, 8080, 8443]`
- **วิธีทดสอบ:** `pytest -v backend/tests/test_assessments_and_findings.py`
- **คำถามทบทวน (Review Questions):** `validate_host_ips()` ป้องกัน Input รูปแบบใดบ้าง?

---

### 8.2 `backend/app/assessment/rate_limiter.py`
- **หน้าที่ของไฟล์:** ควบคุมอัตราการยิง Assessment (Sliding-Window Rate Limiter) และป้องกันการสแกน Target เดียวกันซ้อนทับ (Per-Target Lock)
- **Imports & Dependencies:** `threading`, `time`, `defaultdict`, `deque`, `contextmanager`, `ConflictError`, `RateLimitExceededError`, `ValidationDomainError`
- **Class & Function:** `AssessmentRateLimiter` (`_prune()`, `check_rate_limit()`, `acquire_target()`, `release_target()`, `is_target_locked()`, `target_lock()`, `reset()`)
- **Input/Output:** Input คือ `key` (เช่น `source_ip` หรือ `normalized_target`); Output คือ Lock context หรือ Raise `429` / `409`
- **อธิบาย Logic ทีละ Logical Block:** ใช้ `threading.Lock` ครอบ `deque` ของ Timestamps -> `_prune()` ลบ Timestamp เก่ากว่า `window_seconds` -> ถ้า `len(bucket) >= max_requests` (5 req/60s) คำนวณ `retry_after` แล้วโยน `429`
- **Error Handling:** `RateLimitExceededError` (`429`), `ConflictError` (`409 ASSESSMENT_TARGET_LOCKED`), `target_lock()` ใช้ `try/finally` คืน Lock เสมอ
- **Security Considerations:** ป้องกัน DoS ตัวเองหรือสแกนเป้าหมายถี่เกินไปโดยไม่ตั้งใจ
- **ตัวอย่างการทำงาน:** ยิง `/assessments/port-scan` เกิน 5 ครั้งใน 60 วินาที -> ครั้งที่ 6 ได้ HTTP `429`
- **วิธีทดสอบ:** `test_assessment_rate_limiter_enforces_429_and_audits`
- **คำถามทบทวน (Review Questions):** `target_lock()` ป้องกันปัญหาอะไรเมื่อผู้ใช้กดปุ่ม Scan เป้าหมายเดิมซ้ำ 2 ครั้งพร้อมกัน?

---

### 8.3 `backend/app/assessment/demo_scanner.py`
- **หน้าที่ของไฟล์:** จำลอง Host Discovery และ Port Scan สำหรับ RFC 5737 Demo Lab โดยไม่ส่ง Packet จริง (`0 packets`)
- **Imports & Dependencies:** `Sequence`, `dataclass`, `app.assessment.models`
- **Class & Function:** `_DemoHostFixture`, `_DEMO_HOST_FIXTURES`, `_build_ad_hoc_demo_fixture()`, `run_demo_discovery()`, `run_demo_port_scan()`
- **Input/Output:** Input คือ `hosts`, `profile`, `ports`; Output คือ `(discovered_hosts, observations, DEMO_LIMITATIONS_NOTE)`
- **อธิบาย Logic ทีละ Logical Block:** จับคู่ IP กับ Fixture ใน `_DEMO_HOST_FIXTURES` (เช่น `192.0.2.20` มี port `23/telnet` และ `5432/postgresql`, `192.0.2.30` มี `445/microsoft-ds`) แล้วกรองเฉพาะพอร์ตที่อยู่ใน Profile ที่เลือก
- **Error Handling:** Validate ผ่าน `validate_host_ips()` และ `resolve_profile_ports()`
- **Security Considerations:** ไม่มีการเปิด Socket หรือส่ง Packet ใดๆ ออกเครือข่าย
- **ตัวอย่างการทำงาน:** สแกน `192.0.2.20` (`top_ports`) -> คืนพอร์ต `22`, `23`, `5432` เพื่อให้ Risk rules จำแนก `high` (telnet) และ `medium` (postgresql)
- **วิธีทดสอบ:** `test_tc15_finding_classification_rules_and_triage_update`
- **คำถามทบทวน (Review Questions):** ทำไม `192.0.2.20` จึงถูกออกแบบให้มีพอร์ต `23/telnet` ใน Demo fixture?

---

### 8.4 `backend/app/assessment/nmap_scanner.py`
- **หน้าที่ของไฟล์:** Wrapper รัน Nmap แบบ Non-Offensive (`shell=False`) และ Parser แปลง XML (`-oX -`) เป็น `DiscoveredHost` และ `PortObservation`
- **Imports & Dependencies:** `asyncio`, `contextlib`, `xml.etree.ElementTree`, `detect_nmap_path`, `AssessmentTimeoutError`, `NetGuardError`, `ValidationDomainError`
- **Class & Function:** `_resolve_nmap_binary()`, `_terminate_subprocess()`, `_exec_nmap()`, `parse_nmap_xml()`, `run_nmap_discovery()`, `run_nmap_port_scan()`
- **Input/Output:** Input คือ `hosts`, `profile`, `ports`, `timeout_seconds`; Output คือ `(discovered_hosts, observations, NMAP_LIMITATIONS_NOTE)`
- **อธิบาย Logic ทีละ Logical Block:** (1) หา binary ด้วย `detect_nmap_path()`; (2) สร้าง Args (`-sn -oX -` หรือ `-sT -sV -Pn --host-timeout ... -p ... -oX -`); (3) รันด้วย `create_subprocess_exec(..., shell=False)`; (4) Parse XML ดึงเฉพาะ `<host>` ที่ไม่ `down` และ `<port>` ที่ `state=="open"`
- **Error Handling:** Timeout -> `_terminate_subprocess()` (`terminate` -> `kill`) + `AssessmentTimeoutError` (`504`); Non-zero exit -> `502 NMAP_EXECUTION_FAILED`; XML พัง -> `422 NMAP_XML_PARSE_ERROR`
- **Security Considerations:** ห้าม `shell=True`, ใช้ `-sT -sV -Pn` เท่านั้น (ไม่ใช้ NSE exploit/vuln/brute scripts)
- **ตัวอย่างการทำงาน:** `parse_nmap_xml(sample_xml)` แปลง `srtt="4500"` เป็น `latency_ms=4.5` และรวม `product`/`version` เป็น `service_version`
- **วิธีทดสอบ:** `test_nmap_xml_parser_and_local_tcp_fallback_scanner`
- **คำถามทบทวน (Review Questions):** เหตุใด NetGuard จึงเลือกใช้ `-oX -` (XML stdout) แทนการ Parse Text output ปกติของ Nmap?

---

### 8.5 `backend/app/assessment/tcp_scanner.py`
- **หน้าที่ของไฟล์:** Fallback Port Scanner ด้วย Pure Python `asyncio` TCP Connect เมื่อเครื่อง Host ไม่มี Nmap
- **Imports & Dependencies:** `asyncio`, `contextlib`, `errno`, `time`, `app.assessment.models`
- **Class & Function:** `_probe_single_tcp_port()`, `run_tcp_port_scan()` (`TCP_SCANNER_CONCURRENCY = 20`)
- **Input/Output:** Input คือ `hosts`, `profile`, `ports`, `per_port_timeout=1.5`, `max_concurrency=20`; Output คือ `(discovered_hosts, observations, TCP_FALLBACK_LIMITATIONS_NOTE)`
- **อธิบาย Logic ทีละ Logical Block:** ใช้ `asyncio.Semaphore(20)` จำกัด Concurrency -> `asyncio.open_connection(host_ip, port)` -> จำแนก `open`, `closed` (`ECONNREFUSED`), `filtered` (`TimeoutError`), `unreachable` -> สร้าง `DiscoveredHost` จาก Host ที่ตอบ `open`/`closed` และ `PortObservation` เฉพาะพอร์ต `open`
- **Error Handling:** ยกเลิก Tasks ที่เหลือทั้งหมดใน `except BaseException` หากถูก Cancel กลางคัน และปิด `writer` ใน `finally`
- **Security Considerations:** จำกัด Concurrency <= 20 เพื่อไม่ให้เกิด SYN/Socket flood ในเครือข่าย Lab
- **ตัวอย่างการทำงาน:** ทดสอบสแกน Local TCP server บน `127.0.0.1` -> พบพอร์ตที่เปิดอยู่โดยไม่ต้องติดตั้ง Nmap
- **วิธีทดสอบ:** `test_nmap_xml_parser_and_local_tcp_fallback_scanner`
- **คำถามทบทวน (Review Questions):** `tcp_scanner.py` มีข้อจำกัดใดเมื่อเทียบกับ `nmap_scanner.py`?

---

### 8.6 `backend/app/assessment/discovery.py`
- **หน้าที่ของไฟล์:** ประสานการทำ Authorized Host Discovery บน CIDR โดยตรวจ `ScopeGuard` ก่อนเลือกใช้ `demo`, `nmap -sn`, หรือ `run_fallback_discovery`
- **Imports & Dependencies:** `asyncio`, `contextlib`, `errno`, `sys`, `time`, `ScopeGuard`, `detect_nmap_path`, `run_demo_discovery`, `run_nmap_discovery`
- **Class & Function:** `_probe_host_tcp_alive()`, `_probe_host_icmp_alive()`, `run_fallback_discovery()`, `discover_authorized_hosts()`
- **Input/Output:** Input คือ `target_spec`, `active_scopes`, `demo_mode`, `max_hosts=64`, `timeout_seconds=30`; Output คือ `(normalized_target, matched_scope, expanded_hosts, discovered_hosts, used_engine)`
- **อธิบาย Logic ทีละ Logical Block:** (1) `ScopeGuard.authorize_target()` เป็นอันดับแรก; (2) ถ้า `demo_mode` ใช้ `run_demo_discovery`; (3) ถ้าพบ Nmap ใช้ `run_nmap_discovery`; (4) Fallback สแกน TCP ports `(22, 80, 443, 445)` + ICMP 1 packet ภายใต้ Semaphore `20`
- **Error Handling:** ยกเลิก Tasks และ Kill ping subprocess เมื่อ Timeout/Cancelled
- **Security Considerations:** ป้องกันการ Sweep CIDR ที่เกินขนาดหรืออยู่นอก Scope
- **ตัวอย่างการทำงาน:** Discovery `192.0.2.0/26` ใน Demo mode คืน 6 hosts (`192.0.2.1`..`.30`) พร้อม `used_engine="demo"`
- **วิธีทดสอบ:** `test_authorized_demo_discovery_and_selective_import_devices`
- **คำถามทบทวน (Review Questions):** ใน Fallback discovery, `_probe_host_tcp_alive` ทดสอบพอร์ตใดบ้าง และทำไม `ConnectionRefusedError` ยังถือว่า Host online?

---

### 8.7 `backend/app/assessment/engine.py`
- **หน้าที่ของไฟล์:** Orchestrator หลักของการทำ Port Assessment รวม ScopeGuard, Engine selection, Rate limiting, Target locking, Timeout และ Risk classification
- **Imports & Dependencies:** `asyncio`, `json`, `AssessmentRateLimiter`, `classify_observations`, `mark_expected_observations`, `ScopeGuard`, Scanners
- **Class & Function:** `_extract_expected_services()`, `_build_summary()`, `AssessmentEngine` (`_select_engine()`, `run_assessment()`)
- **Input/Output:** Input คือ `target_spec`, `active_scopes`, `demo_mode`, `engine`, `profile`, `ports`, `max_hosts`, `timeout_seconds`; Output คือ `AssessmentRunOutput`
- **อธิบาย Logic ทีละ Logical Block:** (1) Validate `timeout_seconds >= 1` และ `resolve_profile_ports()`; (2) `_select_engine()` บังคับ `"demo"` เมื่อ `demo_mode=True` หรือ fallback `"nmap"` -> `"tcp_socket"` เมื่อไม่มี Nmap; (3) **`ScopeGuard.authorize_target()` ก่อน Rate Limit & Lock**; (4) `check_rate_limit()` + `target_lock()`; (5) `asyncio.wait_for(_execute_scan())`; (6) `mark_expected_observations()` + `classify_observations()`
- **Error Handling:** Timeout -> `AssessmentTimeoutError` (`504`)
- **Security Considerations:** ลำดับการตรวจ Scope ก่อน Rate Limit ป้องกันการเปลือง Quota และรับประกันว่าไม่มี Packet ใดหลุดออกนอก Scope
- **ตัวอย่างการทำงาน:** เมื่อ `demo_mode=False`, `engine="auto"` บนเครื่องที่ไม่มี Nmap -> `effective_engine="tcp_socket"` พร้อม note อธิบายการ Fallback
- **วิธีทดสอบ:** `pytest -v backend/tests/test_assessments_and_findings.py`
- **คำถามทบทวน (Review Questions):** ลำดับ 4 ขั้นตอนแรกใน `AssessmentEngine.run_assessment()` คืออะไร และทำไมต้องเรียงลำดับเช่นนั้น?

---

### 8.8 `backend/app/services/assessment_service.py`
- **หน้าที่ของไฟล์:** Service layer เชื่อม `AssessmentEngine` / `discovery.py` เข้ากับ Database (`Assessment`, `AssessmentResult`, `SecurityFinding`, `Alert`, `Device`, `AuditLog`) และ Selective device import
- **Imports & Dependencies:** `asyncio`, `ipaddress`, `json`, `AssessmentEngine`, `AssessmentRateLimiter`, `ScopeGuard`, Repositories, `alert_service`, `settings_service`, `record_audit`
- **Class & Function:** `get_assessment_rate_limiter()`, `_annotate_discovered_hosts()`, `serialize_assessment_detail()`, `list_assessments()`, `get_assessment()`, `run_discovery()`, `run_port_scan()`, `import_discovered_devices()`
- **Input/Output:** Input คือ `db`, `DiscoveryRequest`/`PortScanRequest`/`ImportDevicesRequest`; Output คือ `Assessment` (พร้อม Relations) หรือ `ImportDevicesResultRead`
- **อธิบาย Logic ทีละ Logical Block:** (1) `run_discovery()`/`run_port_scan()` บันทึก Assessment + Results + Findings; (2) ยิง Alert เฉพาะ Findings ที่ `severity in {"critical", "high", "medium"}` และไม่ใช่ `AUTHORIZED_BASELINE_SERVICE`; (3) `import_discovered_devices()` ตรวจ ScopeGuard ซ้ำแล้วข้าม IP ที่มีอยู่แล้ว (`skipped_ips`)
- **Error Handling:** จับ `ScopeNotAuthorizedError`/`ValidationDomainError`/`RateLimitExceededError`/`ConflictError` -> บันทึก Audit `rejected`; จับ `AssessmentTimeoutError` -> บันทึก `Assessment(status="timed_out")` + Audit `failed` แล้ว Re-raise
- **Security Considerations:** `import_discovered_devices()` ตรวจ `ScopeGuard.authorize_target()` ซ้ำกับทั้ง Assessment target และ Host IP ทุกตัวใน Request
- **ตัวอย่างการทำงาน:** `import_discovered_devices()` เมื่อมี 2 IP ใหม่และ 1 IP ซ้ำ -> นำเข้า 2, ข้าม 1, บันทึก Audit `assessment.import_devices`
- **วิธีทดสอบ:** `test_authorized_demo_discovery_and_selective_import_devices`
- **คำถามทบทวน (Review Questions):** Finding ระดับ `low` และ `informational` ถูกส่งไปสร้าง Alert ใน `run_port_scan()` หรือไม่?

---

## 9. Alert Deduplication & Risk Classification Logic

### 9.1 `backend/app/assessment/risk_rules.py`
- **หน้าที่ของไฟล์:** จำแนก `PortObservation` (`state == "open"`) เป็น `ClassifiedFinding` แบบ Deterministic Rule-Based โดยเทียบกับ `expected_services` ของ Scope
- **Imports & Dependencies:** `Sequence`, `DEFAULT_ASSESSMENT_RISK_NOTE`, `PORT_SERVICE_MAP`, `ClassifiedFinding`, `PortObservation`
- **Class & Function:** `_canonical_service_name()`, `_normalize_expected_tokens()`, `is_observation_expected()`, `mark_expected_observations()`, `classify_observations()`
- **Input/Output:** Input คือ `observations`, `expected_services`; Output คือ `list[PortObservation]` (with `is_expected`) และ `list[ClassifiedFinding]`
- **อธิบาย Logic ทีละ Logical Block:**
  1. ตรง `expected_services` -> `AUTHORIZED_BASELINE_SERVICE` (`informational`)
  2. `{21, 23, 513}` (`ftp`/`telnet`/`rlogin`) -> `UNENCRYPTED_LEGACY_ADMIN` (`high`)
  3. `{6379}` (`redis`) -> `UNEXPECTED_DATABASE_OR_REMOTE_MGMT` (`high`)
  4. `{445, 3306, 3389, 5432, 5900}` (`smb`/`mysql`/`rdp`/`postgresql`/`vnc`) -> `UNEXPECTED_DATABASE_OR_REMOTE_MGMT` (`medium`)
  5. `{8000, 8080}` (`http-proxy`/`http-alt`) -> `UNEXPECTED_HTTP_OR_SERVICE` (`medium`)
  6. พอร์ตเปิดอื่นๆ นอก Baseline -> `UNEXPECTED_HTTP_OR_SERVICE` (`low`)
- **Error Handling:** ข้าม Observation ที่ `state != "open"`; คืนค่า fallback `"unknown"` เมื่อไม่มีชื่อ Service
- **Security Considerations:** ทุก Non-baseline finding แนบ `DEFAULT_ASSESSMENT_RISK_NOTE` ป้องกันการตีความผิดว่าพอร์ตเปิด = ช่องโหว่ที่เจาะได้จริง
- **ตัวอย่างการทำงาน:** ใน Demo Lab (`expected_services=["ssh","https","dns"]`), พอร์ต `22/ssh` ได้ `informational`, พอร์ต `23/telnet` ได้ `high`, พอร์ต `5432/postgresql` ได้ `medium`
- **วิธีทดสอบ:** `test_tc15_finding_classification_rules_and_triage_update`
- **คำถามทบทวน (Review Questions):** หาก Scope เพิ่ม `"postgresql"` เข้าไปใน `expected_services` แล้วสแกน `192.0.2.20` ใหม่ พอร์ต `5432` จะถูกจัดเป็น Finding ระดับใด?

---

### 9.2 `backend/app/services/alert_service.py` & `backend/app/repositories/alert_repository.py`
- **หน้าที่ของไฟล์:** ลด Alert Fatigue ด้วย Deduplication (`dedup_key`, `occurrence_count`) และจัดการสถานะ Alert (`new` -> `acknowledged` -> `resolved`)
- **Imports & Dependencies:** `Session`, `utc_now`, `ConflictError`, `NotFoundError`, `Alert`, `alert_repository`, `AlertRead`, `record_audit`
- **Class & Function:** `serialize_alert()`, `trigger_alert()`, `list_alerts()`, `get_alert()`, `acknowledge_alert()`, `resolve_alert()`, และ Repository functions `find_active_by_dedup_key()`, `count_active_alerts()`
- **Input/Output:** Input คือ `alert_type`, `severity`, `device_id`, `dedup_qualifier`, `metric_value`, `threshold_value`; Output คือ `Alert` ORM instance
- **อธิบาย Logic ทีละ Logical Block:** (1) สร้าง `dedup_key = f"{alert_type}:{scope_part}:{dedup_qualifier}"`; (2) `find_active_by_dedup_key()` ค้นหาแถวที่ `dedup_key` ตรงกันและ `status IN ("new", "acknowledged")`; (3) ถ้าพบ -> `occurrence_count += 1` + อัปเดต `last_triggered_at`, `metric_value`, `message`; (4) ถ้าไม่พบ -> สร้างแถวใหม่ `status="new"`; (5) `acknowledge_alert()` / `resolve_alert()` เปลี่ยนสถานะพร้อม Audit log
- **Error Handling:** พยายาม Acknowledge alert ที่ `resolved` แล้ว -> โยน `ConflictError` (`409`); ไม่พบ ID -> `NotFoundError` (`404`)
- **Security Considerations:** ทุก Action เปลี่ยนสถานะ Alert บันทึกลง `audit_logs` พร้อม `actor` และ `source_ip`
- **ตัวอย่างการทำงาน:** Device #4 Latency เกินเกณฑ์ 3 รอบติดกัน -> มี Alert 1 แถว (`dedup_key="high_latency:4:latency"`, `occurrence_count=3`)
- **วิธีทดสอบ:** `test_tc12_and_tc13_high_latency_alert_and_deduplication_lifecycle` และ `test_unexpected_service_alert_deduplication_and_lifecycle`
- **คำถามทบทวน (Review Questions):** เมื่อ Alert ถูกเปลี่ยนสถานะเป็น `resolved` แล้วเกิดเหตุการณ์เดิมซ้ำอีก ระบบจะอัปเดตแถวเก่าหรือสร้างแถวใหม่?

---

### 9.3 Supporting Services: `device_service.py`, `settings_service.py`, `audit_service.py`, `report_service.py`
- **`device_service.py`:**
  - *หน้าที่/Logic:* CRUD อุปกรณ์ (`list/get/create/update/delete_device`) โดยเช็ก Duplicate `ip_address` (`ConflictError` `409`), แปลง `tags` <-> `tags_json`, และ `record_audit()` ทุก Mutation
  - *Error/Security:* กัน Null ทับฟิลด์สำคัญ (`_NON_NULLABLE_FIELDS`); *ทดสอบ:* `test_devices.py`
- **`settings_service.py`:**
  - *หน้าที่/Logic:* อ่าน/อัปเดต Typed runtime settings (`monitoring_interval_seconds`, `latency_threshold_ms`, `packet_loss_threshold_pct`, `demo_mode`, `report_title`, `report_include_limitations`) และ CRUD `AuthorizedScope` โดยเรียก `ScopeGuard.validate_scope_definition()` ทุกครั้ง
  - *Error/Security:* เมื่อ `ScopeGuard` หรือ Duplicate check ปฏิเสธ จะเรียก `_persist_scope_rejection_audit()` บันทึก Audit `rejected` ก่อน Raise; *ทดสอบ:* `test_settings_and_audit.py`, `test_scope_guard.py`
- **`audit_service.py`:**
  - *หน้าที่/Logic:* `normalize_outcome_status()` แปลง `rejected`/`denied` -> `blocked` และ `error` -> `failed`; `record_audit()` สร้าง `AuditLog` ใน Session ปัจจุบัน; `list_audit_logs()` กรองแบบ Paginated
  - *Error/Security:* Outcome ผิด -> `422 INVALID_AUDIT_OUTCOME`; Immutable log ไม่มีเมธอดแก้ไขหรือลบ
- **`report_service.py`:**
  - *หน้าที่/Logic:* `get_report_summary()` รวม 8 ส่วน (Header/Period, Authorized Scopes, Device Inventory, Availability, Performance Metrics, Security Findings, Active Alerts, Recommendations & Limitations) และ `export_report_csv()` Export 4 ประเภท (`summary`, `monitoring`, `devices`, `findings`)
  - *Error/Security:* ใช้ `_sanitize_csv_cell` กัน CSV Formula Injection และแนบ Limitations disclaimer เสมอ (`_build_limitations`); *ทดสอบ:* `test_tc18_report_summary_all_8_sections_and_csv_exports`

---

## 10. Frontend Components & State Management

### 10.1 `frontend/src/services/api.ts`
- **หน้าที่ของไฟล์:** Typed HTTP API Client สื่อสารกับ `/api/v1/*` แกะ Response envelope และแปลง Error JSON เป็น `ApiClientError`
- **Imports & Dependencies:** TypeScript interfaces จาก `../types/api`
- **Class & Function:** `ApiClientError`, `buildQuery()`, `parseErrorResponse()`, `requestJson<T>()`, `apiClient` object
- **Input/Output:** Input คือ Typed request payloads & query params; Output คือ Unwrapped data (`T`), `PaginatedResponse<T>`, หรือ CSV URL string
- **อธิบาย Logic ทีละ Logical Block:** `buildQuery()` ตัด `undefined`/`null`/`""`; `requestJson()` ตั้ง `Content-Type: application/json` เมื่อมี body, จัดการ `204`, และเรียก `parseErrorResponse()` เมื่อ `!response.ok`
- **Error Handling:** อ่าน `json.error.code/message/details` เพื่อแสดงข้อความชัดเจนผ่าน `extractErrorMessage()` ใน `utils/format.ts`
- **Security Considerations:** ใช้ Relative path `/api/v1` ผ่าน Vite Proxy (Dev) หรือ Nginx Reverse Proxy (Docker) ไม่ Hardcode secrets
- **ตัวอย่างการทำงาน:** `apiClient.runPortScan(payload)` -> `POST /api/v1/assessments/port-scan` -> คืน `Assessment`
- **วิธีทดสอบ:** ถูก Spy/Mock ด้วย `vi.spyOn(apiClient, ...)` ใน Vitest ทั้ง 4 ไฟล์
- **คำถามทบทวน (Review Questions):** `requestJson()` จัดการ HTTP Status `204 No Content` อย่างไรเพื่อไม่ให้ `response.json()` พัง?

---

### 10.2 `frontend/src/context/ModeContext.tsx` & `frontend/src/components/layout/AppLayout.tsx`
- **หน้าที่ของไฟล์:** `ModeContext.tsx` เก็บ Global state ของ `demoMode` และ `health`; `AppLayout.tsx` สร้าง Responsive Navigation Shell (Sidebar 8 เมนู, Mobile Drawer, Top Header, Global Mode Badge)
- **Imports & Dependencies:** `createContext`, `useCallback`, `useContext`, `useEffect`, `useState` (`react`), `NavLink`, `Outlet`, `useLocation` (`react-router-dom`), `lucide-react` icons, `apiClient`
- **Class & Function:** `ModeProvider`, `useAppMode()`, `AppLayout`
- **Input/Output:** Input คือ `/api/v1/health` response และ Route URL; Output คือ Mode context และ Layout wrapper รอบ `<Outlet />`
- **อธิบาย Logic ทีละ Logical Block:** `ModeProvider` เรียก `refreshHealth()` ตอน mount; `AppLayout` ตรวจ `location.pathname` เพื่อ Highlight เมนูและแสดงชื่อหน้าบน Header พร้อม Badge `DEMO DATA MODE (RFC 5737)` (สี Cyan) หรือ `AUTHORIZED LAB MODE` (สี Amber)
- **Error Handling:** ถ้า `/health` ล้มเหลวชั่วคราว `ModeProvider` คง state เดิมไว้ไม่ทำ UI crash และ `useAppMode()` throw error ถ้าเรียกใช้นอก Provider
- **Security Considerations:** แสดง Mode Badge ชัดเจนทุกหน้าเพื่อลดความผิดพลาดของ Operator และใส่ `no-print` บน Sidebar/Header
- **ตัวอย่างการทำงาน:** เมื่อผู้ใช้เปลี่ยน `demo_mode` ใน Settings -> เรียก `setDemoModeOverride(false)` -> Badge บน Header เปลี่ยนเป็น `AUTHORIZED LAB MODE` ทันที
- **วิธีทดสอบ:** `overview.test.tsx` ตรวจ `data-testid="global-mode-badge"` ทั้ง 2 โหมด
- **คำถามทบทวน (Review Questions):** ทำไม `AppLayout` จึงใช้ `<Outlet />` ของ React Router?

---

### 10.3 `frontend/src/pages/OverviewPage.tsx`
- **หน้าที่ของไฟล์:** หน้า Dashboard หลัก แสดง 8 KPIs, 4 กราฟ Recharts, Recent Alerts พร้อมปุ่ม Acknowledge/Resolve, Device Snapshot และปุ่ม Run Monitoring Check
- **Imports & Dependencies:** `Charts.tsx`, `StateViews.tsx`, `StatusBadge.tsx`, `ToastProvider.tsx`, `ModeContext.tsx`, `apiClient`, `utils/format.ts`
- **Class & Function:** `OverviewPage()`, `loadData()`, `handleRunMonitoring()`, `handleAlertAction()`
- **Input/Output:** ดึงข้อมูลจาก 4 Endpoints (`getMonitoringSummary`, `getOverviewMetrics`, `listAlerts`, `listDevices`)
- **อธิบาย Logic ทีละ Logical Block:** ใช้ `Promise.all([...])` โหลดทั้ง 4 API พร้อมกัน -> ซิงก์ `setDemoModeOverride(summaryRes.demo_mode)` -> Render `LoadingState` / `ErrorState` / 8 KPIs + 4 Recharts + Lists
- **Error Handling:** แสดง `ErrorState` พร้อมปุ่ม Retry เมื่อโหลดหน้าไม่สำเร็จ และแสดง Toast error เมื่อกด Action ไม่สำเร็จ
- **Security Considerations:** ใช้ `formatMetricNumber()` แสดง `N/A` เมื่อค่าเป็น `null` เพื่อไม่หลอกตาผู้ใช้ด้วยเลข `0`
- **ตัวอย่างการทำงาน:** กด `Run Monitoring Check` -> `POST /api/v1/monitoring/run` -> แสดง Toast สรุปจำนวนเครื่องและ Alerts -> Reload ข้อมูล
- **วิธีทดสอบ:** `npx vitest run src/__tests__/overview.test.tsx`
- **คำถามทบทวน (Review Questions):** เหตุใด `OverviewPage` จึงแสดง `"N/A"` แทน `"0%"` เมื่อ `network_availability_pct` เป็น `null`?

---

### 10.4 `frontend/src/pages/AssessmentsPage.tsx`
- **หน้าที่ของไฟล์:** หน้าจัดการ Authorized Host Discovery, Port Assessment, Selective Device Import และ Security Findings Triage
- **Imports & Dependencies:** `Pagination.tsx`, `StateViews.tsx`, `StatusBadge.tsx`, `ToastProvider.tsx`, `ModeContext.tsx`, `apiClient`
- **Class & Function:** `AssessmentsPage()`, `handleSelectAssessment()`, `handleRunDiscovery()`, `handleRunPortScan()`, `handleImportSelected()`, `handleFindingStatusChange()`
- **Input/Output:** Form inputs (`discoveryCidr`, `scanTarget`, `scanProfile`, `customPortsText`, `scanTimeout`) และ Selected assessment/findings
- **อธิบาย Logic ทีละ Logical Block:** (1) แสดง Scope Safety Banner; (2) Discovery form -> Auto-select เฉพาะ Host ที่ `!h.already_in_inventory` เพื่อให้กด `Import Selected` ได้ทันที; (3) Port scan form (รองรับ `top_ports`, `common_web`, `custom`); (4) Assessment History + Detail + `limitations_note`; (5) Findings list พร้อม Filter และ Status triage dropdown
- **Error Handling:** ตรวจ Custom ports บน Client ก่อนส่ง และแสดง `formError` Banner + Toast เมื่อ Backend ตอบกลับ `403`/`422`/`429`/`504`
- **Security Considerations:** แสดงคำเตือน Non-offensive & `limitations_note` ของแต่ละ Run ชัดเจน ไม่แสดงผลลัพธ์เกินจริง
- **ตัวอย่างการทำงาน:** รัน Discovery `192.0.2.0/26` -> เลือก Host ใหม่ -> กด Import -> `POST /api/v1/assessments/{id}/import-devices`
- **วิธีทดสอบ:** ทดสอบผ่าน E2E/Manual browser flow และ Backend API tests (`test_assessments_and_findings.py`)
- **คำถามทบทวน (Review Questions):** ใน `AssessmentsPage.tsx` Checkbox ของ Host ที่อยู่ใน Inventory แล้ว (`already_in_inventory === true`) ถูกจัดการอย่างไร?

---

## 11. End-to-End Data Flow

### Flow A: On-Demand Monitoring Cycle (`OverviewPage` -> SQLite -> `AlertsPage`)
1. ผู้ใช้คลิก `Run Monitoring Check` บน `OverviewPage` -> `apiClient.runMonitoring({})` ส่ง `POST /api/v1/monitoring/run`
2. Vite Dev Proxy (`/api` -> `http://127.0.0.1:8000`) หรือ Nginx ส่งต่อไปยัง `monitoring.py::run_monitoring_now`
3. `monitoring_service.run_monitoring_cycle()` อ่าน `demo_mode` และ Thresholds -> ดึง Devices ที่ `is_monitored=True` -> ถ้า `!demo_mode` ตรวจ `ScopeGuard.authorize_target()` ทุกเครื่องก่อน
4. `MonitoringEngine.probe_target()` รัน `demo_probe` / `icmp_probe` / `tcp_probe` -> คืน `ProbeResult`
5. Service บันทึก `MonitoringResult`, อัปเดต `Device.status` (ยกเว้น `monitoring_failed`), และเรียก `alert_service.trigger_alert()` ซึ่งสร้างหรืออัปเดต `occurrence_count` ด้วย `dedup_key`
6. บันทึก `AuditLog("monitoring.run")` -> Commit DB -> คืน `MonitoringRunResponse` -> Frontend แสดง Toast และ Refresh KPIs/Charts

### Flow B: Authorized Port Scan -> Findings -> Alert -> Report
1. ผู้ใช้กรอก Target ใน `AssessmentsPage` -> `POST /api/v1/assessments/port-scan`
2. `assessment_service.run_port_scan()` เรียก `AssessmentEngine.run_assessment()`:
   - Validate ports & select engine (`demo` / `nmap` / `tcp_socket` fallback)
   - **`ScopeGuard.authorize_target()`** (ถ้าผิด Scope -> บันทึก `AuditLog(status="blocked")` -> คืน HTTP `403`)
   - `AssessmentRateLimiter.check_rate_limit()` (`429`) & `target_lock()` (`409`)
   - Execute scan ภายใน `timeout_seconds` (ถ้าเกิน -> บันทึก `Assessment(status="timed_out")` + `AuditLog(status="failed")` -> คืน HTTP `504`)
3. `mark_expected_observations()` + `classify_observations()` สร้าง `ClassifiedFinding`
4. Service บันทึก `Assessment`, `AssessmentResult`, `SecurityFinding`, ยิง Alert สำหรับ `critical`/`high`/`medium`, บันทึก `AuditLog("assessment.port_scan")`, Commit
5. `report_service.get_report_summary()` รวบรวมข้อมูลจากทั้ง `authorized_scopes`, `devices`, `monitoring_results`, `security_findings`, `alerts`, และ `assessments` เป็น Report 8 ส่วนแสดงบน `ReportsPage`

---

## 12. Automated Tests (`backend/tests/*`, `frontend/src/__tests__/*`, `tests/test_integration_fullstack.py`)

### Test Suites ทั้งหมดใน Repository

#### 1. Backend Unit & API Tests (`backend/tests/` — 34 test cases across 9 files)
- `conftest.py`: สร้าง SQLite ชั่วคราวต่อ Test (`tmp_path / "netguard_test.db"`), Monkeypatch `SessionLocal` & `engine`, Seed defaults, Reset `get_assessment_rate_limiter()`, และสร้าง `TestClient` ที่ปิด Background scheduler (`create_app(enable_scheduler=False)`)
- รายชื่อไฟล์ Test ทั้ง 9 ไฟล์:
  1. `test_health.py` (2 tests): `/api/v1/health` และ OpenAPI schema routes
  2. `test_devices.py` (4 tests): CRUD + search/filter/pagination + audit (`TC-01`), invalid IP `422` (`TC-02`), duplicate IP `409` (`TC-03`), `404`
  3. `test_scope_guard.py` (4 tests): Public/unallowlisted `403` + audit (`TC-04`), invalid CIDR `422` (`TC-05`), oversized CIDR `422` (`TC-06`), RFC 1918 vs RFC 5737 mode matching
  4. `test_monitoring_probes.py` (6 tests): Windows/POSIX ping parsers, packet loss & latency stats (`TC-10`), availability excluding `monitoring_failed`/`unknown` (`TC-11`), local loopback TCP probe, missing `ping` binary handling, demo scenarios & `MonitoringEngine` ScopeGuard
  5. `test_monitoring_api.py` (7 tests): Online/offline/monitoring_failed (`TC-07`..`TC-09`), high latency alert & deduplication (`TC-12`..`TC-13`), non-demo ScopeGuard + audit, jobs/results/CSV/metrics endpoints, `MonitoringScheduler` lifecycle & error isolation
  6. `test_assessments_and_findings.py` (6 tests): Demo discovery + selective import, out-of-scope `403` + audit, `504` timeout persistence (`TC-14`), risk rules + triage (`TC-15`), `429` rate limit, Nmap XML parser & local TCP fallback
  7. `test_alerts_and_reports.py` (2 tests): Unexpected service alert deduplication & lifecycle, 8-section report summary & CSV formula-safe exports (`TC-18`)
  8. `test_persistence.py` (1 test): SQLite persistence หลัง `engine.dispose()` (`TC-16`)
  9. `test_settings_and_audit.py` (2 tests): `422` standard error envelope (`TC-17`), settings `GET`/`PUT` & audit log filtering

#### 2. Frontend Component Tests (`frontend/src/__tests__/` — 5 test cases across 4 files + `testUtils.tsx`)
ใช้ `Vitest` + `@testing-library/react` + `@testing-library/user-event` + `jsdom` โดย Mock `apiClient` ด้วย `vi.spyOn(...)`:
1. `overview.test.tsx` (2 tests): แสดง `DEMO DATA MODE (RFC 5737)` & `N/A` เมื่อ Metrics เป็น `null`, และทดสอบคลิก `Run Monitoring Check` + Badge `AUTHORIZED LAB MODE`
2. `devices.test.tsx` (1 test): Modal validation (กัน IP `999.999.1.1`) + Create + Edit + Delete confirmation
3. `alerts.test.tsx` (1 test): แสดง `Occurrences: 3` badge (`occurrence_count`) และกด Acknowledge / Resolve
4. `reports.test.tsx` (1 test): Render ครบทั้ง 8 ส่วน, ลิงก์ Export CSV, และเรียก `window.print()`

#### 3. Full-Stack Live Integration Smoke Script (`tests/test_integration_fullstack.py`)
- ใช้ `httpx` ยิงทดสอบ End-to-End จริงกับเซิร์ฟเวอร์ที่รันอยู่ (`/api/v1/health`, `/devices`, `/monitoring/run`, `/assessments/port-scan`, `/reports/summary`)
- เมื่อรัน `pytest` ปกติโดยไม่ตั้ง Env `NETGUARD_LIVE_URL` จะ **Skip อย่างปลอดภัย** เพื่อไม่ให้ Break unit tests และสามารถรันแบบ CLI (`python tests/test_integration_fullstack.py --base-url http://127.0.0.1:5173`) ได้

#### คำสั่งรันทดสอบจริง
```powershell
# Backend (34 passed + 1 skipped full-stack when NETGUARD_LIVE_URL unset)
C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\.venv\Scripts\pytest.exe -v C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\backend\tests C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\tests\test_integration_fullstack.py

# Frontend Typecheck + Build + Vitest (5 tests)
cd C:\Users\thelo\.gemini\antigravity\scratch\NetGuard\frontend
npx tsc --noEmit
npm run build
npx vitest run
```

---

## 13. Docker & CI/CD Deployment

> **สถานะเครื่อง Local ปัจจุบัน (Important Ground-Truth Note):**  
> ไฟล์ Docker และ CI/CD ถูกสร้างและตรวจสอบ Syntax แล้วใน Phase 5 (`PyYAML` check ผ่าน), อย่างไรก็ตามบนเครื่อง Windows Local ปัจจุบัน **Docker Desktop ยังรอสิทธิ์ Admin UAC เพื่อติดตั้ง** (เช่นเดียวกับ Nmap binary) ดังนั้นการ Build/Run Container แบบ Live (`docker compose up`) บนเครื่องนี้จึงยัง **Pending Admin UAC Install**

### รายละเอียดไฟล์ Deployment & CI/CD จริงใน Repo
1. **`backend/Dockerfile`:**
   - Base `python:3.12-slim` + ติดตั้ง `iputils-ping` และ `nmap` (ลบ apt lists Cache เพื่อลดขนาด Image) + `chmod u+s` ให้ `ping`
   - สร้าง Non-root system user `netguard` และโฟลเดอร์ `/data`
   - Copy `requirements.txt` + `pip install` + Copy `app/` + `USER netguard` + `EXPOSE 8000`
   - `HEALTHCHECK` ยิง `http://127.0.0.1:8000/api/v1/health` ทุก 30s แล้วรัน `uvicorn app.main:app --host 0.0.0.0 --port 8000`
2. **`frontend/Dockerfile` & `frontend/nginx.conf`:**
   - Multi-stage build: `node:24-alpine` (`npm ci && npm run build`) -> `nginx:1.27-alpine` (`HEALTHCHECK` บน `http://127.0.0.1:80/`)
   - `nginx.conf` เสิร์ฟ SPA fallback (`try_files $uri $uri/ /index.html;`) และ Proxy `/api/` ไปยัง `http://backend:8000/api/`
3. **`docker-compose.yml`:**
   - 2 Services (`backend`, `frontend`) ผูก Port เฉพาะ `127.0.0.1` (`127.0.0.1:8000:8000`, `127.0.0.1:5173:80`)
   - ใช้ Named volume `netguard_data:/data` ร่วมกับ `DATABASE_URL=sqlite:////data/netguard.db`, `DEMO_MODE=true`
   - `frontend` ใช้ `depends_on: backend: condition: service_healthy`
4. **`.github/workflows/ci.yml`:**
   - Trigger on `push` & `pull_request` to `main` ด้วย 3 Jobs:
     - `backend-tests`: Python 3.12 + `pytest -v backend/tests`
     - `frontend-tests`: Node 24 + `npm ci` + `npx tsc --noEmit` + `npm run build` + `npx vitest run`
     - `docker-build-check`: `docker compose config --quiet`, `docker build -t netguard-backend ./backend`, `docker build -t netguard-frontend ./frontend`
5. **`scripts/start-dev.ps1`:**
   - PowerShell helper รัน Backend (`127.0.0.1:8000`) และ Frontend (`127.0.0.1:5173`) ภายใน Repo รองรับ `-BackendOnly`, `-FrontendOnly`, `-SeparateWindows`, `-DryRun`

#### คำถามทบทวน (Review Questions)
1. ทำไม `docker-compose.yml` จึง Bind port เป็น `127.0.0.1:8000:8000` แทน `8000:8000` และทำไม `backend/Dockerfile` จึงตั้ง `USER netguard`?
2. ใน `frontend/nginx.conf`, คำสั่ง `try_files $uri $uri/ /index.html;` จำเป็นต่อ React Router SPA อย่างไร?

---

## 14. Honest Self-Assessment Note

> [!IMPORTANT]
> **Honest Self-Assessment Note (คำเตือนสำหรับเจ้าของโปรเจกต์):**  
> การมีเอกสาร Walkthrough นี้อยู่ใน Repository **ไม่ได้หมายความว่าเจ้าของโปรเจกต์เชี่ยวชาญโค้ดชุดนี้แล้วโดยอัตโนมัติ**  
> สถานะความเข้าใจ (Project Owner Mastery) **ยังไม่ถือว่าสมบูรณ์ (NOT marked complete)** จนกว่าเจ้าของโปรเจกต์จะ:
> 1. อ่านและไล่เปิดไฟล์ซอร์สโค้ดจริงควบคู่กับเอกสารนี้ตั้งแต่ Section 4 ถึง Section 13 ด้วยตนเอง
> 2. **ตอบคำถามทบทวน (Review Questions)** ของทุก Section ได้ด้วยคำพูดของตนเองโดยไม่อ่านเฉลย
> 3. อธิบาย Flow การทำงาน, เหตุผลการออกแบบ (`ScopeGuard`, `monitoring_failed` vs `offline`, `dedup_key`), และข้อจำกัดของโปรเจกต์ได้อย่างซื่อสัตย์ต่อหน้าผู้สัมภาษณ์หรือ Mentor
