# NetGuard — REST API Documentation (`/api/v1`)

> **Base URL:** `/api/v1`  
> **Content-Type:** `application/json` (and `text/csv; charset=utf-8` for CSV exports)  
> **Specification Version:** 0.1.0 (Phases 1–3 Implemented)  
> **Implementation Status:** Endpoints ทั้งหมด 10 กลุ่มทรัพยากรใน `backend/app/api/v1/` ถูก implement, mount ผ่าน `api_v1_router`, และทดสอบอัตโนมัติผ่าน `pytest` (`34 passed, 0 failed`) แล้ว

---

## 1. Standard Response & Error Envelopes

### Success Envelopes
- **Single item (`ApiResponse[T]`):** `{"data": { ... }}`
- **Paginated list (`PaginatedResponse[T]`):** `{"data": [ ... ], "meta": {"total": 0, "page": 1, "per_page": 20, "total_pages": 1}}`

### Standard Error Envelope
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
| `201 Created` | — | สร้างหรือรัน Resource ใหม่สำเร็จ (`Location` header set เมื่อสร้าง entity ใหม่) |
| `204 No Content` | — | ลบ Resource สำเร็จ |
| `403 Forbidden` | `SCOPE_NOT_AUTHORIZED`, `SCOPE_IPV6_BLOCKED`, `SCOPE_BLOCKED_RANGE`, `SCOPE_DEMO_RANGE_REQUIRED`, `SCOPE_PRIVATE_RANGE_REQUIRED`, `TARGET_NOT_IN_ALLOWLIST` | ถูกปฏิเสธโดย `ScopeGuard` (Public IP หรือ Target ไม่อยู่ใน Allowlist) |
| `404 Not Found` | `NOT_FOUND` | ไม่พบ Resource ตาม ID ที่ระบุ |
| `409 Conflict` | `CONFLICT` | ข้อมูลซ้ำซ้อน (เช่น `ip_address` หรือ `scope.name`/`cidr` ซ้ำ) หรือ State transition ไม่ถูกต้อง |
| `422 Unprocessable Entity` | `VALIDATION_ERROR`, `REQUEST_VALIDATION_ERROR`, `INVALID_TARGET_SYNTAX`, `SCOPE_CIDR_TOO_LARGE`, `INVALID_MAX_HOSTS`, `TARGET_TOO_LARGE`, `TARGET_EXCEEDS_SCOPE_MAX_HOSTS` | รูปแบบ Input ผิด หรือเกินขอบเขตความปลอดภัย (CIDR กว้างกว่า `/24` หรือเกิน `max_hosts`) |
| `429 Too Many Requests` | `RATE_LIMIT_EXCEEDED` | เรียกใช้ Assessment เกิน `AssessmentRateLimiter` หรือมี Assessment บน Target เดียวกันกำลังทำงานอยู่ |
| `500 Internal Server Error` | `INTERNAL_SERVER_ERROR` | ข้อผิดพลาดภายในเซิร์ฟเวอร์ (Safe message, logged server-side) |
| `504 Gateway Timeout` | `ASSESSMENT_TIMEOUT` | การประเมินความปลอดภัยเกินเวลา `timeout_seconds` / `ASSESSMENT_TIMEOUT_SECONDS` |

---

## 2. Endpoint Groups Overview (All 10 Resource Groups Implemented)

| # | Resource Group | Base Path | Phase | Status |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Health & Runtime Capabilities | `/api/v1/health` | Phase 1–2 | Implemented & Tested |
| 2 | Devices Inventory | `/api/v1/devices` | Phase 1–2 | Implemented & Tested |
| 3 | Monitoring Jobs, Execution & Results | `/api/v1/monitoring` | Phase 2 | Implemented & Tested |
| 4 | Time-Series & KPI Metrics | `/api/v1/metrics` | Phase 2 | Implemented & Tested |
| 5 | Authorized Scopes & Security Assessments | `/api/v1/settings/scopes`, `/api/v1/assessments` | Phase 1–3 | Implemented & Tested |
| 6 | Security Findings | `/api/v1/findings` | Phase 3 | Implemented & Tested |
| 7 | Alerts (Deduplicated) | `/api/v1/alerts` | Phase 2–3 | Implemented & Tested |
| 8 | Operational & Security Reports | `/api/v1/reports` | Phase 3 | Implemented & Tested |
| 9 | System Settings | `/api/v1/settings` | Phase 1 | Implemented & Tested |
| 10 | Audit Logs | `/api/v1/audit-logs` | Phase 1–3 | Implemented & Tested |

