export interface PaginationMeta {
  total: number
  page: number
  per_page: number
  total_pages: number
}

export interface ApiResponse<T> {
  data: T
}

export interface PaginatedResponse<T> {
  data: T[]
  meta: PaginationMeta
}

export interface ApiErrorDetail {
  field?: string | null
  message: string
  code?: string | null
}

export interface ApiErrorPayload {
  code: string
  message: string
  details?: ApiErrorDetail[] | unknown
}

export interface ApiErrorEnvelope {
  error: ApiErrorPayload
}

export interface HealthStatus {
  status: string
  database: string
  demo_mode: boolean
  nmap_available: boolean
  nmap_path: string | null
  scheduler_running: boolean
  version: string
  environment: string
}

export type DeviceType =
  | 'router'
  | 'switch'
  | 'access_point'
  | 'server'
  | 'computer'
  | 'workstation'
  | 'unknown'

export type DeviceStatus = 'online' | 'degraded' | 'offline' | 'unknown'

export interface Device {
  id: number
  name: string
  ip_address: string
  hostname: string | null
  mac_address: string | null
  device_type: DeviceType
  environment: string | null
  os_guess: string | null
  vendor: string | null
  location: string | null
  description: string | null
  tags: string[]
  status: DeviceStatus
  is_monitored: boolean
  is_demo: boolean
  last_seen_at: string | null
  last_latency_ms: number | null
  last_packet_loss_pct: number | null
  created_at: string
  updated_at: string
}

export interface DeviceCreate {
  name: string
  ip_address: string
  hostname?: string | null
  mac_address?: string | null
  device_type: DeviceType
  environment?: string | null
  os_guess?: string | null
  vendor?: string | null
  location?: string | null
  description?: string | null
  tags?: string[]
  is_monitored?: boolean
}

export type DeviceUpdate = Partial<DeviceCreate>

export interface MonitoringSummary {
  total_devices: number
  online_devices: number
  degraded_devices: number
  offline_devices: number
  unknown_devices: number
  average_latency_ms: number | null
  average_packet_loss_pct: number | null
  network_availability_pct: number | null
  active_alerts_count: number
  open_findings_count: number
  demo_mode: boolean
  last_updated_at: string | null
}

export type ProbeMethod = 'icmp' | 'tcp' | 'demo'

export type MonitoringResultStatus =
  | 'online'
  | 'degraded'
  | 'offline'
  | 'monitoring_failed'
  | 'unknown'

export interface MonitoringRunRequest {
  device_ids?: number[]
  probe_method?: ProbeMethod
  probe_port?: number | null
  job_id?: number | null
}

export interface MonitoringResult {
  id: number
  device_id: number
  device_name?: string | null
  device_ip?: string | null
  ip_address?: string | null
  job_id: number | null
  status: MonitoringResultStatus
  probe_method: ProbeMethod
  latency_ms: number | null
  min_latency_ms: number | null
  max_latency_ms: number | null
  jitter_ms?: number | null
  packet_loss_pct: number
  packets_sent?: number
  packets_received?: number
  error_message: string | null
  is_demo: boolean
  checked_at: string
}

export interface MonitoringRunResponse {
  checked_count: number
  results: MonitoringResult[]
  alerts_triggered: number
  demo_mode: boolean
  checked_at: string
}

export type MonitoringJobLastStatus = 'idle' | 'running' | 'completed' | 'failed' | 'partial'

export interface MonitoringJob {
  id: number
  name: string
  target: string
  device_id?: number | null
  probe_method: ProbeMethod
  probe_port?: number | null
  interval_seconds: number
  is_active: boolean
  is_demo: boolean
  last_status: MonitoringJobLastStatus
  last_error: string | null
  last_run_at: string | null
  next_run_at: string | null
  created_at: string
  updated_at: string
}

export interface MonitoringJobCreate {
  name: string
  target: string
  device_id?: number | null
  probe_method?: ProbeMethod
  probe_port?: number | null
  interval_seconds?: number
  is_active?: boolean
}

export type MonitoringJobUpdate = Partial<MonitoringJobCreate>

export interface OverviewSeriesPoint {
  checked_at: string
  avg_latency_ms: number | null
  packet_loss_pct: number | null
  availability_pct: number | null
  online_count: number
  offline_count: number
}

export interface OverviewMetrics {
  availability_pct: number | null
  avg_latency_ms: number | null
  min_latency_ms: number | null
  max_latency_ms: number | null
  avg_packet_loss_pct: number | null
  total_samples: number
  observable_samples: number
  monitoring_failed_samples: number
  series: OverviewSeriesPoint[]
}

export interface DeviceSeriesPoint {
  checked_at: string
  status: MonitoringResultStatus
  latency_ms: number | null
  min_latency_ms: number | null
  max_latency_ms: number | null
  packet_loss_pct: number
}

