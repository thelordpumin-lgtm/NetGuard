# NetGuard — User Guide (คู่มือการใช้งานสำหรับผู้ดูแลระบบ)

> **Interface URL:** `http://127.0.0.1:5173`  
> **Global Mode Indicator (มุมขวาบน):**  
> - **`DEMO DATA MODE (RFC 5737)`** *(สีฟ้า Cyan — ค่าเริ่มต้นปลอดภัย)*: ข้อมูลและการประเมินจำลองบน `192.0.2.0/24` โดยไม่ส่ง Packet จริงออกนอกระบบ  
> - **`AUTHORIZED LAB MODE`** *(สีเหลือง Amber)*: โหมด Lab จริง อนุญาตเฉพาะ Subnet/Host RFC 1918 หรือ Loopback ที่ถูกเพิ่มไว้ใน `Authorized Scopes` เท่านั้น

---

## 1. การสลับโหมดอย่างปลอดภัย (`DEMO DATA MODE` vs `AUTHORIZED LAB MODE`)

1. ไปที่เมนู **`Settings`** ในแถบด้านซ้าย
2. ในส่วน **Runtime & Threshold Settings** ดูตัวเลือก **`Demo Mode`**
3. หากต้องการสลับจาก `DEMO DATA MODE (RFC 5737)` ไป `AUTHORIZED LAB MODE`:
   - กดปิด `Demo Mode` -> ระบบจะเปิด **Confirmation Dialog** เตือนให้ยืนยันก่อนออกจาก Demo Mode
   - ก่อนสั่งรัน Monitoring หรือ Assessment จริง ต้องเพิ่ม Network Scope ที่ได้รับอนุญาตในส่วน **Authorized Lab Scopes** (เช่น `192.168.1.0/24` โดยติ๊ก `is_demo_scope = false`) ก่อนเสมอ มิฉะนั้น **`ScopeGuard`** จะบล็อกด้วย `403 Forbidden`

---

## 2. คู่มือการใช้งานทั้ง 9 หน้า (Sidebar Navigation)

> หมายเหตุ UI ล่าสุด: ออกแบบด้วยธีม **Obsidian-Grid (`#060709`) + Acid-Lime (`#8CEB34`)** พร้อมแถบ Header ด้านบนสีขาว (แสดง Global Mode Indicator และสถานะ Scheduler), ปุ่มย่อ/ขยาย Sidebar แบบวงกลมด้านข้าง และแสดง Badge จำนวน Active Alerts บนเมนู Alerts

### 2.1 **`Overview`** (`/`)
- **`NetworkTopologyHero` (Security Core Hub):** แสดงแม่กุญแจตรงกลางพร้อมไฟสถานะ 4 ดวง (`API`, `DB`, `SCHED`, `SCOPE`), เส้นวงจรสีตามสถานะอุปกรณ์ และ Node อุปกรณ์ที่กดคลิกเพื่อเปิด **`DeviceDetailDrawer`** (ดู Metric ย้อนหลัง, กราฟ Latency และ Findings ของเครื่องนั้นแบบ Slide-over)
- **แถบควบคุม Auto-Refresh:** เลือกรีเฟรชอัตโนมัติได้ (`Off` / `15s` / `30s` / `60s`) หรือกด **`Refresh`** ด้วยตนเอง
- **9 KPI Cards:** Total Devices, Online, Degraded, Offline, **Unknown Devices**, Network Availability (`%`), Average Latency (`ms`), Packet Loss (`%`), Active Alerts & Open Findings *(หากยังไม่มี Sample จะแสดง `N/A` อย่างซื่อสัตย์)*
- แสดงกราฟ **Device Status Breakdown**, **Latency LineChart** (พร้อมเส้นปะ Threshold), **Packet Loss Chart** (พร้อมเส้นปะ Threshold), และ **Availability Trend AreaChart**
- ปุ่ม **`Run Monitoring Check`**: สั่ง Probe อุปกรณ์ที่เปิด `is_monitored=true` ทันทีและรีเฟรช KPI + Recent Alerts
- ตาราง **Recent Alerts** (กด `Acknowledge` หรือ `Resolve` ได้ทันที) และ **Device Inventory Snapshot** (คลิกแถวเพื่อเปิด `DeviceDetailDrawer`)

### 2.2 **`Devices`** (`/devices`)
- **Search & Filter:** ค้นหาด้วยชื่อ/IP/Hostname (`q`) และกรองตาม `Device Type` หรือ `Status`
- **Add / Edit Device:** กด **`Add Device`** เพื่อกรอก `name`, `ip_address`, `mac_address` (รองรับ Format `AA:BB:CC:DD:EE:FF` หรือ `aa-bb-cc-dd-ee-ff`), `hostname`, `device_type`, `description`, และเปิด/ปิด `is_monitored`
- **Delete Device:** มี Confirm Dialog ป้องกันการลบผิดพลาด