> **ScopeGuard Server-Side Note:** ทุก Endpoint ที่สร้าง/แก้ไข `authorized_scopes`, รัน Monitoring บน real targets (`demo_mode=false`), หรือสั่งรัน `assessments/discovery` และ `assessments/port-scan` จะเรียก `ScopeGuard` ฝั่ง Server ก่อนดำเนินการใดๆ และบันทึก Audit Log ทั้งกรณีสำเร็จและถูกปฏิเสธ (`403` / `422`)

---

## 3. Detailed `/api/v1` Specification

### 3.1 `/health` — Health & Runtime Capabilities

| Method | Path | Description | Status Codes |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/health` | ตรวจสอบสถานะ FastAPI, DB (`SELECT 1`), `demo_mode`, `nmap_available`/`nmap_path`, `scheduler_running`, `version`, `environment` | `200`, `500` |

**Response (`200 OK`, `ApiResponse[HealthRead]`):**
```json
{
  "data": {
    "status": "ok",
    "database": "connected",
    "demo_mode": true,
    "nmap_available": false,
    "nmap_path": null,
    "scheduler_running": true,
    "version": "0.1.0",
    "environment": "development"
  }
}
```

---

### 3.2 `/devices` — Device Inventory

| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/devices` | แสดงรายการอุปกรณ์แบบแบ่งหน้า (`PaginatedResponse`) | Query: `q?`, `device_type?`, `status?`, `page` (`1`), `per_page` (`20`) | `200`, `422` |
| `POST` | `/api/v1/devices` | เพิ่มอุปกรณ์ใหม่ (`Location` header set) | Body: `name`, `ip_address`, `mac_address?` (normalized `AA:BB:CC:DD:EE:FF`), `hostname?`, `device_type`, `environment?`, `os_guess?`, `vendor?`, `location?`, `description?`, `tags?`, `is_monitored?`, `is_demo?` | `201`, `409`, `422` |
| `GET` | `/api/v1/devices/{device_id}` | ดูรายละเอียดอุปกรณ์รายตัว | Path: `device_id: int` | `200`, `404` |
| `PATCH` | `/api/v1/devices/{device_id}` | แก้ไขข้อมูลอุปกรณ์ | Body: partial fields | `200`, `404`, `409`, `422` |
| `DELETE` | `/api/v1/devices/{device_id}` | ลบอุปกรณ์ (Cascade jobs, probe results, findings, alerts) | Path: `device_id: int` | `204`, `404` |

---

### 3.3 `/monitoring` — Monitoring Summary, Jobs, Execution & Results

| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/monitoring/summary` | สรุป KPI ปัจจุบัน (`total/online/degraded/offline/unknown_devices`, `average_latency_ms`, `average_packet_loss_pct`, `network_availability_pct`, `active_alerts_count`, `open_findings_count`, `demo_mode`, `last_updated_at`) | — | `200` |
| `POST` | `/api/v1/monitoring/run` | สั่ง Probe ทันที (Scope-checked เมื่อ `demo_mode=false`) และสร้าง Deduplicated Alerts เมื่อเกิน Threshold | Body (optional): `{ device_ids?, probe_method?, probe_port?, job_id?, scenario_overrides? }` | `200`, `403`, `404`, `422` |
| `GET` | `/api/v1/monitoring/jobs` | แสดงรายการ Monitoring Jobs | Query: `device_id?`, `is_active?`, `probe_method?`, `page`, `per_page` | `200`, `422` |
| `POST` | `/api/v1/monitoring/jobs` | สร้าง Monitoring Job (`Location` header set) | Body: `name`, `target`, `device_id?`, `probe_method` (`icmp`\|`tcp`\|`demo`), `probe_port?`, `interval_seconds` (`5..86400`), `timeout_seconds` (`1..60`), `latency_threshold_ms`, `packet_loss_threshold_pct`, `is_active`, `is_demo` | `201`, `404`, `422` |
| `PATCH` | `/api/v1/monitoring/jobs/{job_id}` | แก้ไข Monitoring Job | Body: partial job fields | `200`, `404`, `422` |
| `DELETE` | `/api/v1/monitoring/jobs/{job_id}` | ลบ Monitoring Job | Path: `job_id: int` | `204`, `404` |
| `GET` | `/api/v1/monitoring/results` | ประวัติผล Probe เรียงล่าสุดก่อน | Query: `device_id?`, `status?` (`online`\|`degraded`\|`offline`\|`monitoring_failed`\|`unknown`), `start_time?`, `end_time?`, `page`, `per_page` | `200`, `422` |
| `GET` | `/api/v1/monitoring/results/export.csv` | ส่งออกผล Probe เป็น CSV (`netguard-monitoring-results.csv`) พร้อม Formula-injection neutralization | Query: `device_id?`, `status?`, `start_time?`, `end_time?` | `200`, `422` |

---

### 3.4 `/metrics` — Aggregated Metrics & Time-Series

| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/metrics/overview` | Availability % (ไม่นับ `monitoring_failed`/`unknown`), Avg/Min/Max Latency, Packet Loss และ Time-series | Query: `start_time?`, `end_time?`, `limit` (`1..1000`, default `100`) | `200`, `422` |
| `GET` | `/api/v1/metrics/devices/{device_id}` | Time-series และสถิติรายอุปกรณ์ (`None` เมื่อไม่มี Observable samples) | Path: `device_id: int`; Query: `start_time?`, `end_time?`, `limit` | `200`, `404`, `422` |

---

### 3.5 `/settings/scopes` & `/assessments` — Authorized Scopes & Security Assessments

#### Authorized Scopes (`/api/v1/settings/scopes`)
| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/settings/scopes` | แสดงรายการ Authorized Scopes | Query: `is_active?`, `is_demo_scope?`, `page`, `per_page` | `200` |
| `POST` | `/api/v1/settings/scopes` | สร้าง Allowlist Scope (`ScopeGuard.validate_scope_definition`) + `Location` header | Body: `name`, `cidr`, `description?`, `owner?`, `max_hosts` (`1..254`), `expected_services` (`list[str]`), `is_active`, `is_demo_scope` | `201`, `403`, `409`, `422` |
| `PATCH` | `/api/v1/settings/scopes/{scope_id}` | แก้ไข Scope (Validate CIDR/max_hosts ใหม่ทุกครั้ง) | Body: partial scope fields | `200`, `403`, `404`, `409`, `422` |
| `DELETE` | `/api/v1/settings/scopes/{scope_id}` | ลบ Scope | Path: `scope_id: int` | `204`, `404` |

#### Security Assessments (`/api/v1/assessments`)
| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/assessments/discovery` | สั่งค้นหา Host ภายใน CIDR ที่ได้รับอนุญาต (`ScopeGuard.authorize_target` + Rate Limiter + `Location` header) | Body: `{ target_cidr, timeout_seconds? }` | `201`, `403`, `422`, `429`, `504` |
| `POST` | `/api/v1/assessments/port-scan` | สั่งตรวจสอบพอร์ตแบบ Non-offensive (`demo` / `nmap` / `tcp_socket`), วิเคราะห์ Risk Rules และสร้าง Findings/Alerts | Body: `{ target_spec, device_id?, profile? ("top_ports"|"common_web"|"custom"), ports?, timeout_seconds? }` | `201`, `403`, `422`, `429`, `504` |
| `GET` | `/api/v1/assessments` | ประวัติงาน Assessment แบบแบ่งหน้า | Query: `status?`, `engine?` (`demo`\|`nmap`\|`tcp_socket`), `profile?`, `page`, `per_page` | `200`, `422` |
| `GET` | `/api/v1/assessments/{assessment_id}` | ดูรายละเอียด Assessment พร้อม `discovered_hosts`, `results` (Port Observations), และ `findings` | Path: `assessment_id: int` | `200`, `404` |
| `POST` | `/api/v1/assessments/{assessment_id}/import-devices` | นำเข้า Host ที่เลือกจากผล Discovery เข้าสู่ Device Inventory | Body: `{ hosts: [{ ip_address, name?, hostname?, mac_address?, device_type? }] }` | `201`, `404`, `422` |