export interface DeviceMetrics {
  device_id: number
  device_name: string
  ip_address: string
  availability_pct: number | null
  avg_latency_ms: number | null
  min_latency_ms: number | null
  max_latency_ms: number | null
  avg_packet_loss_pct: number | null
  total_samples: number
  observable_samples: number
  monitoring_failed_samples: number
  series: DeviceSeriesPoint[]
}

export interface DiscoveredHost {
  ip_address: string
  hostname: string | null
  mac_address: string | null
  status: string
  latency_ms: number | null
  already_in_inventory: boolean
}

export interface AssessmentResultItem {
  id: number
  assessment_id: number
  device_id?: number | null
  host_ip?: string
  ip_address?: string
  port: number | null
  protocol: string
  state: string
  service_name: string | null
  service_version?: string | null
  product?: string | null
  version?: string | null
  banner?: string | null
  latency_ms?: number | null
  extra_info?: string | null
}

export type FindingSeverity = 'critical' | 'high' | 'medium' | 'low' | 'informational' | 'info'

export type FindingStatus = 'open' | 'acknowledged' | 'resolved' | 'false_positive'

export interface SecurityFinding {
  id: number
  assessment_id: number | null
  device_id: number | null
  device_name?: string | null
  host_ip?: string | null
  ip_address?: string | null
  port: number | null
  protocol: string | null
  service_name: string | null
  rule_id?: string | null
  category?: string | null
  title: string
  severity: FindingSeverity
  status: FindingStatus
  description?: string | null
  evidence: string | null
  classification_reason: string | null
  remediation: string | null
  risk_note: string | null
  is_demo: boolean
  detected_at?: string | null
  resolved_at?: string | null
  created_at?: string
  updated_at: string
}

export interface Assessment {
  id: number
  assessment_type?: string
  target_spec: string
  engine: string
  status: string
  is_demo: boolean
  hosts_total: number
  hosts_scanned: number
  open_ports_count: number
  findings_count: number
  limitations_note: string | null
  discovered_hosts: DiscoveredHost[]
  results: AssessmentResultItem[]
  findings: SecurityFinding[]
  created_at: string
  completed_at: string | null
}

export interface DiscoveryRequest {
  target_cidr: string
  timeout_seconds?: number
}

export type ScanProfile = 'top_ports' | 'common_web' | 'custom'

export interface PortScanRequest {
  target_spec: string
  device_id?: number | null
  profile?: ScanProfile
  ports?: number[]
  timeout_seconds?: number
}

export interface ImportHostItem {
  ip_address: string
  name?: string | null
  hostname?: string | null
  mac_address?: string | null
  device_type?: DeviceType
}

export interface ImportDevicesResponse {
  imported_count: number
  skipped_count: number
  devices: Device[]
}

export type AlertStatus = 'new' | 'acknowledged' | 'resolved'

export interface AlertItem {
  id: number
  device_id: number | null
  device_name?: string | null
  device_ip?: string | null
  ip_address?: string | null
  assessment_id: number | null
  alert_type: string
  severity: string
  status: AlertStatus
  title: string
  message: string
  dedup_key: string
  occurrence_count: number
  metric_value: number | null
  threshold_value: number | null
  first_triggered_at: string
  last_triggered_at: string
  acknowledged_by: string | null
  acknowledged_at: string | null
  resolved_at: string | null
  is_demo: boolean
  created_at: string
}

export interface ReportSummary {
  title: string
  generated_at: string
  demo_mode: boolean
  monitoring_period: {
    start_time?: string | null
    end_time?: string | null
    label?: string | null
  }
  authorized_scopes: Array<{
    id?: number
    name?: string
    cidr?: string
    is_active?: boolean
    is_demo_scope?: boolean
    max_hosts?: number
  }>
  device_inventory_summary: Record<string, unknown>
  availability_summary: Record<string, unknown>
  performance_metrics: Record<string, unknown>
  security_findings_summary: Record<string, unknown>
  findings: SecurityFinding[]
  active_alerts_summary: Record<string, unknown>
  recommended_improvements: string[]
  limitations: string[]
}

export interface AppSettings {
  monitoring_interval_seconds: number
  latency_threshold_ms: number
  packet_loss_threshold_pct: number
  demo_mode: boolean
  report_title: string
  report_include_limitations: boolean
}

export interface AuthorizedScope {
  id: number
  name: string
  cidr: string
  description: string | null
  max_hosts: number
  expected_services: string[]
  is_active: boolean
  is_demo_scope: boolean
  created_at: string
  updated_at: string
}

export interface AuthorizedScopeCreate {
  name: string
  cidr: string
  description?: string | null
  max_hosts?: number
  expected_services?: string[]
  is_active?: boolean
  is_demo_scope?: boolean
}

export type AuthorizedScopeUpdate = Partial<AuthorizedScopeCreate>

export interface AuditLog {
  id: number
  actor: string
  source_ip?: string | null
  action: string
  resource_type: string
  resource_id: string | null
  status: string
  outcome?: string
  details: Record<string, unknown>
  created_at: string
}
