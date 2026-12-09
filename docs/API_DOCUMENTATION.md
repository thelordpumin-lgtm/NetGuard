# NetGuard — REST API Documentation (`/api/v1`)

> **Base URL:** `/api/v1`  
> **Content-Type:** `application/json`  
> **Specification Version:** 0.1.0 (Phase 1 Contract Baseline)  
> **Honest Implementation Note:** เอกสารนี้ระบุสัญญา API ทั้งหมด 10 กลุ่มทรัพยากรสำหรับ NetGuard MVP ณ Phase 1 มีการ implement และทดสอบด้วย `pytest` แล้ว 5 กลุ่ม (`/health`, `/devices`, `/settings`, `/settings/scopes`, `/audit-logs`) ส่วน Monitoring/Metrics/Assessments/Findings/Alerts/Reports เป็น **Planned (Phase 2–3)** (ดูคอลัมน์ **Status** ของแต่ละกลุ่ม)

---

## 1. Standard Error Envelope & Status Codes

ทุก Error response จาก FastAPI exception handlers (`backend/app/core/exceptions.py`) ใช้รูปแบบ JSON เดียวกันเสมอ และ **ไม่เปิดเผย Stack Trace** ออกทาง API:

```json
{
  "error": {
    "code": "SCOPE_NOT_AUTHORIZED",
    "message": "Target is outside authorized network scope.",
    "details": []
  }
}
```

### Standard HTTP Status Codes & Domain Error Codes

| HTTP Status | Domain `code` | Meaning |
| :--- | :--- | :--- |
| `200 OK` | — | อ่าน อัปเดต หรือดำเนินการสำเร็จ |
| `201 Created` | — | สร้าง Resource ใหม่สำเร็จ |
| `204 No Content` | — | ลบ Resource สำเร็จ |
| `403 Forbidden` | `SCOPE_NOT_AUTHORIZED`, `SCOPE_IPV6_BLOCKED`, `SCOPE_BLOCKED_RANGE`, `SCOPE_DEMO_RANGE_REQUIRED`, `SCOPE_PRIVATE_RANGE_REQUIRED`, `TARGET_NOT_IN_ALLOWLIST` | ถูกปฏิเสธโดย `ScopeGuard` (เช่น Public IP หรือ Target ไม่อยู่ใน Allowlist) |
| `404 Not Found` | `NOT_FOUND` | ไม่พบ Resource ตาม ID ที่ระบุ |
| `409 Conflict` | `CONFLICT` | ข้อมูลซ้ำซ้อน (เช่น `ip_address` หรือ `scope.name` ซ้ำ) หรือ State transition ไม่ถูกต้อง |
| `422 Unprocessable Entity` | `VALIDATION_ERROR`, `REQUEST_VALIDATION_ERROR`, `INVALID_TARGET_SYNTAX`, `SCOPE_CIDR_TOO_LARGE`, `INVALID_MAX_HOSTS`, `TARGET_TOO_LARGE`, `TARGET_EXCEEDS_SCOPE_MAX_HOSTS` | รูปแบบ Input ผิด หรือเกินขอบเขตความปลอดภัย (CIDR กว้างกว่า `/24` หรือเกิน `max_hosts`) |
| `429 Too Many Requests` | `RATE_LIMIT_EXCEEDED` | เรียกใช้งานเกิน Rate limit |
| `500 Internal Server Error` | `INTERNAL_SERVER_ERROR` | ข้อผิดพลาดภายในเซิร์ฟเวอร์ (Safe message, logged server-side) |
| `504 Gateway Timeout` | `ASSESSMENT_TIMEOUT` | การประเมินความปลอดภัยเกินเวลา `ASSESSMENT_TIMEOUT_SECONDS` |

---

## 2. Endpoint Groups Overview (10 Resource Groups)

| # | Resource Group | Base Path | Target Phase | Current Status |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Health & Runtime Capabilities | `/api/v1/health` | Phase 1 | Implemented (Phase 1, Tested) |
| 2 | Devices Inventory | `/api/v1/devices` | Phase 1 | Implemented (Phase 1, Tested) |
| 3 | Monitoring Jobs & Probes | `/api/v1/monitoring` | Phase 2 | Planned (Phase 2) |
| 4 | Time-Series & KPI Metrics | `/api/v1/metrics` | Phase 2 | Planned (Phase 2) |
| 5 | Authorized Scopes & Assessments | `/api/v1/settings/scopes`, `/api/v1/assessments` | Phase 1 / Phase 3 | Scopes: Implemented (Phase 1, Tested) · Assessments: Planned (Phase 3) |
| 6 | Security Findings | `/api/v1/findings` | Phase 3 | Planned (Phase 3) |
| 7 | Alerts | `/api/v1/alerts` | Phase 2–3 | Planned (Phase 2–3) |
| 8 | Operational & Security Reports | `/api/v1/reports` | Phase 3 | Planned (Phase 3) |
| 9 | System Settings | `/api/v1/settings` | Phase 1 | Implemented (Phase 1, Tested) |
| 10 | Audit Logs | `/api/v1/audit-logs` | Phase 1 | Implemented (Phase 1, Tested) |