### 2.3 **`Network Monitoring`** (`/monitoring`)
- กด **`Run Monitoring`** เพื่อสั่ง Probe ทันที หรือกรองข้อมูลย้อนหลังตามอุปกรณ์และช่วงเวลา (`Start Time` / `End Time`)
- ดู **Monitoring Jobs** (สร้าง/เปิด-ปิด/ลบ Job กำหนด `probe_method` เช่น `demo`, `icmp`, `tcp`, `interval_seconds`, และ Thresholds)
- ดูตาราง **Historical Results**: สังเกต Badge แยกชัดเจนระหว่าง **`offline`** (ปลายทางไม่ตอบสนอง) กับ **`monitoring_failed`** (เครื่องมือ Probe/OS ขัดข้อง — ไม่นับรวมเป็น Downtime ของอุปกรณ์)
- กด **`Export CSV`** เพื่อดาวน์โหลดผล Probe (`netguard-monitoring-results.csv`)

### 2.4 **`Security Assessment`** (`/assessments`)
- ด้านบนมี **Scope Safety Banner** แจ้งเตือนขอบเขต Non-offensive และ Server-side `ScopeGuard`
- **Authorized Discovery:** ระบุ Target CIDR (ค่าเริ่มต้นปลอดภัยคือ `192.0.2.0/26` ใน Demo Mode เพื่อให้ Host count $\le 64$) และ Timeout -> กด **`Run Discovery`** -> ติ๊กเลือก Host ที่ต้องการแล้วกด **`Import Selected`** เพื่อนำเข้า `Devices`
- **Authorized Port Assessment:** ระบุ Target IP/CIDR, เลือก Profile (`top_ports`, `common_web`, `custom`), กดรัน -> ผลลัพธ์จะแสดงทั้ง `engine` (`demo` / `nmap` / `tcp_socket`), `limitations_note`, **Port Observations**, และ **Security Findings**
- **Finding Triage:** ในตาราง Findings สามารถดู `evidence`, `classification_reason`, `remediation`, `risk_note` และเปลี่ยนสถานะ (`open`, `acknowledged`, `resolved`, `false_positive`)

### 2.5 **`Alerts`** (`/alerts`)
- กรอง Alerts ตาม `Status` (`new`, `acknowledged`, `resolved`), `Alert Type`, และ `Severity`
- แสดง Badge **`occurrence_count`** (เช่น `x3`) เมื่อเกิดเหตุการณ์ซ้ำด้วย `dedup_key` เดียวกันโดยไม่สร้าง Row ขยะ
- กด **`Acknowledge`** เพื่อรับทราบ หรือ **`Resolve`** เพื่อปิดงานแจ้งเตือน

### 2.6 **`Reports`** (`/reports`)
- แสดงรายงานสรุปครบทั้ง **8 Sections**: Title & Metadata, Monitoring Period & Authorized Scopes, Device Inventory Summary, Availability Summary, Performance Metrics, Security Findings Summary & Details, Active Alerts Summary & Recommended Improvements, และ **Limitations**
- กด **`Print / Save PDF`** (ใช้ `@media print` CSS จัดหน้าให้อัตโนมัติโดยซ่อน Sidebar)
- กดปุ่ม **`Export CSV`** แยกตามประเภท: `summary`, `monitoring`, `devices`, `findings`

### 2.7 **`Audit Logs`** (`/audit-logs`)
- ตรวจสอบประวัติย้อนหลังแบบแบ่งหน้า กรองตาม `Action` (`device.create`, `scope.create`, `assessment.discovery`, `alert.resolve` ฯลฯ), `Resource Type`, และ `Outcome` (`success`, `blocked`, `rejected`, `failed`)

### 2.8 **`Settings`** (`/settings`)
- ปรับค่า `monitoring_interval_seconds` (`10..3600`), `latency_threshold_ms`, `packet_loss_threshold_pct`, `demo_mode`, `report_title`, และ `report_include_limitations`
- จัดการ **Authorized Lab Scopes**: เพิ่ม/แก้ไข/ลบ Scope พร้อมกำหนด `max_hosts` (`1..254`) และ `expected_services` (เช่น `["ssh", "https", "dns"]`) — หากกรอก Public IP หรือ CIDR ที่ใหญ่กว่า `/24` ระบบจะแสดง Error Banner จาก Backend (`403` / `422`) ทันที

### 2.9 **`Tech Stack`** (`/tech-stack`)
- หน้าสรุปเทคโนโลยีและเครื่องมือทั้งหมดที่ใช้สร้างและทดสอบ **NetGuard** แบ่งเป็นหมวดหมู่ชัดเจน:
  - **Backend & API Architecture:** Python, pip, FastAPI / Pydantic v2 / Uvicorn
  - **Database Engine & Migration Path:** SQLite (WAL Mode — Active MVP) และ PostgreSQL (Ready for Migration via `DATABASE_URL`)
  - **Frontend & UI Layer:** Node.js, npm, React 19 / TypeScript / Vite / Tailwind CSS v4 / Recharts
  - **Network Probing & Security Auditing:** Windows Tools (`ping.exe`, `arp.exe`, `nslookup.exe`), Python Asyncio TCP Socket Probes, Nmap (`shell=False`)
  - **DevOps, VCS & Testing:** Git, GitHub (Local Repo Ready), Docker & Docker Compose, Pytest & Vitest
- ด้านบนของหน้าดึงข้อมูล Runtime Diagnostics จริงจาก `/api/v1/health` (API Status, Database Connection, Scheduler Status, Probe Mode, Nmap Engine Available/Fallback) มาแสดงแบบเรียลไทม์
