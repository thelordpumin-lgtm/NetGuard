import type {
  AlertItem,
  ApiErrorDetail,
  ApiErrorEnvelope,
  ApiResponse,
  AppSettings,
  Assessment,
  AuditLog,
  AuthorizedScope,
  AuthorizedScopeCreate,
  AuthorizedScopeUpdate,
  Device,
  DeviceCreate,
  DeviceMetrics,
  DeviceUpdate,
  DiscoveryRequest,
  FindingStatus,
  HealthStatus,
  ImportDevicesResponse,
  ImportHostItem,
  MonitoringJob,
  MonitoringJobCreate,
  MonitoringJobUpdate,
  MonitoringResult,
  MonitoringRunRequest,
  MonitoringRunResponse,
  MonitoringSummary,
  OverviewMetrics,
  PaginatedResponse,
  PortScanRequest,
  ReportSummary,
  SecurityFinding,
} from '../types/api'

const API_BASE = '/api/v1'

export class ApiClientError extends Error {
  readonly status: number
  readonly code: string
  readonly details?: ApiErrorDetail[] | unknown

  constructor(
    status: number,
    code: string,
    message: string,
    details?: ApiErrorDetail[] | unknown,
  ) {
    super(message)
    this.name = 'ApiClientError'
    this.status = status
    this.code = code
    this.details = details
  }
}

function buildQuery(params?: Record<string, string | number | boolean | undefined | null>): string {
  if (!params) return ''
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') {
      search.set(key, String(value))
    }
  }
  const qs = search.toString()
  return qs ? `?${qs}` : ''
}

async function parseErrorResponse(res: Response): Promise<ApiClientError> {
  const contentType = res.headers.get('content-type') || ''
  if (contentType.includes('application/json')) {
    try {
      const json = (await res.json()) as Partial<ApiErrorEnvelope> & { detail?: string }
      if (json?.error) {
        return new ApiClientError(
          res.status,
          json.error.code || `HTTP_${res.status}`,
          json.error.message || `Request failed with status ${res.status}`,
          json.error.details,
        )
      }
      if (typeof json?.detail === 'string') {
        return new ApiClientError(res.status, `HTTP_${res.status}`, json.detail)
      }
    } catch {
      // fall through to generic error
    }
  }
  return new ApiClientError(
    res.status,
    `HTTP_${res.status}`,
    res.statusText || `Request failed with status ${res.status}`,
  )
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers)
  if (init?.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
  })
  if (!response.ok) {
    throw await parseErrorResponse(response)
  }
  if (response.status === 204) {
    return undefined as T
  }
  return (await response.json()) as T
}

