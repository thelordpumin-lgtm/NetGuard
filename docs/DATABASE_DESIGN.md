# NetGuard — Database Design (การออกแบบฐานข้อมูล)

> **ORM:** SQLAlchemy 2.x (`DeclarativeBase`)  
> **Default Engine:** SQLite (`sqlite:///./netguard.db`) with `PRAGMA foreign_keys=ON` and `PRAGMA journal_mode=WAL`  
> **Target Portability:** PostgreSQL 15+

---

## 1. Entity-Relationship Diagram (10 Core Tables)

```mermaid
erDiagram
    devices ||--o{ monitoring_jobs : "has jobs"
    devices ||--o{ monitoring_results : "records results"
    devices ||--o{ assessment_results : "assessed in"
    devices ||--o{ security_findings : "has findings"
    devices ||--o{ alerts : "triggers alerts"
    monitoring_jobs ||--o{ monitoring_results : "produces"
    authorized_scopes ||--o{ assessments : "authorizes"
    assessments ||--o{ assessment_results : "contains"
    assessments ||--o{ security_findings : "generates"
    assessments ||--o{ alerts : "raises alerts"

    devices {
        int id PK
        string name
        string ip_address UK
        string hostname
        string mac_address
        string device_type
        string environment
        string os_guess
        string vendor
        string location
        text description
        text tags_json
        string status
        boolean is_monitored
        boolean is_demo
        datetime last_seen_at
        float last_latency_ms
        float last_packet_loss_pct
        datetime created_at
        datetime updated_at
    }

    monitoring_jobs {
        int id PK
        string name
        int device_id FK
        string target
        string probe_method
        int probe_port
        int interval_seconds
        int timeout_seconds
        float latency_threshold_ms
        float packet_loss_threshold_pct
        boolean is_active
        boolean is_demo
        string last_status
        text last_error
        datetime last_run_at
        datetime next_run_at
        datetime created_at
        datetime updated_at
    }

    monitoring_results {
        int id PK
        int device_id FK
        int job_id FK
        string status
        string probe_method
        float latency_ms
        float min_latency_ms
        float max_latency_ms
        float jitter_ms
        float packet_loss_pct
        int packets_sent
        int packets_received
        text error_message
        boolean is_demo
        datetime checked_at
    }

    authorized_scopes {
        int id PK
        string name UK
        string cidr UK
        text description
        string owner
        int max_hosts
        text expected_services_json
        boolean is_active
        boolean is_demo_scope
        datetime created_at
        datetime updated_at
    }

    assessments {
        int id PK
        int scope_id FK
        string target_spec
        string profile
        string engine
        string status
        boolean is_demo
        int hosts_total
        int hosts_scanned
        int open_ports_count
        int findings_count
        text summary_json
        text limitations_note
        text error_message
        datetime started_at
        datetime completed_at
        datetime created_at
    }

    assessment_results {
        int id PK
        int assessment_id FK
        int device_id FK
        string host_ip
        int port
        string protocol
        string state
        string service_name
        string service_version
        text banner
        boolean is_expected
        datetime discovered_at
    }

    security_findings {
        int id PK
        int assessment_id FK
        int device_id FK
        string host_ip
        int port
        string protocol
        string service_name
        string rule_id
        string title
        string category
        string severity
        string status
        text evidence
        text remediation
        text risk_note
        text classification_reason
        boolean is_demo
        datetime detected_at
        datetime resolved_at
        datetime updated_at
    }

    alerts {
        int id PK
        int device_id FK
        int assessment_id FK
        string alert_type
        string dedup_key
        string severity
        string status
        string title
        text message
        float metric_value
        float threshold_value
        int occurrence_count
        datetime first_triggered_at
        datetime last_triggered_at
        boolean is_demo
        string acknowledged_by
        datetime acknowledged_at
        datetime resolved_at
        datetime created_at
    }

    settings {
        int id PK
        string key UK
        text value
        string value_type
        text description
        datetime updated_at
    }

    audit_logs {
        int id PK
        string actor
        string action
        string resource_type
        string resource_id
        string status
        text details_json
        datetime created_at
    }
```

---

## 2. Table Specifications, Constraints & Indexes

