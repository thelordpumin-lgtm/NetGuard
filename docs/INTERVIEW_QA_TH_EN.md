# NetGuard — Bilingual Technical Interview Q&A (Thai & English)

> **Coverage:** 30 Bilingual Q&A Pairs covering all 19 required domains  
> **Ground Truth Policy:** Every answer is strictly grounded in NetGuard's real implementation (`backend/app/*`, `frontend/src/*`, `backend/tests/*`, `frontend/src/__tests__/*`) and honest limitations (`docs/LIMITATIONS.md`).

---

## Topic Index (19 Required Topics)

1. [TCP/IP](#1-tcpip) (Q1–Q2)
2. [IP Address & Subnet/CIDR](#2-ip-address--subnetcidr) (Q3–Q4)
3. [ICMP](#3-icmp) (Q5–Q6)
4. [TCP Connectivity](#4-tcp-connectivity) (Q7–Q8)
5. [Latency](#5-latency) (Q9–Q10)
6. [Packet Loss](#6-packet-loss) (Q11)
7. [Uptime / Availability](#7-uptime--availability) (Q12–Q13)
8. [Network Monitoring](#8-network-monitoring) (Q14–Q15)
9. [Nmap & Authorized Assessment](#9-nmap--authorized-assessment) (Q16–Q17)
10. [REST API](#10-rest-api) (Q18)
11. [Database Design](#11-database-design) (Q19–Q20)
12. [Security Scope / Allowlist](#12-security-scope--allowlist) (Q21–Q22)
13. [False Positives](#13-false-positives) (Q23)
14. [Alert Deduplication](#14-alert-deduplication) (Q24)
15. [Docker](#15-docker) (Q25)
16. [Testing](#16-testing) (Q26)
17. [Modular Architecture](#17-modular-architecture) (Q27)
18. [Project Limitations](#18-project-limitations) (Q28–Q29)
19. [Personal Contribution](#19-personal-contribution) (Q30)

---

## 1. TCP/IP

### Q1
- **TH Question:** NetGuard ใช้งานโปรโตคอลในโมเดล TCP/IP ที่ Layer ใดบ้าง และแต่ละ Layer ทำหน้าที่อะไรในระบบ?
- **EN Question:** Which layers of the TCP/IP model does NetGuard interact with, and what role does each layer play in the system?

**TH Answer:**
NetGuard ปฏิสัมพันธ์กับโมเดล TCP/IP ใน 3 ชั้นหลัก:
1. **Internet Layer (Layer 3 — IP / ICMP):** ใช้ `ipaddress` module เพื่อตรวจสอบ IPv4 address และ Subnet/CIDR ใน `ScopeGuard` (`backend/app/core/scope_guard.py`) รวมถึงใช้ ICMP Echo Request/Reply ผ่าน `run_icmp_probe()` (`backend/app/monitoring/icmp_probe.py`) และ `nmap -sn` สำหรับตรวจสอบการเข้าถึงระดับโฮสต์
2. **Transport Layer (Layer 4 — TCP):** ใช้ TCP 3-way handshake ผ่าน `asyncio.open_connection()` ใน `run_tcp_probe()` (`tcp_probe.py`) และ `run_tcp_port_scan()` (`tcp_scanner.py`) รวมถึง Nmap `-sT` (`nmap_scanner.py`) เพื่อตรวจสถานะพอร์ต (`open`, `closed`, `filtered`)
3. **Application Layer (Layer 7 — HTTP / Service Banners):** ระบบ Dashboard และ REST API สื่อสารด้วย HTTP/JSON (`/api/v1/*`) ส่วนฝั่ง Assessment ใช้ Nmap `-sV` เพื่ออ่าน Service Version และ Banner บนพอร์ตที่เปิดอยู่

**EN Answer:**
NetGuard interacts with three main layers of the TCP/IP model:
1. **Internet Layer (Layer 3 — IP / ICMP):** Uses Python's `ipaddress` library for strict IPv4 and CIDR validation in `ScopeGuard` (`backend/app/core/scope_guard.py`), and uses ICMP Echo Requests/Replies via `run_icmp_probe()` (`backend/app/monitoring/icmp_probe.py`) and `nmap -sn` for host reachability.
2. **Transport Layer (Layer 4 — TCP):** Uses TCP three-way handshakes via `asyncio.open_connection()` in `run_tcp_probe()` (`tcp_probe.py`), `run_tcp_port_scan()` (`tcp_scanner.py`), and Nmap `-sT` (`nmap_scanner.py`) to classify ports as `open`, `closed`, or `filtered`.
3. **Application Layer (Layer 7 — HTTP / Service Banners):** The React UI and FastAPI backend communicate over HTTP/JSON (`/api/v1/*`), while `nmap -sV` inspects application service versions and banners on open TCP ports.

---

### Q2
- **TH Question:** ความแตกต่างระหว่าง TCP Connect Scan (`-sT`) กับ TCP SYN Scan (`-sS`) คืออะไร และทำไม NetGuard ถึงเลือกใช้ `-sT`?
- **EN Question:** What is the difference between a TCP Connect Scan (`-sT`) and a TCP SYN Scan (`-sS`), and why does NetGuard use `-sT`?

**TH Answer:**
- **TCP SYN Scan (`-sS`):** ส่งเพียง SYN แล้วรอ SYN-ACK (หรือ RST) จากนั้นส่ง RST ตัดการเชื่อมต่อก่อนครบ 3-way handshake ซึ่งต้องใช้ Raw Socket (`root` / `Administrator` หรือ `CAP_NET_RAW`)
- **TCP Connect Scan (`-sT`):** ให้ OS ทำ 3-way handshake สมบูรณ์ (`connect()`) แล้วปิดการเชื่อมต่อทันที ไม่ต้องใช้สิทธิ์ Root/Admin
- **เหตุผลใน NetGuard:** `nmap_scanner.py` เลือกใช้ `-sT -sV -Pn` และ `tcp_scanner.py` ใช้ `asyncio.open_connection()` เพื่อให้ระบบทำงานได้ตามหลัก **Least Privilege** ภายใต้ Non-root user (`netguard` ใน Docker หรือ Standard user บน Windows) โดยไม่ต้องขอสิทธิ์ Admin

**EN Answer:**
- **TCP SYN Scan (`-sS`):** Sends a raw SYN packet and tears down the connection with RST upon receiving SYN-ACK without completing the handshake, which requires raw socket privileges (`root`/`Administrator` or `CAP_NET_RAW`).
- **TCP Connect Scan (`-sT`):** Relies on the OS `connect()` syscall to complete the standard TCP 3-way handshake and immediately closes the connection, requiring no elevated privileges.
- **Why NetGuard uses `-sT`:** Both `nmap_scanner.py` (`-sT -sV -Pn`) and `tcp_scanner.py` (`asyncio.open_connection()`) operate under the **Least Privilege** principle, allowing NetGuard to run as an unprivileged user without raw socket permissions.

---

## 2. IP Address & Subnet/CIDR

### Q3
- **TH Question:** NetGuard ใช้หลักการ CIDR และ Subnetting อย่างไรในการควบคุมขอบเขตเป้าหมาย?
- **EN Question:** How does NetGuard apply CIDR and subnetting rules to constrain target scope?

**TH Answer:**
ใน `backend/app/core/scope_guard.py`:
1. แปลง String เป้าหมายด้วย `ipaddress.ip_network(cidr_or_ip, strict=False)` โดยรองรับเฉพาะ IPv4
2. `ScopeGuard.validate_scope_definition()` บังคับขนาด Subnet สูงสุดไม่ใหญ่กว่า `/24` (`network.prefixlen >= max_cidr_prefix` ซึ่ง Default คือ `24` และ `network.num_addresses <= 256`) และ `max_hosts` ระหว่าง `1..254`
3. `_expand_usable_hosts()` แปลง `/32` เป็น IP เดียว และแปลง CIDR ที่ใหญ่กว่า (เช่น `/26` = 64 addresses -> 62 usable hosts) ด้วย `network.hosts()` เพื่อตัด Network address และ Broadcast address ออก
4. `ScopeGuard.authorize_target()` ตรวจว่า `network.subnet_of(scope_network)` เป็นจริงกับ Scope ที่ Active และมีจำนวน Host ไม่เกิน `max_hosts_per_run` (`64`)

**EN Answer:**
In `backend/app/core/scope_guard.py`:
1. Target inputs are parsed with `ipaddress.ip_network(cidr_or_ip, strict=False)`, strictly allowing IPv4 only.
2. `ScopeGuard.validate_scope_definition()` limits any scope to at most a `/24` subnet (`prefixlen >= 24`, `num_addresses <= 256`) and `max_hosts` between `1` and `254`.
3. `_expand_usable_hosts()` returns a single IP for `/32` targets or iterates `network.hosts()` for subnets so network and broadcast addresses are excluded.
4. `ScopeGuard.authorize_target()` verifies `network.subnet_of(scope_network)` against active allowlisted scopes and caps per-run expansion at `max_hosts_per_run` (`64`).

---

### Q4
- **TH Question:** ทำไม NetGuard จึงใช้ช่วง IP `192.0.2.0/24` เป็นค่าเริ่มต้นใน Demo Mode แทนที่จะใช้ `192.168.1.0/24`?
- **EN Question:** Why does NetGuard default to `192.0.2.0/24` in Demo Mode instead of `192.168.1.0/24`?

**TH Answer:**
`192.0.2.0/24` (TEST-NET-1) รวมถึง `198.51.100.0/24` และ `203.0.113.0/24` เป็นช่วง **RFC 5737 Documentation Ranges** ที่สงวนไว้สำหรับการสาธิตและเอกสารโดยเฉพาะ ไม่ถูกนำไปใช้จริงบนอินเทอร์เน็ตหรือ LAN ทั่วไป การใช้ช่วงนี้ร่วมกับ `demo_probe.py` และ `demo_scanner.py` (ซึ่งส่ง 0 packets) ช่วยแยกข้อมูลสาธิตออกจากเครือข่ายจริงของห้องปฏิบัติการอย่างเด็ดขาด (`192.168.0.0/16` จึงถูกสงวนไว้เฉพาะโหมด `demo_mode=false` ที่ต้องลงทะเบียน Scope เอง)

**EN Answer:**
`192.0.2.0/24` (TEST-NET-1), along with `198.51.100.0/24` and `203.0.113.0/24`, belongs to **RFC 5737 documentation ranges** reserved exclusively for documentation and safe testing, not real production or LAN traffic. Combining RFC 5737 with zero-packet `demo_probe.py` and `demo_scanner.py` ensures demo data never collides with real RFC 1918 lab networks (`192.168.0.0/16`), which require explicit opt-in via `demo_mode=false` and an active `AuthorizedScope`.

---

## 3. ICMP

### Q5
- **TH Question:** NetGuard รัน ICMP Probe อย่างไรให้ปลอดภัยทั้งบน Windows และ Linux โดยไม่เปิดช่องโหว่ Command Injection?
- **EN Question:** How does NetGuard execute ICMP probes cross-platform on Windows and Linux without introducing command injection vulnerabilities?

**TH Answer:**
ใน `backend/app/monitoring/icmp_probe.py`:
1. Validate เป้าหมายด้วย `ipaddress.ip_address(ip_address.strip())` ก่อนเสมอ เพื่อรับประกันว่าเป็น IP address จริง ไม่มี Metacharacters หรือ Flag injection (เช่น `-t` หรือ `; rm -rf`)
2. สร้าง Command list ตาม `sys.platform == "win32"`:
   - Windows: `["ping", "-n", str(count), "-w", str(timeout_ms), validated_ip]`
   - POSIX/Linux: `["ping", "-c", str(count), "-W", str(timeout_seconds), validated_ip]`
3. เรียกใช้ด้วย `asyncio.create_subprocess_exec(*cmd)` ซึ่งไม่ผ่าน Shell (`shell=False`) จึงไม่เกิด Shell Command Injection จากนั้น Parse stdout ด้วย `parse_windows_ping_output()` หรือ `parse_posix_ping_output()`

**EN Answer:**
In `backend/app/monitoring/icmp_probe.py`:
1. The target is strictly normalized via `ipaddress.ip_address(ip_address.strip())`, preventing arbitrary strings or CLI flag injection.
2. An argument list is constructed per platform (`ping -n <count> -w <ms>` on Windows; `ping -c <count> -W <sec>` on POSIX).
3. Execution uses `asyncio.create_subprocess_exec(*cmd)` (never `shell=True`), eliminating shell command injection, followed by dedicated regex parsers `parse_windows_ping_output()` and `parse_posix_ping_output()`.

---

### Q6
- **TH Question:** ข้อจำกัดของ ICMP Ping บน Windows และการตีความผล `online` จาก ICMP มีอะไรบ้าง?
- **EN Question:** What are the limitations of Windows ICMP ping and what does an `online` ICMP result actually prove?

**TH Answer:**
ตาม `docs/LIMITATIONS.md` และ `icmp_probe.py`:
1. บน Windows คำสั่ง `ping` รายงานเวลาเป็นมิลลิวินาทีเต็มจำนวน เช่น `time<1ms` (ซึ่ง `_extract_latency_samples()` แปลงเป็น `0.5 ms`) จึงไม่ละเอียดระดับ Sub-millisecond
2. Host Firewall (เช่น Windows Defender Firewall) มักบล็อก ICMP Echo Request ทำให้เครื่องที่ทำงานอยู่ดูเหมือน `offline`
3. Router อาจทำ CoPP (Control Plane Policing) ลดความสำคัญของ ICMP
4. การตอบกลับ ICMP (`online`) พิสูจน์เพียง Layer 3 Network Stack ตอบสนองได้ **ไม่ได้ยืนยันว่า Application (เช่น Web/DB) บนเครื่องนั้นทำงานปกติ**

**EN Answer:**
As documented in `docs/LIMITATIONS.md` and implemented in `icmp_probe.py`:
1. Windows `ping` reports integer millisecond RTTs or `time<1ms` (which `_extract_latency_samples()` normalizes to `0.5 ms`), lacking sub-millisecond precision.
2. Host firewalls often drop ICMP Echo Requests by default, causing live hosts to appear `offline`.
3. Routers may deprioritize or rate-limit ICMP at the control plane (CoPP), skewing latency/loss.
4. An `online` ICMP result only proves Layer 3 reachability—it does **not** prove that application services (HTTP, DB, SSH) are healthy.

---

## 4. TCP Connectivity

### Q7
- **TH Question:** `tcp_probe.py` ใช้ตรวจสอบการเชื่อมต่ออย่างไร และแยกความแตกต่างระหว่างเครื่องไม่ตอบกลับกับ Probe Error อย่างไร?
- **EN Question:** How does `tcp_probe.py` measure TCP connectivity, and how does it distinguish target unreachability from local probe failures?

**TH Answer:**
`run_tcp_probe()` ใน `backend/app/monitoring/tcp_probe.py` เปิดการเชื่อมต่อด้วย `asyncio.wait_for(asyncio.open_connection(validated_ip, port), timeout=timeout_seconds)` จำนวน `count` รอบ (default `3`), จับเวลา Handshake ด้วย `time.perf_counter()`, และปิด Socket อย่างสะอาดผ่าน `_close_writer_cleanly()`:
- ถ้าเกิด `TimeoutError`, `ConnectionRefusedError`, `ConnectionResetError`, หรือ `OSError` ที่มี `errno` ใน `_TARGET_UNREACHABLE_ERRNOS` (เช่น `ECONNREFUSED`, `EHOSTUNREACH`, Windows WSA `10060`/`10061`) -> ถือเป็นความล้มเหลวระดับเป้าหมาย (นับ Packet loss และถ้า 0 replies -> `status="offline"`)
- ถ้าเกิด Error นอกเหนือจากนี้ (เช่น OS local socket error) -> คืน `status="monitoring_failed"` เพื่อไม่ให้ตีความผิดว่าปลายทางล่ม

**EN Answer:**
`run_tcp_probe()` in `backend/app/monitoring/tcp_probe.py` runs `count` iterations (default `3`) of `asyncio.wait_for(asyncio.open_connection(validated_ip, port), timeout=timeout_seconds)`, measures handshake RTT with `time.perf_counter()`, and closes the writer via `_close_writer_cleanly()`:
- `TimeoutError`, `ConnectionRefusedError`, `ConnectionResetError`, or OS errors in `_TARGET_UNREACHABLE_ERRNOS` (including Windows WSA `10060`/`10061`) are classified as target-level failures (contributing to packet loss and `offline` if zero succeed).
- Unexpected local OS/configuration errors return `status="monitoring_failed"` so probe execution errors never masquerade as host outages.

---

### Q8
- **TH Question:** ใน `tcp_scanner.py` การเกิด `ConnectionRefusedError` กับ `asyncio.TimeoutError` ถูกจำแนกสถานะพอร์ตต่างกันอย่างไร?
- **EN Question:** In `tcp_scanner.py`, how are `ConnectionRefusedError` and `asyncio.TimeoutError` classified into different port states?

**TH Answer:**
ใน `_probe_single_tcp_port()` (`backend/app/assessment/tcp_scanner.py`):
- Handshake สำเร็จ -> `state = "open"` พร้อมเก็บ Latency เพื่อบันทึกเป็น `PortObservation`
- `ConnectionRefusedError` (ได้รับ TCP RST จากปลายทาง) -> `state = "closed"` และยังนับว่า Host ตอบสนอง (`online` ใน `discovered_hosts`) เพราะเครื่องปลายทางมีชีวิตและส่ง RST กลับมา
- `asyncio.TimeoutError` (ไม่ได้รับทั้ง SYN-ACK และ RST ภายใน `per_port_timeout`) -> `state = "filtered"` ซึ่งอาจเกิดจาก Firewall drop packet หรือ Host offline

**EN Answer:**
In `_probe_single_tcp_port()` (`backend/app/assessment/tcp_scanner.py`):
- Successful handshake -> `state = "open"`, recorded as a `PortObservation`.
- `ConnectionRefusedError` (TCP RST received) -> `state = "closed"`, while still counting the host as `online` in `discovered_hosts` because the host actively responded with RST.
- `asyncio.TimeoutError` (no SYN-ACK or RST within `per_port_timeout`) -> `state = "filtered"`, indicating packet dropping by a firewall or an unreachable host.

---

## 5. Latency

### Q9
- **TH Question:** NetGuard คำนวณค่า Latency (Avg, Min, Max) และ Jitter จากชุดตัวอย่าง RTT อย่างไร?
- **EN Question:** How does NetGuard calculate Latency (Avg, Min, Max) and Jitter from RTT samples?

**TH Answer:**
ใน `calculate_latency_stats(samples_ms)` (`backend/app/monitoring/models.py`):
- ถ้า `samples_ms` ว่าง คืน `(None, None, None, None)`
- `avg_ms = round(sum(values) / len(values), 2)`
- `min_ms = round(min(values), 2)` และ `max_ms = round(max(values), 2)`
- `jitter_ms`: ถ้ามี 1 sample คืน `0.0`; ถ้ามีมากกว่า 1 sample คำนวณค่าเฉลี่ยของความต่างสัมบูรณ์ระหว่าง sample ต่อเนื่องกัน: `sum(|values[i] - values[i-1]|) / (len(values) - 1)` ปัดเศษ 2 ตำแหน่ง

**EN Answer:**
In `calculate_latency_stats(samples_ms)` (`backend/app/monitoring/models.py`):
- If `samples_ms` is empty, it returns `(None, None, None, None)`.
- `avg_ms`, `min_ms`, and `max_ms` are computed and rounded to 2 decimal places.
- `jitter_ms` is `0.0` for a single sample; for multiple samples, it calculates the mean absolute difference between consecutive RTT samples (`sum(|values[i] - values[i-1]|) / (len(values) - 1)`), rounded to 2 decimal places.

---

### Q10
- **TH Question:** เมื่อ Latency เกินเกณฑ์ (`latency_threshold_ms`) ระบบเปลี่ยนสถานะอุปกรณ์และออก Alert อย่างไร?
- **EN Question:** When latency exceeds `latency_threshold_ms`, how do device status classification and alerting behave?

**TH Answer:**
ตาม `classify_probe_status()` (`monitoring/models.py`) ค่าเริ่มต้น `default_latency_threshold_ms = 100.0` ms:
- ถ้า `packets_received > 0` และ `latency_avg_ms > latency_threshold_ms` -> Probe ถูกจัดเป็น `status = "degraded"` (ไม่ใช่ `offline`)
- จากนั้นใน `monitoring_service.py::run_monitoring_cycle()` เมื่อ `probe_result.latency_ms > latency_threshold` จะเรียก `alert_service.trigger_alert()` สร้าง/อัปเดต Alert ชนิด `high_latency` (`severity="warning"`, `dedup_qualifier="latency"`)

**EN Answer:**
In `classify_probe_status()` (`monitoring/models.py`), with a default `default_latency_threshold_ms = 100.0` ms:
- If `packets_received > 0` and `latency_avg_ms > latency_threshold_ms`, the probe is classified as `status = "degraded"` (rather than `offline`).
- Then `monitoring_service.py::run_monitoring_cycle()` invokes `alert_service.trigger_alert()` with `alert_type="high_latency"`, `severity="warning"`, and `dedup_qualifier="latency"`.

---

## 6. Packet Loss

### Q11
- **TH Question:** สูตรการคำนวณ Packet Loss ของ NetGuard จัดการ Edge Cases อย่างไร และกระทบสถานะอุปกรณ์อย่างไร?
- **EN Question:** How does NetGuard's packet loss formula handle edge cases, and how does it affect device status?

**TH Answer:**
ใน `calculate_packet_loss_pct(packets_sent, packets_received)` (`monitoring/models.py`):
- ถ้า `packets_sent <= 0` คืน `100.0` ทันที (ป้องกัน ZeroDivisionError)
- คำนวณ `((packets_sent - packets_received) / packets_sent) * 100.0` แล้ว Clamp ในช่วง `[0.0, 100.0]` และปัดทศนิยม 2 ตำแหน่ง
- ระดับสถานะ: ถ้า `packets_received == 0` -> `offline` (Alert `device_unavailable`, `critical`); ถ้า `packets_received > 0` แต่ `packet_loss_pct > packet_loss_threshold_pct` (default `5.0%`) -> `degraded` (Alert `packet_loss`, `warning`)

**EN Answer:**
In `calculate_packet_loss_pct(packets_sent, packets_received)` (`monitoring/models.py`):
- If `packets_sent <= 0`, it returns `100.0` immediately (avoiding division by zero).
- Otherwise it computes `((packets_sent - packets_received) / packets_sent) * 100.0`, clamped to `[0.0, 100.0]` and rounded to 2 decimal places.
- Classification: `packets_received == 0` produces `offline` (`device_unavailable`, `critical` alert); partial loss above `packet_loss_threshold_pct` (default `5.0%`) produces `degraded` (`packet_loss`, `warning` alert).

---

## 7. Uptime / Availability

### Q12
- **TH Question:** NetGuard คำนวณ Network Availability (%) อย่างไร และทำไมต้องแยก `monitoring_failed` กับ `unknown` ออกจากการคำนวณ?
- **EN Question:** How does NetGuard compute Network Availability (%), and why are `monitoring_failed` and `unknown` excluded from the calculation?

**TH Answer:**
ใน `calculate_availability_pct(statuses)` (`monitoring/models.py`):
- `OBSERVABLE_STATUSES = {"online", "degraded", "offline"}`
- `UP_STATUSES = {"online", "degraded"}`
- ระบบกรองเฉพาะ Sample ที่อยู่ใน `OBSERVABLE_STATUSES` แล้วคำนวณ `(up_count / len(observable)) * 100.0` (ถ้าไม่มี observable sample คืน `None` ซึ่ง Frontend แสดงเป็น `N/A`)
- **เหตุผล:** หากเครื่อง NetGuard เองไม่มี `ping` binary หรือ OS เกิด Permission error (`monitoring_failed`) นั่นคือปัญหาของเครื่องมือวัด ไม่ใช่อุปกรณ์เครือข่ายล่ม การตัด `monitoring_failed` ออกจึงป้องกันไม่ให้ Tool failure มาบิดเบือนค่า Uptime จริงของระบบ

**EN Answer:**
In `calculate_availability_pct(statuses)` (`monitoring/models.py`):
- `OBSERVABLE_STATUSES = {"online", "degraded", "offline"}` and `UP_STATUSES = {"online", "degraded"}`.
- Only samples in `OBSERVABLE_STATUSES` are counted, computing `(up_count / len(observable)) * 100.0` (or `None` -> `N/A` in UI when empty).
- **Rationale:** If the monitoring host lacks `ping` or hits a local permission error (`monitoring_failed`), that is a measurement tool fault, not a target outage. Excluding it prevents probe execution errors from falsely dragging down target uptime metrics.

---

### Q13
- **TH Question:** ทำไมสถานะ `degraded` ถึงถูกนับรวมใน `UP_STATUSES` เมื่อคำนวณ Availability?
- **EN Question:** Why is `degraded` included in `UP_STATUSES` when calculating availability?

**TH Answer:**
ในแง่ Availability (ความพร้อมใช้งานระดับ Reachability) อุปกรณ์ที่ `degraded` ยังคงตอบสนองต่อ Probe ได้ (`packets_received > 0`) จึงยังไม่ถือว่า Downtime (`offline`), แต่คุณภาพลิงก์ต่ำกว่าเกณฑ์ SLA (Latency > threshold หรือมี Packet loss > threshold) ดังนั้นจึงนับเป็น Up ใน Availability % ขณะที่ Dashboard KPIs และ Alerts แยกแสดงจำนวน `degraded_devices` และออก Warning alert เพื่อแจ้งผู้ดูแลระบบให้ตรวจสอบ

**EN Answer:**
From a reachability standpoint, a `degraded` host is still responding (`packets_received > 0`) and therefore reachable, not in complete downtime (`offline`). Counting it in `UP_STATUSES` reflects true reachability uptime, while separate KPI counters (`degraded_devices`) and `warning` alerts (`high_latency` / `packet_loss`) surface the performance degradation.

---

## 8. Network Monitoring

### Q14
- **TH Question:** อธิบายการทำงานของ `MonitoringScheduler` ใน NetGuard — ทำไมจึงเลือกใช้ `asyncio` Task แทน Celery + Redis?
- **EN Question:** Explain how `MonitoringScheduler` works in NetGuard, and why an in-process `asyncio` task was chosen over Celery + Redis.

**TH Answer:**
`MonitoringScheduler` (`backend/app/monitoring/scheduler.py`) ทำงานเป็น Background `asyncio.Task` ภายใน FastAPI `lifespan` (`main.py`):
- ใช้ `asyncio.Lock` ป้องกัน Cycle รันซ้อนทับกัน
- ดึง `monitoring_interval_seconds` ล่าสุดจาก DB ทุก Cycle (`_resolve_interval()`) โดยบังคับขั้นต่ำ `5` วินาที
- ใช้ `asyncio.wait_for(self._stop_event.wait(), timeout=interval)` เพื่อรอรอบถัดไปและหยุดได้ทันทีเมื่อ Shutdown
- แยก Error ภายใน `run_once()` ไม่ให้ Loop ตาย
- **เหตุผลที่เลือก `asyncio` แทน Celery+Redis:** NetGuard เป็น Local-first MVP ที่ต้องการรันได้ด้วยคำสั่งเดียวโดยไม่ต้องพึ่ง Broker ภายนอก และเพียงพอสำหรับการ Probe อุปกรณ์ระดับ Lab; ส่วน Architecture แบบ 9-Layer สามารถแยกเป็น Worker ภายนอกได้ในอนาคต

**EN Answer:**
`MonitoringScheduler` (`backend/app/monitoring/scheduler.py`) runs as a background `asyncio.Task` managed by FastAPI's `lifespan` (`main.py`):
- Uses an `asyncio.Lock` to prevent overlapping monitoring cycles.
- Dynamically resolves `monitoring_interval_seconds` from DB settings each cycle (clamped to `>= 5s`).
- Sleeps using `asyncio.wait_for(self._stop_event.wait(), timeout=interval)` for immediate graceful shutdown.
- Isolates exceptions in `run_once()` so transient failures never crash the background loop.
- **Why `asyncio` over Celery+Redis:** It keeps the local-first MVP zero-dependency (no external broker required) while remaining clean enough to extract into an external worker later via the service/repository layers.

---

### Q15
- **TH Question:** ถ้าเกิด `monitoring_failed` ระหว่างการ Monitor อุปกรณ์ตัวหนึ่ง ระบบจัดการข้อมูลในตาราง `devices` และ `monitoring_results` อย่างไร?
- **EN Question:** When `monitoring_failed` occurs during a monitoring cycle, how does NetGuard update `devices` and `monitoring_results`?

**TH Answer:**
ใน `monitoring_service.py::run_monitoring_cycle()`:
1. ระบบยังคงบันทึกประวัติลงตาราง `monitoring_results` ด้วย `status="monitoring_failed"` และเก็บข้อความสาเหตุใน `error_message`
2. สำหรับตาราง `devices`: **ระบบจะไม่เขียนทับ `device.status` ให้เป็น `offline`** (จะคงสถานะเดิมไว้ หรือตั้งเป็น `"unknown"` หากยังไม่มีสถานะ) และไม่อัปเดต `last_latency_ms` / `last_packet_loss_pct` ด้วยค่าผิดพลาด
3. ออก Alert ชนิด `monitoring_failure` (`severity="warning"`) เพื่อแจ้งเตือนปัญหาของตัววัดแทนการแจ้งว่าเครื่องปลายทางล่ม (ทดสอบยืนยันใน `test_tc09_monitoring_failure_does_not_mark_device_offline`)

**EN Answer:**
In `monitoring_service.py::run_monitoring_cycle()`:
1. A historical row is still saved in `monitoring_results` with `status="monitoring_failed"` and the diagnostic `error_message`.
2. On the `devices` table, **`device.status` is NOT overwritten to `offline`** (it preserves its prior status or becomes `"unknown"` if unset), and `last_latency_ms`/`last_packet_loss_pct` are not polluted.
3. A `monitoring_failure` (`warning`) alert is raised instead of a false `device_unavailable` (`critical`) alert, verified by `test_tc09_monitoring_failure_does_not_mark_device_offline`.

---

## 9. Nmap & Authorized Assessment

### Q16
- **TH Question:** NetGuard ใช้งาน Nmap ด้วยคำสั่งและ Flag อะไรบ้าง, Parse ผลลัพธ์อย่างไร, และทำไมถึงต้องมี `tcp_socket` Fallback?
- **EN Question:** What Nmap flags does NetGuard use, how does it parse Nmap output, and why does it include a `tcp_socket` fallback?

**TH Answer:**
- **Discovery (`run_nmap_discovery`):** `nmap -sn -oX - <hosts>`
- **Port Scan (`run_nmap_port_scan`):** `nmap -sT -sV -Pn --host-timeout <sec>s -p <ports> -oX - <hosts>` (TCP Connect + Version Detection เท่านั้น, ปิด NSE exploit/vuln/brute scripts, รันด้วย `create_subprocess_exec` แบบ `shell=False`)
- **XML Parsing:** `parse_nmap_xml()` ใช้ `xml.etree.ElementTree` อ่าน XML จาก `-oX -` เพื่อดึง IP, MAC, Hostname, SRTT latency, Open ports, Service name/version, และ Banner
- **`tcp_socket` Fallback:** เนื่องจากบางเครื่อง (เช่นเครื่อง Windows ที่ยังไม่ติดตั้ง Nmap) ไม่มี Nmap binary; `AssessmentEngine._select_engine()` จึงตรวจ `detect_nmap_path()` และสลับไปใช้ `tcp_scanner.py` (`asyncio.Semaphore(20)`) โดยอัตโนมัติพร้อมบันทึก `TCP_FALLBACK_LIMITATIONS_NOTE`

**EN Answer:**
- **Discovery (`run_nmap_discovery`):** `nmap -sn -oX - <hosts>`
- **Port Scan (`run_nmap_port_scan`):** `nmap -sT -sV -Pn --host-timeout <sec>s -p <ports> -oX - <hosts>` (non-offensive TCP connect + service version detection only; no offensive NSE scripts; executed via `create_subprocess_exec` with `shell=False`).
- **XML Parsing:** `parse_nmap_xml()` parses `-oX -` stdout using `xml.etree.ElementTree` to extract hosts, MACs, SRTT latency, open ports, service versions, and banners.
- **`tcp_socket` Fallback:** Hosts without Nmap installed (such as a local Windows workstation without Admin install) seamlessly fall back in `AssessmentEngine._select_engine()` to `tcp_scanner.py` (`asyncio.Semaphore(20)`), attaching `TCP_FALLBACK_LIMITATIONS_NOTE` for transparency.

---

### Q17
- **TH Question:** เมื่อการสแกนใช้เวลานานเกิน `timeout_seconds` ระบบป้องกันและบันทึกหลักฐานอย่างไร?
- **EN Question:** When an assessment exceeds `timeout_seconds`, how does NetGuard terminate it and persist evidence?

**TH Answer:**
1. ใน `nmap_scanner.py::_exec_nmap()` และ `AssessmentEngine.run_assessment()` ครอบการรันด้วย `asyncio.wait_for(..., timeout=timeout_seconds)`
2. หากเกินเวลา `_terminate_subprocess()` จะเรียก `proc.terminate()` รอ 2 วินาที แล้ว `proc.kill()` เพื่อไม่ให้เหลือ Zombie Nmap process ค้างในเครื่อง แล้วโยน `AssessmentTimeoutError` (HTTP `504`)
3. `assessment_service.py` จับ `AssessmentTimeoutError` เพื่อ **บันทึกลง DB ก่อน Re-raise**: สร้างแถวใน `assessments` ด้วย `status="timed_out"` และบันทึก `AuditLog(outcome="failed")` (ยืนยันใน `test_tc14_assessment_timeout_returns_504_persists_timed_out_and_audit`)

**EN Answer:**
1. Both `nmap_scanner.py::_exec_nmap()` and `AssessmentEngine.run_assessment()` enforce `asyncio.wait_for(..., timeout=timeout_seconds)`.
2. On timeout, `_terminate_subprocess()` calls `proc.terminate()`, waits 2 seconds, falls back to `proc.kill()` to prevent orphan processes, and raises `AssessmentTimeoutError` (HTTP `504`).
3. `assessment_service.py` catches `AssessmentTimeoutError` to persist an `assessments` row (`status="timed_out"`) and an `AuditLog` (`status="failed"`) before re-raising, verified by `test_tc14_assessment_timeout_returns_504_persists_timed_out_and_audit`.

---

## 10. REST API

### Q18
- **TH Question:** การออกแบบ REST API `/api/v1` ของ NetGuard มีมาตรฐานเรื่อง Envelope, Pagination, Status Codes และ Error Handling อย่างไร?
- **EN Question:** What conventions does NetGuard's `/api/v1` REST API follow for response envelopes, pagination, HTTP status codes, and error handling?

**TH Answer:**
1. **Standard Response Envelopes (`schemas/common.py`):**
   - Single resource: `ApiResponse[T]` -> `{"data": ...}`
   - List resource: `PaginatedResponse[T]` -> `{"data": [...], "meta": {"total", "page", "per_page", "total_pages"}}`
   - Error response: `ErrorResponse` -> `{"error": {"code", "message", "details": [...]}}`
2. **Semantic HTTP Status Codes:** `201 Created` พร้อม Header `Location` เมื่อสร้าง resource (`devices`, `jobs`, `scopes`, `assessments`), `204 No Content` เมื่อ `DELETE`, `403` เมื่อผิด `ScopeGuard`, `404` ไม่พบ resource, `409` ข้อมูลซ้ำหรือ target lock ชนกัน, `422` validation error, `429` rate limit, `504` timeout
3. **Centralized Exception Handling (`core/exceptions.py`):** แปลง `NetGuardError`, `RequestValidationError` และ Unexpected `Exception` (`500`) ให้เป็น JSON Envelope เดียวกันทุก Endpoint

**EN Answer:**
1. **Uniform Envelopes (`schemas/common.py`):** Single items return `ApiResponse[T]` (`{"data": ...}`), collections return `PaginatedResponse[T]` (`{"data": [...], "meta": {...}}`), and all errors return `{"error": {"code", "message", "details": [...]}}`.
2. **Semantic Status Codes:** `201` with `Location` header on creations, `204` on deletes, `403` for `ScopeGuard` rejections, `404` missing resources, `409` duplicate IP/active target lock conflicts, `422` validation errors, `429` rate limit, and `504` assessment timeouts.
3. **Global Exception Handlers (`core/exceptions.py`):** Unifies `NetGuardError`, Pydantic `RequestValidationError`, and unhandled `500` errors without leaking stack traces.

---

## 11. Database Design

### Q19
- **TH Question:** อธิบายโครงสร้างฐานข้อมูลทั้ง 10 ตารางของ NetGuard และการจัดการ Foreign Key / Cascade Rules
- **EN Question:** Explain NetGuard's 10-table relational database design and its foreign key / cascade rules.

**TH Answer:**
ฐานข้อมูลมี 10 ตาราง (`backend/app/models/*.py`):
- **Core Inventory & Monitoring:** `devices`, `monitoring_jobs`, `monitoring_results`
- **Scope & Assessment:** `authorized_scopes`, `assessments`, `assessment_results`, `security_findings`
- **Governance & Operations:** `alerts`, `settings`, `audit_logs`
- **Cascade Design:**
  - ลบ `Device` -> `CASCADE` ลบ `monitoring_jobs`, `monitoring_results`, `security_findings`, `alerts` เพื่อไม่ให้มี Orphan telemetry
  - ลบ `Assessment` -> `CASCADE` ลบ `assessment_results` แต่ตาราง `security_findings` และ `alerts` ใช้ `ondelete="SET NULL"` บน `assessment_id` และ `authorized_scopes` ใช้ `SET NULL` บน `assessments.scope_id` เพื่อเก็บรักษาประวัติการตรวจสอบย้อนหลัง (Audit/Triage history) ไว้แม้ลบ Scope หรือ Assessment run เก่า

**EN Answer:**
The schema comprises 10 tables (`backend/app/models/*.py`): `devices`, `monitoring_jobs`, `monitoring_results`, `authorized_scopes`, `assessments`, `assessment_results`, `security_findings`, `alerts`, `settings`, and `audit_logs`.
- **Cascade Rules:** Deleting a `Device` cascades to its `monitoring_jobs`, `monitoring_results`, `security_findings`, and `alerts`. Deleting an `Assessment` cascades to `assessment_results`, whereas `security_findings.assessment_id`, `alerts.assessment_id`, `monitoring_results.job_id`, and `assessments.scope_id` use `ondelete="SET NULL"` to preserve operational triage and compliance history.

---

### Q20
- **TH Question:** NetGuard ออกแบบ Database Layer ให้เริ่มจาก SQLite แต่ย้ายไป PostgreSQL ได้ในอนาคตอย่างไร?
- **EN Question:** How is NetGuard's database layer designed to run on SQLite locally while remaining portable to PostgreSQL?

**TH Answer:**
ใน `backend/app/core/database.py` และ `backend/app/models/*.py`:
1. ใช้ SQLAlchemy 2.x ORM, Standard column types (`Integer`, `String`, `Float`, `Boolean`, `Text`, `DateTime(timezone=True)`), และ Explicit `CheckConstraint`/`Index` ไม่ใช้ SQLite-only syntax ใน Models
2. `create_engine_from_url(url)` ตรวจ `url.startswith("sqlite")` เพื่อใส่ `check_same_thread=False` และ SQLite PRAGMAs (`PRAGMA foreign_keys=ON`, `PRAGMA journal_mode=WAL`) เฉพาะตอนใช้ SQLite เท่านั้น และเปิด `pool_pre_ping=True` เมื่อใช้ DB อื่นอย่าง PostgreSQL

**EN Answer:**
In `backend/app/core/database.py` and `backend/app/models/*.py`:
1. Models rely strictly on portable SQLAlchemy 2.x column types (including `DateTime(timezone=True)`) and explicit constraints/indexes without vendor-specific SQL in ORM definitions.
2. `create_engine_from_url(url)` conditionally applies `check_same_thread=False` and SQLite PRAGMAs (`foreign_keys=ON`, `journal_mode=WAL`) only when `url.startswith("sqlite")`, enabling `pool_pre_ping=True` for external engines like PostgreSQL.

---

## 12. Security Scope / Allowlist

### Q21
- **TH Question:** `ScopeGuard` ป้องกันการสแกนเป้าหมายที่ไม่ได้รับอนุญาตอย่างไร และทำไมการกรองแค่ฝั่ง Frontend ไม่เพียงพอ?
- **EN Question:** How does `ScopeGuard` prevent unauthorized scanning, and why is frontend-only validation insufficient?

**TH Answer:**
Frontend สามารถถูก Bypass ได้ง่ายด้วย `curl`, Postman หรือ DevTools ดังนั้น NetGuard บังคับ `ScopeGuard` (`backend/app/core/scope_guard.py`) **ฝั่ง Server ก่อนรัน Monitoring (real mode), Discovery, Port Scan, และ Import Devices ทุกครั้ง**:
1. Hard-block (`403`): IPv6, Public/Global IPs (`network.is_global`), Multicast, Link-local (`169.254.0.0/16`), Unspecified (`0.0.0.0/8`), Reserved
2. Mode isolation: `demo_mode=True` อนุญาตเฉพาะ RFC 5737 (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`), `demo_mode=False` อนุญาตเฉพาะ RFC 1918 + Loopback (`127.0.0.0/8`)
3. Explicit Allowlist: **ไม่มี Auto-allow สำหรับ Private IP** ต้องมี `AuthorizedScope` ที่ `is_active=True` และ `is_demo_scope == demo_mode` ครอบคลุมเป้าหมายก่อนเสมอ
4. Blast radius cap: จำกัดสูงสุด `/24` (`256` addresses) และ `max_hosts_per_run = 64` พร้อมบันทึก `AuditLog(status="blocked")` ทุกครั้งที่ถูกปฏิเสธ

**EN Answer:**
Frontend validation can be trivially bypassed via `curl` or direct HTTP requests, so NetGuard enforces `ScopeGuard` (`backend/app/core/scope_guard.py`) **server-side prior to every real-mode probe, discovery, port scan, and device import**:
1. Hard-blocks (`403`): IPv6, public/global IPs, multicast, link-local, unspecified, and reserved ranges.
2. Mode isolation: `demo_mode=True` permits only RFC 5737 documentation ranges; `demo_mode=False` permits only RFC 1918 private ranges and loopback (`127.0.0.0/8`).
3. Explicit allowlist: Private IPs are **not** auto-allowed; an active `AuthorizedScope` matching the current mode must cover the target subnet.
4. Blast radius caps: Max `/24` subnet and `max_hosts_per_run = 64`, with every rejection recorded in `audit_logs` (`status="blocked"`).

---

### Q22
- **TH Question:** ถ้าเกิดเหตุการณ์ที่ผู้ใช้พยายามสแกน Public IP เช่น `8.8.8.8` ด้วย `/api/v1/assessments/port-scan` ลำดับเหตุการณ์ในระบบจะเป็นอย่างไร?
- **EN Question:** If a user attempts to port-scan a public IP like `8.8.8.8` via `/api/v1/assessments/port-scan`, what exact sequence occurs in NetGuard?

**TH Answer:**
1. `assessment_service.run_port_scan()` เรียก `AssessmentEngine.run_assessment()`
2. `ScopeGuard.authorize_target("8.8.8.8", ...)` ทำงาน **ก่อน** `check_rate_limit()` และ `target_lock()` และตรวจพบ `network.is_global == True` -> โยน `ScopeNotAuthorizedError` (`code="SCOPE_BLOCKED_RANGE"`, `status_code=403`)
3. `assessment_service.py` จับ Exception -> เรียก `_persist_assessment_error_audit(..., action="assessment.port_scan", outcome="rejected")` -> บันทึกแถวลง `audit_logs` (`status="blocked"`) และ Commit
4. Global exception handler คืน HTTP `403` พร้อม JSON Envelope `{"error": {"code": "SCOPE_BLOCKED_RANGE", ...}}` โดยไม่มี Packet ใดถูกส่งออกจากเครื่อง

**EN Answer:**
1. `assessment_service.run_port_scan()` calls `AssessmentEngine.run_assessment()`.
2. `ScopeGuard.authorize_target("8.8.8.8", ...)` runs **before** rate limiting and target locking, detects `network.is_global == True`, and raises `ScopeNotAuthorizedError` (`SCOPE_BLOCKED_RANGE`, HTTP `403`).
3. `assessment_service.py` catches it, persists an `AuditLog` entry (`action="assessment.port_scan"`, `status="blocked"`), and commits.
4. The global exception handler returns HTTP `403` with the standard error envelope, with zero network packets transmitted.

---

## 13. False Positives

### Q23
- **TH Question:** NetGuard ลดปัญหา False Positives และป้องกันการตีความผลเกินจริงทั้งในฝั่ง Monitoring และ Security Assessment อย่างไร?
- **EN Question:** How does NetGuard reduce false positives and prevent over-interpretation of results in both Monitoring and Security Assessment?

**TH Answer:**
1. **ฝั่ง Monitoring (`monitoring_failed` vs `offline`):** แยก Local probe errors (เช่น ไม่มี `ping` binary หรือ OS socket error) ออกจาก target outage ไม่ตั้ง `device.status = "offline"` และไม่นำ `monitoring_failed` มาคิดค่า Availability %
2. **ฝั่ง Security Assessment (`expected_services` Baseline):** `risk_rules.py` นำ `expected_services_json` ของ `AuthorizedScope` มาเทียบก่อนเสมอ พอร์ตที่อยู่ใน Baseline (เช่น `22/ssh`, `443/https` ใน Demo Lab) จะถูกจัดเป็น `AUTHORIZED_BASELINE_SERVICE` (`severity="informational"`) และ **ไม่ถูกยิงเป็น Alert**
3. **Human Triage & Honest Risk Note:** ตาราง `security_findings` รองรับสถานะ `false_positive` และ `acknowledged` เพื่อบันทึกการคัดกรองของผู้ดูแล และทุก Finding แนบ `DEFAULT_ASSESSMENT_RISK_NOTE` เตือนว่า Open port ไม่ใช่หลักฐานยืนยัน Exploitable vulnerability

**EN Answer:**
1. **Monitoring (`monitoring_failed` vs `offline`):** Local probe tool failures do not mark a device `offline` and are excluded from availability percentages.
2. **Assessment (`expected_services` baseline):** `risk_rules.py` evaluates observations against the scope's `expected_services_json` first; expected services are classified as `AUTHORIZED_BASELINE_SERVICE` (`informational`) and suppressed from alerting.
3. **Human Triage & Risk Notes:** `SecurityFinding` supports a `false_positive` triage status, and non-baseline findings carry `DEFAULT_ASSESSMENT_RISK_NOTE` explicitly stating that an open port indicates reachability, not confirmed exploitability.

---

## 14. Alert Deduplication

### Q24
- **TH Question:** กลไก Alert Deduplication ของ NetGuard ทำงานอย่างไรเพื่อลด Alert Fatigue?
- **EN Question:** How does NetGuard's alert deduplication mechanism prevent alert fatigue?

**TH Answer:**
ใน `alert_service.py::trigger_alert()` และ `alert_repository.py::find_active_by_dedup_key()`:
1. สร้างคีย์เฉพาะ `dedup_key = f"{alert_type}:{scope_part}:{dedup_qualifier}"` (เช่น `high_latency:4:latency` หรือ `unexpected_service:4:192.0.2.20:23`)
2. ค้นหา `Alert` ที่มี `dedup_key` ตรงกัน **และมี `status IN ("new", "acknowledged")`**
3. ถ้าพบแถวเดิม: ไม่ Insert แถวใหม่ แต่เพิ่ม `occurrence_count += 1`, อัปเดต `last_triggered_at`, `metric_value`, และ `message`
4. ถ้า Alert เก่าถูกกด `resolved` แล้ว แล้วปัญหาเดิมกลับมาเกิดอีก ระบบจึงค่อยเปิด Alert ใบใหม่ (`occurrence_count = 1`) บน UI มี Badge แสดง `Occurrences: N` ให้ผู้ดูแลเห็นความถี่ของปัญหาได้ทันที

**EN Answer:**
In `alert_service.py::trigger_alert()` and `alert_repository.py::find_active_by_dedup_key()`:
1. A deterministic key `dedup_key = f"{alert_type}:{scope_part}:{dedup_qualifier}"` is generated (e.g., `high_latency:4:latency`).
2. The repository queries for an existing `Alert` with the same `dedup_key` whose `status` is `new` or `acknowledged`.
3. If found, no duplicate row is created; instead `occurrence_count` is incremented and `last_triggered_at`/`metric_value` are updated.
4. Once an operator marks the alert `resolved`, a future recurrence creates a fresh alert row. The UI surfaces `occurrence_count` directly on `AlertsPage` and `OverviewPage`.

---

## 15. Docker

### Q25
- **TH Question:** สถาปัตยกรรม Docker ของ NetGuard ออกแบบให้ Secure และพร้อมใช้งานจริงอย่างไร และสถานะบนเครื่อง Local ปัจจุบันเป็นอย่างไร?
- **EN Question:** How is NetGuard's Docker setup designed for security and reliability, and what is its current status on the local machine?

**TH Answer:**
- **Design:** แยก 2 Containers (`backend` จาก `python:3.12-slim` พร้อม `iputils-ping` + `nmap` และ `HEALTHCHECK` ที่ `/api/v1/health`; `frontend` multi-stage `node:24-alpine` -> `nginx:1.27-alpine` proxy `/api/` ไป `backend:8000`)
- **Security Hardening:** รัน Backend ด้วย Non-root user (`netguard`), Bind port บน Host เฉพาะ `127.0.0.1` (`127.0.0.1:8000:8000`, `127.0.0.1:5173:80`), และเก็บ SQLite ใน Named volume `netguard_data:/data`
- **Honest Local Status:** บนเครื่อง Windows Local ปัจจุบัน **Docker Desktop ยังรอสิทธิ์ Admin UAC เพื่อติดตั้ง** เช่นเดียวกับ Nmap จึงยังไม่ได้รัน `docker compose up` แบบ Live บนเครื่องนี้ (สามารถตรวจสอบ Build บน GitHub Actions CI ได้)

**EN Answer:**
- **Design:** Two services—`backend` (`python:3.12-slim` with `iputils-ping`, `nmap`, and `/api/v1/health` `HEALTHCHECK`) and `frontend` (multi-stage `node:24-alpine` build served by `nginx:1.27-alpine` proxying `/api/` to `backend:8000`).
- **Security Hardening:** Non-root container user (`netguard`), host ports bound strictly to `127.0.0.1`, and persistent SQLite storage in named volume `netguard_data:/data`.
- **Honest Local Status:** Docker Desktop (along with Nmap) is currently **pending Windows Admin UAC installation** on this local host, so live `docker compose up` has not yet been executed locally.

---

## 16. Testing

### Q26
- **TH Question:** NetGuard มีการทดสอบอัตโนมัติ (Automated Testing) กี่ระดับ และมีผลลัพธ์ที่ตรวจสอบแล้วอย่างไรบ้าง?
- **EN Question:** What levels of automated testing exist in NetGuard, and what are the verified results?

**TH Answer:**
1. **Backend Unit & API Integration Tests (`backend/tests/` — `pytest`):** ทดสอบทั้งหมด **34 test cases ผ่าน 34/34** ครอบคลุม CRUD, `ScopeGuard` (`403`/`422`), ICMP/TCP/Demo probes, `monitoring_failed` isolation, Alert deduplication, Assessment `504` timeout & `429` rate limit, Risk rules, CSV formula sanitization, 8-section Reports, และ SQLite persistence ข้าม `engine.dispose()` โดยใช้ไฟล์ SQLite ชั่วคราวแยกต่อ Test (`conftest.py`)
2. **Frontend Component & Interaction Tests (`frontend/src/__tests__/` — `Vitest` + React Testing Library):** **4 ไฟล์, 5 test cases ผ่านทั้งหมด** พร้อม `tsc --noEmit` (0 errors) และ `vite build` ผ่านเรียบร้อย โดย Mock `apiClient` เพื่อตรวจ UI behavior ของ `OverviewPage`, `DevicesPage`, `AlertsPage`, และ `ReportsPage`

**EN Answer:**
1. **Backend Unit & API Integration Tests (`backend/tests/` — `pytest`):** **34/34 tests passing** across 9 test files, using isolated temporary SQLite databases per test (`conftest.py`) to verify CRUD, `ScopeGuard`, ICMP/TCP/Demo probes, `monitoring_failed` handling, alert deduplication, `504` timeouts, `429` rate limiting, risk rules, CSV sanitization, 8-section reports, and SQLite persistence.
2. **Frontend Component Tests (`frontend/src/__tests__/` — `Vitest` + React Testing Library):** **4 test files, 5/5 tests passing**, alongside zero-error `tsc --noEmit` and clean `vite build`, mocking `apiClient` to verify `OverviewPage`, `DevicesPage`, `AlertsPage`, and `ReportsPage`.

---

## 17. Modular Architecture

### Q27
- **TH Question:** การแบ่ง Backend เป็น 9-Layer Modular Monolith ช่วยแก้ปัญหาอะไรในการพัฒนาและการทดสอบ?
- **EN Question:** How does the 9-Layer Modular Monolith architecture improve development and testability in NetGuard?

**TH Answer:**
1. **Decoupled Engines (`monitoring/*`, `assessment/*`):** `MonitoringEngine` และ `AssessmentEngine` รับ Runner callbacks (`icmp_runner`, `tcp_runner`, `nmap_runner`, `demo_runner`) ผ่าน Dependency Injection ใน `__init__` ทำให้ทดสอบ Orchestration, `ScopeGuard`, Timeout และ Alert triggers ได้เร็วและแม่นยำโดยไม่ต้องยิง Network จริง
2. **Thin Routers (`api/v1/*`) & Repositories (`repositories/*`):** แยก HTTP transport ออกจาก Business logic (`services/*`) และ SQL queries (`repositories/*`) ทำให้ `MonitoringScheduler` และ API routes เรียกใช้ `monitoring_service.run_monitoring_cycle()` ตัวเดียวกันได้โดยไม่ Duplicate logic

**EN Answer:**
1. **Pluggable Engines (`monitoring/*`, `assessment/*`):** `MonitoringEngine` and `AssessmentEngine` accept injectable runner callables in `__init__`, making it trivial to test `ScopeGuard`, timeouts, and classification logic without real network traffic.
2. **Thin Routers & Repositories:** Separating HTTP routing (`api/v1/*`), orchestration (`services/*`), and SQLAlchemy queries (`repositories/*`) allows both HTTP endpoints and the background `MonitoringScheduler` to share identical business logic with zero duplication.

---

## 18. Project Limitations

### Q28
- **TH Question:** ข้อจำกัดสำคัญที่สุดของ NetGuard MVP ที่ต้องบอกผู้ใช้งานและผู้สัมภาษณ์อย่างตรงไปตรงมามีอะไรบ้าง?
- **EN Question:** What are the most important honest limitations of the NetGuard MVP that must be communicated to users and interviewers?

**TH Answer:**
อ้างอิงจาก `docs/LIMITATIONS.md`:
1. **No Authentication / RBAC in MVP:** ระบบยังไม่มี Login/JWT/RBAC จึงผูก `APP_HOST=127.0.0.1` เพื่อใช้บน Localhost เท่านั้น ห้าม Expose ออก Public Internet โดยไม่มี Reverse Proxy + Auth
2. **Non-Offensive & No Authenticated Host Audit:** พบพอร์ตเปิด = หลักฐานเชิงสังเกตการณ์ ไม่ใช่ Proof ของช่องโหว่ที่เจาะได้ และไม่ได้ใช้ SSH/WinRM เข้าไปตรวจ Package/CVE ภายในเครื่อง
3. **`tcp_socket` Fallback Limitations:** เมื่อไม่มี `nmap` จะสแกนเฉพาะ TCP Connect บนพอร์ตที่กำหนด ไม่สามารถทำ Service Version Fingerprinting หรือสแกน UDP ได้
4. **Local Host Tooling Pending:** เครื่อง Windows ปัจจุบันยังไม่ได้ติดตั้ง `nmap` และ `docker` (รอ Admin UAC) ดังนั้นโหมด Lab จริงบนเครื่องนี้จึงใช้ `tcp_socket` fallback และ `icmp_probe` แทน

**EN Answer:**
Per `docs/LIMITATIONS.md`:
1. **No Authentication / RBAC in MVP:** NetGuard has no user login or RBAC yet, so it binds to `127.0.0.1` for local-only use and must not be exposed publicly without an authenticating reverse proxy.
2. **Observational Only / No Credentialed Audit:** Open ports indicate reachability, not confirmed exploitability, and NetGuard performs no local OS/package CVE inspection via SSH/WinRM.
3. **`tcp_socket` Fallback Limits:** Without `nmap`, the fallback performs TCP connect checks on curated ports only—no deep version fingerprinting or UDP scanning.
4. **Local Tooling Status:** On the current Windows machine, `nmap` and `docker` await Admin UAC installation, so `detect_nmap_path()` accurately returns `None` and falls back to `tcp_socket`.

---

### Q29
- **TH Question:** หากต้องพัฒนาต่อยอด NetGuard เป็น Production Platform สำหรับองค์กร จะปรับปรุงส่วนใดบ้าง?
- **EN Question:** If you were to evolve NetGuard into an organization-ready production platform, what upgrades would you prioritize?

**TH Answer:**
1. **Authentication & RBAC:** เพิ่ม OAuth2/JWT + Role (`viewer`, `operator`, `admin`) ก่อนเปิดใช้งานข้ามเครือข่าย
2. **PostgreSQL + Alembic Migrations:** เปลี่ยน `DATABASE_URL` ไปใช้ PostgreSQL พร้อม Alembic สำหรับ Schema versioning แทน `Base.metadata.create_all()`
3. **External Distributed Workers:** ย้าย `MonitoringScheduler` และ `AssessmentEngine` ไปรันบน Worker แยก (เช่น Redis/Queue) เพื่อรองรับอุปกรณ์หลายพันเครื่องและ Multi-subnet probes

**EN Answer:**
1. **Authentication & RBAC:** Add JWT/OAuth2 authentication and role-based access control (`viewer`, `operator`, `admin`) before exposing beyond localhost.
2. **PostgreSQL + Alembic Migrations:** Switch `DATABASE_URL` to PostgreSQL and manage schema evolution with Alembic instead of `create_all()`.
3. **Distributed Workers:** Decouple `MonitoringScheduler` and `AssessmentEngine` into external worker processes backed by a queue to scale across thousands of devices and segmented VLANs.

---

## 19. Personal Contribution

### Q30
- **TH Question:** คุณได้ออกแบบ ตัดสินใจทางเทคนิค และรับผิดชอบส่วนใดในโปรเจกต์ NetGuard บ้าง และคุณเรียนรู้อะไรจากการสร้างระบบนี้?
- **EN Question:** What were your architectural decisions and contributions in building NetGuard, and what key lessons did you learn?

**TH Answer:**
*(หมายเหตุ: เจ้าของโปรเจกต์ควรทบทวนและปรับคำตอบนี้ให้สะท้อนประสบการณ์จริงของตนเองผ่าน `docs/CODE_WALKTHROUGH_TH.md` ก่อนสัมภาษณ์)*
- **สถาปัตยกรรมและความปลอดภัย:** ออกแบบ 9-Layer Modular Monolith บน FastAPI + SQLAlchemy 2.x + React/TypeScript โดยยึดหลัก Safety-by-Default (`DEMO_MODE=true` บน RFC 5737, `ScopeGuard` server-side allowlist, non-offensive Nmap `-sT -sV -Pn` พร้อม `shell=False`, และ Immutable `AuditLog`)
- **ความน่าเชื่อถือของ Telemetry:** แก้ปัญหา False Positives ด้วยการแยก `monitoring_failed` ออกจาก `offline` และทำ Alert Deduplication ด้วย `dedup_key` + `occurrence_count`
- **บทเรียนสำคัญ:** ระบบ Network Security Tooling ที่ดีไม่ได้วัดที่ความสามารถในการสแกนให้แรงที่สุด แต่วัดที่การจำกัดขอบเขตให้ปลอดภัย (Blast Radius Control), การแยก Error ของตัววัดออกจากปัญหาของเป้าหมาย, และการรายงานข้อจำกัดอย่างซื่อสัตย์ (Honest Engineering)

**EN Answer:**
*(Note: As the project owner, walk through `docs/CODE_WALKTHROUGH_TH.md` to internalize every detail and adapt this summary in your own words before interviews.)*
- **Architecture & Safety Design:** Built a 9-layer modular monolith using FastAPI, SQLAlchemy 2.x, and React/TypeScript with safety-by-default controls (`DEMO_MODE=true` on RFC 5737, server-side `ScopeGuard` allowlists, non-offensive Nmap `-sT -sV -Pn` with `shell=False`, and immutable `AuditLog` records).
- **Telemetry Reliability:** Prevented false downtime alerts by isolating `monitoring_failed` from `offline` and reduced alert noise via `dedup_key`-based deduplication (`occurrence_count`).
- **Key Takeaway:** Effective network monitoring and security assessment tools are defined not by aggressive scanning, but by strict blast-radius containment, clean separation between probe failures and target outages, and honest communication of technical limitations.