export const apiClient = {
  // Health
  async getHealth(): Promise<HealthStatus> {
    const res = await requestJson<ApiResponse<HealthStatus>>('/health')
    return res.data
  },

  // Devices
  async listDevices(params?: {
    q?: string
    device_type?: string
    status?: string
    page?: number
    per_page?: number
  }): Promise<PaginatedResponse<Device>> {
    return requestJson<PaginatedResponse<Device>>(`/devices${buildQuery(params)}`)
  },

  async getDevice(id: number): Promise<Device> {
    const res = await requestJson<ApiResponse<Device>>(`/devices/${id}`)
    return res.data
  },

  async createDevice(payload: DeviceCreate): Promise<Device> {
    const res = await requestJson<ApiResponse<Device>>('/devices', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
    return res.data
  },

  async updateDevice(id: number, payload: DeviceUpdate): Promise<Device> {
    const res = await requestJson<ApiResponse<Device>>(`/devices/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
    return res.data
  },

  async deleteDevice(id: number): Promise<void> {
    await requestJson<void>(`/devices/${id}`, { method: 'DELETE' })
  },

  // Monitoring
  async getMonitoringSummary(): Promise<MonitoringSummary> {
    const res = await requestJson<ApiResponse<MonitoringSummary>>('/monitoring/summary')
    return res.data
  },

  async runMonitoring(payload: MonitoringRunRequest = {}): Promise<MonitoringRunResponse> {
    const res = await requestJson<ApiResponse<MonitoringRunResponse>>('/monitoring/run', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
    return res.data
  },

  async listMonitoringJobs(params?: {
    page?: number
    per_page?: number
  }): Promise<PaginatedResponse<MonitoringJob>> {
    return requestJson<PaginatedResponse<MonitoringJob>>(`/monitoring/jobs${buildQuery(params)}`)
  },

  async createMonitoringJob(payload: MonitoringJobCreate): Promise<MonitoringJob> {
    const res = await requestJson<ApiResponse<MonitoringJob>>('/monitoring/jobs', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
    return res.data
  },

  async updateMonitoringJob(id: number, payload: MonitoringJobUpdate): Promise<MonitoringJob> {
    const res = await requestJson<ApiResponse<MonitoringJob>>(`/monitoring/jobs/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
    return res.data
  },

  async deleteMonitoringJob(id: number): Promise<void> {
    await requestJson<void>(`/monitoring/jobs/${id}`, { method: 'DELETE' })
  },

  async listMonitoringResults(params?: {
    device_id?: number | string
    status?: string
    start_time?: string
    end_time?: string
    page?: number
    per_page?: number
  }): Promise<PaginatedResponse<MonitoringResult>> {
    return requestJson<PaginatedResponse<MonitoringResult>>(
      `/monitoring/results${buildQuery(params)}`,
    )
  },

  getMonitoringExportCsvUrl(params?: {
    device_id?: number | string
    status?: string
    start_time?: string
    end_time?: string
  }): string {
    return `${API_BASE}/monitoring/results/export.csv${buildQuery(params)}`
  },

  // Metrics
  async getOverviewMetrics(params?: {
    start_time?: string
    end_time?: string
    limit?: number
  }): Promise<OverviewMetrics> {
    const res = await requestJson<ApiResponse<OverviewMetrics>>(
      `/metrics/overview${buildQuery(params)}`,
    )
    return res.data
  },

  async getDeviceMetrics(
    deviceId: number,
    params?: { start_time?: string; end_time?: string; limit?: number },
  ): Promise<DeviceMetrics> {
    const res = await requestJson<ApiResponse<DeviceMetrics>>(
      `/metrics/devices/${deviceId}${buildQuery(params)}`,
    )
    return res.data
  },

  // Assessments
  async runDiscovery(payload: DiscoveryRequest): Promise<Assessment> {
    const res = await requestJson<ApiResponse<Assessment>>('/assessments/discovery', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
    return res.data
  },

  async runPortScan(payload: PortScanRequest): Promise<Assessment> {
    const res = await requestJson<ApiResponse<Assessment>>('/assessments/port-scan', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
    return res.data
  },

  async listAssessments(params?: {
    status?: string
    engine?: string
    page?: number
    per_page?: number
  }): Promise<PaginatedResponse<Assessment>> {
    return requestJson<PaginatedResponse<Assessment>>(`/assessments${buildQuery(params)}`)
  },

  async getAssessment(id: number): Promise<Assessment> {
    const res = await requestJson<ApiResponse<Assessment>>(`/assessments/${id}`)
    return res.data
  },

  async importDiscoveredDevices(
    assessmentId: number,
    hosts: ImportHostItem[],
  ): Promise<ImportDevicesResponse> {
    const res = await requestJson<ApiResponse<ImportDevicesResponse>>(
      `/assessments/${assessmentId}/import-devices`,
      {
        method: 'POST',
        body: JSON.stringify({ hosts }),
      },
    )
    return res.data
  },

  // Findings
  async listFindings(params?: {
    severity?: string
    status?: string
    device_id?: number | string
    assessment_id?: number | string
    page?: number
    per_page?: number
  }): Promise<PaginatedResponse<SecurityFinding>> {
    return requestJson<PaginatedResponse<SecurityFinding>>(`/findings${buildQuery(params)}`)
  },

  async getFinding(id: number): Promise<SecurityFinding> {
    const res = await requestJson<ApiResponse<SecurityFinding>>(`/findings/${id}`)
    return res.data
  },

  async updateFinding(
    id: number,
    payload: { status: FindingStatus; risk_note?: string | null },
  ): Promise<SecurityFinding> {
    const res = await requestJson<ApiResponse<SecurityFinding>>(`/findings/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
    return res.data
  },

  // Alerts
  async listAlerts(params?: {
    status?: string
    alert_type?: string
    severity?: string
    device_id?: number | string
    page?: number
    per_page?: number
  }): Promise<PaginatedResponse<AlertItem>> {
    return requestJson<PaginatedResponse<AlertItem>>(`/alerts${buildQuery(params)}`)
  },

  async acknowledgeAlert(id: number): Promise<AlertItem> {
    const res = await requestJson<ApiResponse<AlertItem>>(`/alerts/${id}/acknowledge`, {
      method: 'PATCH',
    })
    return res.data
  },

  async resolveAlert(id: number): Promise<AlertItem> {
    const res = await requestJson<ApiResponse<AlertItem>>(`/alerts/${id}/resolve`, {
      method: 'PATCH',
    })
    return res.data
  },

  // Reports
  async getReportSummary(params?: {
    start_time?: string
    end_time?: string
  }): Promise<ReportSummary> {
    const res = await requestJson<ApiResponse<ReportSummary>>(
      `/reports/summary${buildQuery(params)}`,
    )
    return res.data
  },

  getReportExportCsvUrl(params: {
    report_type: 'summary' | 'monitoring' | 'devices' | 'findings'
    start_time?: string
    end_time?: string
  }): string {
    return `${API_BASE}/reports/export/csv${buildQuery(params)}`
  },

  // Settings & Scopes
  async getSettings(): Promise<AppSettings> {
    const res = await requestJson<ApiResponse<AppSettings>>('/settings')
    return res.data
  },

  async updateSettings(payload: AppSettings): Promise<AppSettings> {
    const res = await requestJson<ApiResponse<AppSettings>>('/settings', {
      method: 'PUT',
      body: JSON.stringify(payload),
    })
    return res.data
  },

  async listScopes(): Promise<AuthorizedScope[]> {
    const res = await requestJson<ApiResponse<AuthorizedScope[]> | PaginatedResponse<AuthorizedScope>>(
      '/settings/scopes',
    )
    return Array.isArray(res.data) ? res.data : []
  },

  async createScope(payload: AuthorizedScopeCreate): Promise<AuthorizedScope> {
    const res = await requestJson<ApiResponse<AuthorizedScope>>('/settings/scopes', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
    return res.data
  },

  async updateScope(id: number, payload: AuthorizedScopeUpdate): Promise<AuthorizedScope> {
    const res = await requestJson<ApiResponse<AuthorizedScope>>(`/settings/scopes/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
    return res.data
  },

  async deleteScope(id: number): Promise<void> {
    await requestJson<void>(`/settings/scopes/${id}`, { method: 'DELETE' })
  },

  // Audit Logs
  async listAuditLogs(params?: {
    action?: string
    resource_type?: string
    outcome?: string
    page?: number
    per_page?: number
  }): Promise<PaginatedResponse<AuditLog>> {
    return requestJson<PaginatedResponse<AuditLog>>(`/audit-logs${buildQuery(params)}`)
  },
}