ทุกโมเดลใน `backend/app/models/` สืบทอดจาก SQLAlchemy 2.x `Base(DeclarativeBase)` และใช้ UTC `DateTime(timezone=True)` (`utc_now`) สำหรับทุก Timestamp:

### 2.1 `devices` (`app/models/device.py`)
- **Purpose:** จัดเก็บ Inventory ของอุปกรณ์เครือข่ายและ Lab Hosts (รวมทั้ง `mac_address` และ 6 Demo Devices ใน `192.0.2.0/24`)
- **Primary Key:** `id` (`Integer`, Auto-increment)
- **Unique & Indexes:** `ip_address` (`unique=True, index=True`), `ix_devices_status_monitored (status, is_monitored)`, `ix_devices_demo_type (is_demo, device_type)`
- **Check Constraints:**
  - `ck_devices_status`: `status IN ('online', 'degraded', 'offline', 'unknown')`
  - `ck_devices_latency_nonneg`: `last_latency_ms IS NULL OR last_latency_ms >= 0`
  - `ck_devices_packet_loss_range`: `last_packet_loss_pct IS NULL OR (last_packet_loss_pct >= 0 AND last_packet_loss_pct <= 100)`

### 2.2 `monitoring_jobs` (`app/models/monitoring.py`)
- **Purpose:** กำหนดค่าตารางการตรวจสอบสุขภาพอุปกรณ์แต่ละเครื่อง, Threshold ของ Alert, และสถานะรันล่าสุด (`last_status`, `last_error`) — Seed เริ่มต้นสร้าง `Default Demo Lab Monitor` (`192.0.2.0/24`, `probe_method="demo"`)
- **Foreign Keys:** `device_id -> devices.id (ON DELETE CASCADE)` (nullable)
- **Check Constraints:**
  - `ck_monitoring_jobs_probe_method`: `probe_method IN ('icmp', 'tcp', 'demo')`
  - `ck_monitoring_jobs_probe_port`: `probe_port IS NULL OR (probe_port >= 1 AND probe_port <= 65535)`
  - `ck_monitoring_jobs_interval`: `interval_seconds >= 5 AND interval_seconds <= 86400`
  - `ck_monitoring_jobs_timeout`: `timeout_seconds >= 1 AND timeout_seconds <= 60`
  - `ck_monitoring_jobs_latency_threshold`: `latency_threshold_ms > 0`
  - `ck_monitoring_jobs_loss_threshold`: `packet_loss_threshold_pct >= 0 AND packet_loss_threshold_pct <= 100`
  - `ck_monitoring_jobs_last_status`: `last_status IN ('idle', 'running', 'completed', 'failed', 'partial')`
- **Indexes:** `ix_monitoring_jobs_active_next_run (is_active, next_run_at)`

### 2.3 `monitoring_results` (`app/models/monitoring.py`)
- **Purpose:** จัดเก็บ Time-series ของผล Probe แต่ละครั้ง (Status, Latency, Min/Max Latency, Jitter, Packet Loss, `is_demo`)
- **Foreign Keys:**
  - `device_id -> devices.id (ON DELETE CASCADE, nullable=False)`
  - `job_id -> monitoring_jobs.id (ON DELETE SET NULL, nullable=True)`
- **Check Constraints:**
  - `ck_monitoring_results_status`: `status IN ('online', 'degraded', 'offline', 'monitoring_failed', 'unknown')` *(แยก `monitoring_failed` ออกจาก `offline` อย่างชัดเจน)*
  - `ck_monitoring_results_latency_nonneg`: `latency_ms IS NULL OR latency_ms >= 0`
  - `ck_monitoring_results_loss_range`: `packet_loss_pct >= 0 AND packet_loss_pct <= 100`
  - `ck_monitoring_results_packets`: `packets_sent >= 0 AND packets_received >= 0 AND packets_received <= packets_sent`
- **Composite Indexes:**
  - `ix_monitoring_results_device_checked (device_id, checked_at)` — เร่ง Query กราฟ Time-series รายอุปกรณ์
  - `ix_monitoring_results_job_checked (job_id, checked_at)` — เร่ง Query ประวัติของแต่ละ Job