> **ScopeGuard Server-Side Note:** ทุก Endpoint ที่สร้าง/แก้ไข `authorized_scopes` หรือสั่งรัน `assessments` จะเรียก `ScopeGuard.validate_scope_definition()` และ `ScopeGuard.authorize_target()` ฝั่ง Server ก่อนดำเนินการใดๆ เสมอ

---

## 3. Detailed `/api/v1` Specification

### 3.1 `/health` — Health & Runtime Capabilities *(Phase 1 Target)*

| Method | Path | Description | Status Codes |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/health` | ตรวจสอบสถานะ FastAPI, การเชื่อมต่อ DB (`SELECT 1`), `demo_mode`, และ `nmap_available` / `nmap_path` (`detect_nmap_path()`) | `200`, `500` |

**Response (`200 OK`, wrapped in `ApiResponse`):**
```json
{
  "data": {
    "status": "ok",
    "database": "connected",
    "demo_mode": true,
    "nmap_available": false,
    "nmap_path": null,
    "version": "0.1.0",
    "environment": "development"
  }
}
```

---

### 3.2 `/devices` — Device Inventory *(Phase 1 Target)*

| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/devices` | แสดงรายการอุปกรณ์ทั้งหมดแบบแบ่งหน้า (`PaginatedResponse`) | Query: `q?` (name/ip/hostname/description), `device_type?`, `status?`, `page` (default `1`), `per_page` | `200`, `422` |
| `POST` | `/api/v1/devices` | เพิ่มอุปกรณ์ใหม่เข้า Inventory (`Location` header set) | Body: `name`, `ip_address` (strict IP validation), `hostname?`, `device_type`, `environment?`, `os_guess?`, `vendor?`, `location?`, `description?`, `is_demo?` | `201`, `409`, `422` |
| `GET` | `/api/v1/devices/{device_id}` | ดูรายละเอียดอุปกรณ์รายตัว | Path: `device_id: int` | `200`, `404` |
| `PATCH` | `/api/v1/devices/{device_id}` | แก้ไขข้อมูลอุปกรณ์ | Body: partial fields (`name`, `hostname`, `device_type`, `os_guess`, `location`, `status`, `description`) | `200`, `404`, `409`, `422` |
| `DELETE` | `/api/v1/devices/{device_id}` | ลบอุปกรณ์ (Cascade jobs, probe results, findings & alerts) | Path: `device_id: int` | `204`, `404` |

---

### 3.3 `/monitoring` — Monitoring Jobs & Execution *(Planned Phase 2)*

| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/monitoring/jobs` | แสดงรายการ Monitoring Jobs | Query: `device_id?`, `is_active?`, `probe_method?`, `limit`, `offset` | `200`, `422` |
| `POST` | `/api/v1/monitoring/jobs` | สร้าง Monitoring Job ใหม่ | Body: `device_id?`, `name`, `target`, `probe_method` (`icmp`\|`tcp`\|`demo`), `probe_port?`, `interval_seconds` (`5..86400`), `timeout_seconds` (`1..60`), `latency_threshold_ms`, `packet_loss_threshold_pct`, `is_active` | `201`, `404`, `422` |
| `PATCH` | `/api/v1/monitoring/jobs/{job_id}` | เปิด/ปิด หรือปรับ Interval/Timeout ของ Job | Body: partial job fields | `200`, `404`, `422` |
| `DELETE` | `/api/v1/monitoring/jobs/{job_id}` | ลบ Monitoring Job | Path: `job_id: int` | `204`, `404` |
| `POST` | `/api/v1/monitoring/jobs/{job_id}/run` | สั่ง Probe ทันที (On-demand) และบันทึกผล + ตรวจ Threshold Alert | Path: `job_id: int` | `200`, `404`, `500` |
| `GET` | `/api/v1/monitoring/results` | ดูประวัติผล Probe | Query: `device_id?`, `job_id?`, `status?`, `limit`, `offset` | `200`, `422` |

---

### 3.4 `/metrics` — Aggregated Metrics & Time-Series *(Planned Phase 2)*

| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/metrics/overview` | สรุป KPI ภาพรวม (Total/Up/Down/Degraded devices, Avg Latency, Open Alerts, Open Findings) | Query: `window_hours` (default `24`) | `200`, `422` |
| `GET` | `/api/v1/metrics/devices/{device_id}` | Time-series Latency & Packet Loss รายอุปกรณ์ | Path: `device_id: int`; Query: `window_hours` (default `24`), `limit` | `200`, `404`, `422` |

---

### 3.5 `/settings/scopes` & `/assessments` — Authorized Scopes & Security Assessments *(Scopes: Phase 1 Target · Assessments: Planned Phase 3)*

