import { fireEvent, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { apiClient } from '../services/api'
import type {
  Assessment,
  Device,
  DeviceMetrics,
  HealthStatus,
  MonitoringSummary,
  OverviewMetrics,
  SecurityFinding,
} from '../types/api'
import { renderAppAt } from './testUtils'

const baseHealth: HealthStatus = {
  status: 'ok',
  database: 'connected',
  demo_mode: true,
  nmap_available: false,
  nmap_path: null,
  scheduler_running: true,
  version: '0.1.0',
  environment: 'development',
}

const sampleDevices: Device[] = [
  {
    id: 1,
    name: 'Core Demo Router',
    ip_address: '192.0.2.1',
    hostname: 'rtr-01.demo.local',
    mac_address: 'AA:BB:CC:DD:EE:01',
    device_type: 'router',
    environment: 'demo',
    os_guess: 'RouterOS',
    vendor: 'RFC 5737 Lab',
    location: 'Rack A1',
    description: 'Core perimeter router',
    tags: ['core'],
    status: 'online',
    is_monitored: true,
    is_demo: true,
    last_seen_at: '2026-12-09T10:00:00Z',
    last_latency_ms: 4.2,
    last_packet_loss_pct: 0,
    created_at: '2026-12-09T09:00:00Z',
    updated_at: '2026-12-09T10:00:00Z',
  },
  {
    id: 2,
    name: 'App Demo Server',
    ip_address: '192.0.2.10',
    hostname: 'app-01.demo.local',
    mac_address: 'AA:BB:CC:DD:EE:10',
    device_type: 'server',
    environment: 'demo',
    os_guess: 'Ubuntu',
    vendor: 'RFC 5737 Lab',
    location: 'Rack B2',
    description: 'Application server',
    tags: ['app'],
    status: 'unknown',
    is_monitored: true,
    is_demo: true,
    last_seen_at: null,
    last_latency_ms: null,
    last_packet_loss_pct: null,
    created_at: '2026-12-09T09:00:00Z',
    updated_at: '2026-12-09T09:00:00Z',
  },
]

const sampleSummary: MonitoringSummary = {
  total_devices: 2,
  online_devices: 1,
  degraded_devices: 0,
  offline_devices: 0,
  unknown_devices: 1,
  average_latency_ms: 4.2,
  average_packet_loss_pct: 0,
  network_availability_pct: 100,
  active_alerts_count: 1,
  open_findings_count: 1,
  demo_mode: true,
  last_updated_at: '2026-12-09T10:00:00Z',
}

const emptyOverviewMetrics: OverviewMetrics = {
  availability_pct: 100,
  avg_latency_ms: 4.2,
  min_latency_ms: 4.0,
  max_latency_ms: 4.5,
  avg_packet_loss_pct: 0,
  total_samples: 1,
  observable_samples: 1,
  monitoring_failed_samples: 0,
  series: [],
}

describe('UI Enhancements & UX Bug Fixes (Stage B)', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
    vi.spyOn(apiClient, 'getHealth').mockResolvedValue(baseHealth)
    vi.spyOn(apiClient, 'getSettings').mockResolvedValue({
      monitoring_interval_seconds: 60,
      latency_threshold_ms: 100,
      packet_loss_threshold_pct: 5,
      demo_mode: true,
      report_title: 'NetGuard Report',
      report_include_limitations: true,
    })
  })

  it('renders NetworkTopologyHero, Unknown Devices KPI, Auto-Refresh selector, and DeviceDetailDrawer', async () => {
    const user = userEvent.setup()

    const deviceMetrics: DeviceMetrics = {
      device_id: 1,
      device_name: 'Core Demo Router',
      ip_address: '192.0.2.1',
      availability_pct: 99.5,
      avg_latency_ms: 4.2,
      min_latency_ms: 3.8,
      max_latency_ms: 4.9,
      avg_packet_loss_pct: 0,
      total_samples: 5,
      observable_samples: 5,
      monitoring_failed_samples: 0,
      series: [],
    }
    const deviceFindings: SecurityFinding[] = [
      {
        id: 11,
        assessment_id: 1,
        device_id: 1,
        host_ip: '192.0.2.1',
        port: 23,
        protocol: 'tcp',
        service_name: 'telnet',
        rule_id: 'UNENCRYPTED_LEGACY_ADMIN',
        title: 'Unexpected unencrypted legacy service telnet on port 23/tcp',
        severity: 'high',
        status: 'open',
        evidence: '192.0.2.1:23/tcp open',
        classification_reason: 'Cleartext admin protocol',
        remediation: 'Disable telnet and use SSH.',
        risk_note: 'Observation only',
        is_demo: true,
        updated_at: '2026-12-09T10:00:00Z',
      },
    ]

    vi.spyOn(apiClient, 'getMonitoringSummary').mockResolvedValue(sampleSummary)
    vi.spyOn(apiClient, 'getOverviewMetrics').mockResolvedValue(emptyOverviewMetrics)
    vi.spyOn(apiClient, 'listAlerts').mockResolvedValue({
      data: [],
      meta: { total: 0, page: 1, per_page: 5, total_pages: 1 },
    })
    vi.spyOn(apiClient, 'listDevices').mockResolvedValue({
      data: sampleDevices,
      meta: { total: 2, page: 1, per_page: 8, total_pages: 1 },
    })
    const metricsSpy = vi.spyOn(apiClient, 'getDeviceMetrics').mockResolvedValue(deviceMetrics)
    const findingsSpy = vi.spyOn(apiClient, 'listFindings').mockResolvedValue({
      data: deviceFindings,
      meta: { total: 1, page: 1, per_page: 5, total_pages: 1 },
    })

    renderAppAt('/')

    // Topology Hero headline & live device nodes
    expect(await screen.findByText(/Ensuring Your Network's/i)).toBeInTheDocument()
    expect(screen.getByText('Safety')).toBeInTheDocument()
    const nodeBtn = await screen.findByRole('button', {
      name: /Inspect Core Demo Router \(192\.0\.2\.1\)/i,
    })
    expect(nodeBtn).toBeInTheDocument()

    // Unknown Devices KPI & Auto-Refresh selector (Off / 15s / 30s / 60s)
    expect(screen.getByText('Unknown Devices')).toBeInTheDocument()
    const refreshSelect = screen.getByLabelText(/overview auto-refresh interval/i)
    expect(refreshSelect).toBeInTheDocument()
    expect(screen.getByRole('option', { name: 'Off' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: '15s' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: '30s' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: '60s' })).toBeInTheDocument()

    // Clicking a device node opens DeviceDetailDrawer with metrics & findings
    await user.click(nodeBtn)

    const drawer = await screen.findByRole('dialog', {
      name: /Device details for Core Demo Router/i,
    })
    expect(drawer).toBeInTheDocument()
    await waitFor(() => {
      expect(metricsSpy).toHaveBeenCalledWith(1, { limit: 30 })
      expect(findingsSpy).toHaveBeenCalledWith({ device_id: 1, page: 1, per_page: 5 })
    })
    expect(await screen.findByText('99.50%')).toBeInTheDocument()
    expect(
      screen.getByText('Unexpected unencrypted legacy service telnet on port 23/tcp'),
    ).toBeInTheDocument()
  })

  it('AssessmentsPage selects history entries without re-calling listAssessments (Bug Fix #1)', async () => {
    const user = userEvent.setup()

    const assessment1: Assessment = {
      id: 101,
      target_spec: '192.0.2.10/32',
      engine: 'demo',
      status: 'completed',
      is_demo: true,
      hosts_total: 1,
      hosts_scanned: 1,
      open_ports_count: 2,
      findings_count: 1,
      limitations_note: 'Demo mode',
      discovered_hosts: [],
      results: [],
      findings: [],
      created_at: '2026-12-09T10:00:00Z',
      completed_at: '2026-12-09T10:00:01Z',
    }
    const assessment2: Assessment = {
      id: 102,
      target_spec: '192.0.2.20/32',
      engine: 'demo',
      status: 'completed',
      is_demo: true,
      hosts_total: 1,
      hosts_scanned: 1,
      open_ports_count: 3,
      findings_count: 2,
      limitations_note: 'Demo mode second run',
      discovered_hosts: [],
      results: [],
      findings: [],
      created_at: '2026-12-09T10:05:00Z',
      completed_at: '2026-12-09T10:05:01Z',
    }

    vi.spyOn(apiClient, 'listDevices').mockResolvedValue({
      data: sampleDevices,
      meta: { total: 2, page: 1, per_page: 100, total_pages: 1 },
    })
    const listAssessmentsSpy = vi.spyOn(apiClient, 'listAssessments').mockResolvedValue({
      data: [assessment1, assessment2],
      meta: { total: 2, page: 1, per_page: 15, total_pages: 1 },
    })
    const getAssessmentSpy = vi
      .spyOn(apiClient, 'getAssessment')
      .mockImplementation(async (id: number) => (id === 102 ? assessment2 : assessment1))
    vi.spyOn(apiClient, 'listFindings').mockResolvedValue({
      data: [],
      meta: { total: 0, page: 1, per_page: 20, total_pages: 1 },
    })

    renderAppAt('/assessments')

    const secondBtn = await screen.findByRole('button', { name: /192\.0\.2\.20\/32/i })
    await waitFor(() => {
      expect(getAssessmentSpy).toHaveBeenCalledWith(101)
    })
    expect(listAssessmentsSpy).toHaveBeenCalledTimes(1)

    await user.click(secondBtn)

    await waitFor(() => {
      expect(getAssessmentSpy).toHaveBeenCalledWith(102)
    })
    expect(await screen.findByText(/Demo mode second run/i)).toBeInTheDocument()
    expect(listAssessmentsSpy).toHaveBeenCalledTimes(1)
  })

  it('DevicesPage debounces search input by 300ms (Bug Fix #2)', async () => {
    const listDevicesSpy = vi.spyOn(apiClient, 'listDevices').mockResolvedValue({
      data: [sampleDevices[0]],
      meta: { total: 1, page: 1, per_page: 15, total_pages: 1 },
    })

    renderAppAt('/devices')

    const searchInput = await screen.findByLabelText(/search devices/i)
    await waitFor(() => {
      expect(listDevicesSpy).toHaveBeenCalledTimes(1)
    })

    // Rapid keystrokes should not immediately trigger listDevices.
    for (const partial of ['r', 'ro', 'rou', 'rout', 'route', 'router']) {
      fireEvent.change(searchInput, { target: { value: partial } })
    }
    expect(listDevicesSpy).toHaveBeenCalledTimes(1)

    // After the 300ms debounce, listDevices is called once with q: 'router'.
    await waitFor(
      () => {
        expect(listDevicesSpy).toHaveBeenCalledWith(
          expect.objectContaining({ q: 'router' }),
        )
      },
      { timeout: 1200 },
    )
    expect(listDevicesSpy).toHaveBeenCalledTimes(2)
  })

  it('renders TechStackPage with all required runtime, database, OS, and DevOps tools', async () => {
    renderAppAt('/tech-stack')

    expect(
      await screen.findByText(/Built With Modern/i),
    ).toBeInTheDocument()

    for (const label of [
      'Python',
      'pip',
      'SQLite',
      'PostgreSQL',
      'Node.js',
      'npm',
      'Windows Tools',
      'Git',
      'GitHub',
      'Docker & Docker Compose',
    ]) {
      expect(screen.getByRole('heading', { name: label })).toBeInTheDocument()
    }
    expect(screen.getByText(/6 \/ 10 Verified/i)).toBeInTheDocument()
  })

  it('toggles desktop sidebar Collapse and Expand cleanly', async () => {
    const user = userEvent.setup()
    renderAppAt('/tech-stack')

    const collapseBtn = await screen.findByRole('button', { name: /collapse sidebar/i })
    await user.click(collapseBtn)

    const expandBtn = await screen.findByRole('button', { name: /expand sidebar/i })
    expect(expandBtn).toBeInTheDocument()

    await user.click(expandBtn)
    expect(await screen.findByRole('button', { name: /collapse sidebar/i })).toBeInTheDocument()
  })
})