### 2.4 `authorized_scopes` (`app/models/scope.py`)
- **Purpose:** Allowlist ขอบเขตเครือข่ายที่ได้รับอนุญาตให้ประเมินความปลอดภัย (`ScopeGuard` ตรวจสอบก่อนบันทึก)
- **Unique Constraints:** `name` (`unique=True`), `cidr` (`unique=True, index=True`)
- **Check Constraints:** `ck_authorized_scopes_max_hosts`: `max_hosts >= 1 AND max_hosts <= 254`
- **Indexes:** `ix_authorized_scopes_active_demo (is_active, is_demo_scope)`

### 2.5 `assessments` (`app/models/assessment.py`)
- **Purpose:** บันทึก Job การประเมินความปลอดภัยแต่ละครั้ง พร้อม Engine, Profile, สรุปผล และ `limitations_note`
- **Foreign Keys:** `scope_id -> authorized_scopes.id (ON DELETE SET NULL)`
- **Check Constraints:**
  - `ck_assessments_engine`: `engine IN ('demo', 'nmap', 'tcp_socket')`
  - `ck_assessments_status`: `status IN ('pending', 'running', 'completed', 'failed', 'cancelled', 'timed_out')`
  - `ck_assessments_hosts_nonneg`: `hosts_total >= 0 AND hosts_scanned >= 0`
  - `ck_assessments_counts_nonneg`: `open_ports_count >= 0 AND findings_count >= 0`
- **Composite Indexes:**
  - `ix_assessments_status_created (status, created_at)`
  - `ix_assessments_scope_created (scope_id, created_at)`

### 2.6 `assessment_results` (`app/models/assessment.py`)
- **Purpose:** เก็บผลลัพธ์ระดับ Host/Port/Service ที่พบจากการประเมินแต่ละครั้ง
- **Foreign Keys:**
  - `assessment_id -> assessments.id (ON DELETE CASCADE)`
  - `device_id -> devices.id (ON DELETE SET NULL)`
- **Unique Constraints:** `uq_assessment_result_host_port_proto (assessment_id, host_ip, port, protocol)`
- **Check Constraints:**
  - `ck_assessment_results_port`: `port >= 1 AND port <= 65535`
  - `ck_assessment_results_protocol`: `protocol IN ('tcp', 'udp')`
- **Composite Indexes:** `ix_assessment_results_assessment_host (assessment_id, host_ip)`

### 2.7 `security_findings` (`app/models/finding.py`)
- **Purpose:** บันทึกประเด็นความเสี่ยงที่วิเคราะห์ได้ (`rule_id`, `evidence`, `classification_reason`, `remediation`, `risk_note`, `is_demo`)
- **Foreign Keys:**
  - `assessment_id -> assessments.id (ON DELETE SET NULL)`
  - `device_id -> devices.id (ON DELETE CASCADE)`
- **Check Constraints:**
  - `ck_security_findings_severity`: `severity IN ('critical', 'high', 'medium', 'low', 'informational', 'info')`
  - `ck_security_findings_status`: `status IN ('open', 'acknowledged', 'resolved', 'false_positive')`
  - `ck_security_findings_port`: `port IS NULL OR (port >= 1 AND port <= 65535)`
- **Composite Indexes:**
  - `ix_security_findings_status_severity (status, severity)`
  - `ix_security_findings_device_status (device_id, status)`

### 2.8 `alerts` (`app/models/alert.py`)
- **Purpose:** ศูนย์รวมการแจ้งเตือนแบบ Deduplicated (`dedup_key`, `occurrence_count`, `first_triggered_at`, `last_triggered_at`, `is_demo`) จาก Monitoring Thresholds และ Assessment Exposure Rules
- **Foreign Keys:**
  - `device_id -> devices.id (ON DELETE CASCADE)`
  - `assessment_id -> assessments.id (ON DELETE SET NULL)`
- **Check Constraints:**
  - `ck_alerts_severity`: `severity IN ('critical', 'high', 'warning', 'medium', 'low', 'info')`
  - `ck_alerts_status`: `status IN ('new', 'acknowledged', 'resolved')` *(default `'new'`)*
- **Composite Indexes:**
  - `ix_alerts_status_severity_created (status, severity, created_at)`
  - `ix_alerts_device_status (device_id, status)`
  - `ix_alerts_dedup_status (dedup_key, status)`