> **Server-side ScopeGuard Enforcement:** ทุกการสร้าง/แก้ไข Scope และทุกการสั่ง Assessment จะถูกตรวจสอบด้วย `ScopeGuard` ฝั่ง Server เสมอ ไม่ว่าจะส่งจาก UI หรือ API โดยตรง และจะบันทึก Audit Log ทั้งกรณีสำเร็จและกรณีถูกปฏิเสธ (`403` / `422`)

#### Authorized Scopes (`/api/v1/settings/scopes`) *(Phase 1 Target)*
| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/settings/scopes` | แสดงรายการ Authorized Scopes | Query: `is_active?`, `is_demo_scope?`, `page`, `per_page` | `200` |
| `POST` | `/api/v1/settings/scopes` | สร้าง Allowlist Scope (`ScopeGuard.validate_scope_definition`) + `Location` header | Body: `name`, `cidr`, `description?`, `owner?`, `max_hosts` (`1..254`), `expected_services` (`list[str]`), `is_active`, `is_demo_scope` | `201`, `403`, `409`, `422` |
| `PATCH` | `/api/v1/settings/scopes/{scope_id}` | แก้ไข Scope (Validate CIDR/max_hosts ใหม่ทุกครั้ง) | Body: partial scope fields | `200`, `403`, `404`, `409`, `422` |
| `DELETE` | `/api/v1/settings/scopes/{scope_id}` | ลบ Scope | Path: `scope_id: int` | `204`, `404` |

#### Assessments (`/api/v1/assessments`)
| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/assessments` | ประวัติการประเมินความปลอดภัย | Query: `status?`, `engine?`, `limit`, `offset` | `200`, `422` |
| `POST` | `/api/v1/assessments` | สั่งประเมินเป้าหมาย (`ScopeGuard.authorize_target` ก่อนรัน) | Body: `target_spec` (IP or CIDR), `engine` (`demo`\|`tcp_socket`\|`nmap`), `ports?` (`list[int]`) | `201`, `403`, `422`, `504` |
| `GET` | `/api/v1/assessments/{assessment_id}` | ดูรายละเอียดการประเมิน พร้อม `assessment_results` และ Findings summary | Path: `assessment_id: int` | `200`, `404` |

---

### 3.6 `/findings` — Security Findings & Exposure Triage *(Planned Phase 3)*

| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/findings` | ค้นหาและกรอง Findings | Query: `severity?`, `status?`, `assessment_id?`, `device_id?`, `limit`, `offset` | `200`, `422` |
| `GET` | `/api/v1/findings/{finding_id}` | ดูรายละเอียด Finding และ Remediation | Path: `finding_id: int` | `200`, `404` |
| `PATCH` | `/api/v1/findings/{finding_id}` | อัปเดตสถานะ (`open` \| `acknowledged` \| `resolved` \| `false_positive`) | Body: `status` | `200`, `404`, `422` |

---

### 3.7 `/alerts` — Alerting & Incident Lifecycle *(Planned Phase 2–3)*

| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/alerts` | แสดงรายการ Alerts | Query: `status?` (`active`\|`acknowledged`\|`resolved`), `severity?`, `alert_type?`, `limit`, `offset` | `200`, `422` |
| `POST` | `/api/v1/alerts/{alert_id}/acknowledge` | รับทราบ Alert (`active` -> `acknowledged`) พร้อมบันทึก `audit_logs` | Path: `alert_id: int` | `200`, `404`, `409` |
| `POST` | `/api/v1/alerts/{alert_id}/resolve` | ปิด Alert (`active`/`acknowledged` -> `resolved`) พร้อมบันทึก `audit_logs` | Path: `alert_id: int` | `200`, `404`, `409` |

---

### 3.8 `/reports` — Operational & Security Reporting *(Planned Phase 3)*

| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/reports/summary` | ดึงรายงานสรุปรูปแบบ JSON (Monitoring Health + Assessment Summary + Findings Breakdown + Limitations) | Query: `assessment_id?`, `window_hours?` | `200`, `404` |
| `GET` | `/api/v1/reports/export` | ส่งออกรายงานเป็นไฟล์ Markdown หรือ HTML | Query: `format` (`markdown`\|`html`), `assessment_id?` | `200`, `422` |

---

### 3.9 `/settings` — System Settings *(Phase 1 Target)*

| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/settings` | อ่านค่า Configuration ปัจจุบันทั้งหมดแบบ Typed (`SettingsRead`) | — | `200` |
| `PUT` | `/api/v1/settings` | อัปเดตค่า Configuration (`monitoring_interval_seconds`, `latency_threshold_ms`, `packet_loss_threshold_pct`, `demo_mode`, `report_title`, `report_include_limitations`) พร้อมบันทึก `audit_logs` | Body: typed `SettingsUpdate` | `200`, `422` |

---

### 3.10 `/audit-logs` — Immutable Audit Trail *(Phase 1 Target)*

| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/audit-logs` | ตรวจสอบประวัติ Action สำคัญในระบบ (เรียงล่าสุดก่อน, `PaginatedResponse`) | Query: `action?`, `resource_type?`, `outcome?` (`success`\|`blocked`\|`rejected`\|`failed`), `page`, `per_page` | `200`, `422` |