---

### 3.6 `/findings` — Security Findings & Exposure Triage

| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/findings` | ค้นหาและกรอง Findings | Query: `severity?` (`critical`\|`high`\|`medium`\|`low`\|`informational`), `status?` (`open`\|`acknowledged`\|`resolved`\|`false_positive`), `assessment_id?`, `device_id?`, `category?`, `page`, `per_page` | `200`, `422` |
| `GET` | `/api/v1/findings/{finding_id}` | ดูรายละเอียด Finding (`evidence`, `classification_reason`, `remediation`, `risk_note`) | Path: `finding_id: int` | `200`, `404` |
| `PATCH` | `/api/v1/findings/{finding_id}` | อัปเดตสถานะและ `risk_note` พร้อมบันทึก `audit_logs` | Body: `{ status, risk_note? }` | `200`, `404`, `422` |

---

### 3.7 `/alerts` — Deduplicated Alerting & Lifecycle

| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/alerts` | แสดงรายการ Alerts พร้อม `occurrence_count` | Query: `status?` (`new`\|`acknowledged`\|`resolved`), `alert_type?`, `severity?`, `device_id?`, `page`, `per_page` | `200`, `422` |
| `PATCH` | `/api/v1/alerts/{alert_id}/acknowledge` | รับทราบ Alert (`new` -> `acknowledged`) พร้อมบันทึก `audit_logs` | Path: `alert_id: int` | `200`, `404`, `409` |
| `PATCH` | `/api/v1/alerts/{alert_id}/resolve` | ปิด Alert (`new`/`acknowledged` -> `resolved`) พร้อมบันทึก `audit_logs` | Path: `alert_id: int` | `200`, `404`, `409` |

---

### 3.8 `/reports` — Operational & Security Reporting

| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/reports/summary` | ดึงรายงานสรุป 8 หัวข้อจากข้อมูลจริง (`title`, `generated_at`, `demo_mode`, `monitoring_period`, `authorized_scopes`, `device_inventory_summary`, `availability_summary`, `performance_metrics`, `security_findings_summary`, `findings`, `active_alerts_summary`, `recommended_improvements`, `limitations`) | Query: `assessment_id?`, `window_hours?`, `start_time?`, `end_time?` | `200`, `404`, `422` |
| `GET` | `/api/v1/reports/export/csv` | ส่งออกไฟล์ CSV แบบ Formula-safe | Query: `report_type?` / `section?` (`summary`\|`monitoring`\|`devices`\|`findings`), `assessment_id?`, `window_hours?`, `start_time?`, `end_time?` | `200`, `422` |

---

### 3.9 `/settings` — System Settings

| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/settings` | อ่านค่า Configuration ปัจจุบันทั้งหมดแบบ Typed (`SettingsRead`) | — | `200` |
| `PUT` | `/api/v1/settings` | อัปเดตค่า Configuration (`monitoring_interval_seconds`, `latency_threshold_ms`, `packet_loss_threshold_pct`, `demo_mode`, `report_title`, `report_include_limitations`) พร้อมบันทึก `audit_logs` | Body: typed `SettingsUpdate` | `200`, `422` |

---

### 3.10 `/audit-logs` — Immutable Audit Trail

| Method | Path | Description | Query / Body Schema | Status Codes |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/audit-logs` | ตรวจสอบประวัติ Action สำคัญในระบบ (เรียงล่าสุดก่อน, `PaginatedResponse`) | Query: `action?`, `resource_type?`, `outcome?` (`success`\|`blocked`\|`rejected`\|`failed`), `page`, `per_page` | `200`, `422` |