### 2.9 `settings` (`app/models/setting.py`)
- **Purpose:** Key-Value Runtime Settings ที่ Seed แบบ Idempotent โดย `seed_service.py`
- **Unique Constraints:** `key` (`unique=True, index=True`)
- **Check Constraints:** `ck_settings_value_type`: `value_type IN ('string', 'int', 'float', 'bool', 'json')`
- **Default Seed Keys:** `monitoring_interval_seconds`, `latency_threshold_ms`, `packet_loss_threshold_pct`, `demo_mode`, `report_title`, `report_include_limitations`

### 2.10 `audit_logs` (`app/models/audit_log.py`)
- **Purpose:** Append-only Audit Trail สำหรับการตรวจสอบ Scope, Assessments, Configuration changes และ Blocked attempts
- **Check Constraints:** `ck_audit_logs_status`: `status IN ('success', 'blocked', 'failed')`
- **Composite Indexes:**
  - `ix_audit_logs_action_created (action, created_at)`
  - `ix_audit_logs_resource_created (resource_type, resource_id, created_at)`

---

## 3. Historical Data Retention Rationale (เหตุผลด้านการเก็บข้อมูลย้อนหลัง)

1. **Cascade vs Preserve History:**
   - เมื่อลบ `device` ระบบจะลบ `monitoring_jobs`, `monitoring_results`, `security_findings`, และ `alerts` ที่ผูกกับอุปกรณ์นั้น (`ON DELETE CASCADE`) เพื่อไม่ให้มี Child records กำพร้า และตั้ง `assessment_results.device_id` เป็น `NULL` (`ON DELETE SET NULL`) เพื่อรักษา Snapshot ของผล Assessment เดิมไว้
   - เมื่อลบ `monitoring_jobs` หรือ `authorized_scopes` หรือ `assessments` ระบบใช้ `ON DELETE SET NULL` บน Historical/Alert references ที่เกี่ยวข้อง เพื่อไม่ให้ข้อมูลประวัติหายโดยไม่ตั้งใจ
   - `audit_logs` ไม่ผูก Foreign Key แบบ Cascade เพื่อคงหลักฐานการตรวจสอบย้อนหลัง (Immutable Audit Principle)
2. **Time-Series Growth & Pruning Strategy:**
   - ตาราง `monitoring_results` มีอัตราการเติบโตสูงสุด จึงสร้าง Composite Index `(device_id, checked_at)` และ `(job_id, checked_at)` เพื่อรองรับ Windowed queries (เช่น 1h / 24h / 7d)
   - สำหรับการใช้งานจริงระยะยาว แนะนำให้กำหนด Retention Policy (เช่น เก็บ Raw probes 30 วัน หรือ Aggregate เป็นรายชั่วโมงก่อน Purge)

---

## 4. SQLite to PostgreSQL Migration Path

NetGuard ถูกออกแบบให้รองรับการย้ายจาก SQLite ไปยัง PostgreSQL ได้อย่างราบรื่น:
1. **Engine Configuration Isolation:** `core/database.py` เปิดใช้ SQLite-only pragmas (`check_same_thread=False`, `PRAGMA foreign_keys=ON`, `PRAGMA journal_mode=WAL`) เฉพาะเมื่อ `DATABASE_URL.startswith("sqlite")`
2. **Standard SQL Types:** หลีกเลี่ยง Vendor-specific column types ที่ไม่เข้ากันระหว่าง SQLite และ PostgreSQL โดยใช้ `Integer`, `String`, `Text`, `Float`, `Boolean`, และ `DateTime(timezone=True)`
3. **Migration Steps:**
   - ติดตั้ง Driver (`psycopg[binary]`) และตั้งค่า `DATABASE_URL=postgresql+psycopg://user:pass@host:5432/netguard`
   - นำ Alembic มาจัดการ Schema versioning (`alembic revision --autogenerate`) ใน Post-MVP
   - รัน `seed_service.seed_defaults()` เพื่อสร้าง Default settings, Demo scope (`RFC 5737 Demo Lab`), และ Demo devices 6 เครื่องตามปกติ
