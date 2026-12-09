import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { apiClient } from '../services/api'
import type { HealthStatus, MonitoringSummary, OverviewMetrics } from '../types/api'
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

const nullMetricsSummary: MonitoringSummary = {
  total_devices: 6,
  online_devices: 0,
  degraded_devices: 0,
  offline_devices: 0,
  unknown_devices: 6,
  average_latency_ms: null,
  average_packet_loss_pct: null,
  network_availability_pct: null,
  active_alerts_count: 0,
  open_findings_count: 0,
  demo_mode: true,
  last_updated_at: null,
}

const emptyOverviewMetrics: OverviewMetrics = {
  availability_pct: null,
  avg_latency_ms: null,
  min_latency_ms: null,
  max_latency_ms: null,
  avg_packet_loss_pct: null,
  total_samples: 0,
  observable_samples: 0,
  monitoring_failed_samples: 0,
  series: [],
}

describe('OverviewPage', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('displays DEMO DATA MODE badge and N/A when summary metrics are null', async () => {
    vi.spyOn(apiClient, 'getHealth').mockResolvedValue(baseHealth)
    vi.spyOn(apiClient, 'getMonitoringSummary').mockResolvedValue(nullMetricsSummary)
    vi.spyOn(apiClient, 'getOverviewMetrics').mockResolvedValue(emptyOverviewMetrics)
    vi.spyOn(apiClient, 'listAlerts').mockResolvedValue({
      data: [],
      meta: { total: 0, page: 1, per_page: 5, total_pages: 1 },
    })
    vi.spyOn(apiClient, 'listDevices').mockResolvedValue({
      data: [],
      meta: { total: 0, page: 1, per_page: 8, total_pages: 1 },
    })

    renderAppAt('/')

    expect(await screen.findByTestId('global-mode-badge')).toHaveTextContent(
      'DEMO DATA MODE (RFC 5737)',
    )
    expect(await screen.findByText('Network Availability')).toBeInTheDocument()

    // Availability, Average Latency, Packet Loss, and Last updated all show N/A
    const naValues = screen.getAllByText('N/A')
    expect(naValues.length).toBeGreaterThanOrEqual(3)
  })

  it('triggers Run Monitoring Check and switches badge when demo_mode is false', async () => {
    const user = userEvent.setup()
    vi.spyOn(apiClient, 'getHealth').mockResolvedValue({ ...baseHealth, demo_mode: false })
    vi.spyOn(apiClient, 'getMonitoringSummary').mockResolvedValue({
      ...nullMetricsSummary,
      demo_mode: false,
      online_devices: 5,
      unknown_devices: 1,
      network_availability_pct: 100,
      average_latency_ms: 14.2,
      average_packet_loss_pct: 0,
    })
    vi.spyOn(apiClient, 'getOverviewMetrics').mockResolvedValue(emptyOverviewMetrics)
    vi.spyOn(apiClient, 'listAlerts').mockResolvedValue({
      data: [],
      meta: { total: 0, page: 1, per_page: 5, total_pages: 1 },
    })
    vi.spyOn(apiClient, 'listDevices').mockResolvedValue({
      data: [],
      meta: { total: 0, page: 1, per_page: 8, total_pages: 1 },
    })
    const runSpy = vi.spyOn(apiClient, 'runMonitoring').mockResolvedValue({
      checked_count: 6,
      results: [],
      alerts_triggered: 0,
      demo_mode: false,
      checked_at: new Date().toISOString(),
    })

    renderAppAt('/')

    expect(await screen.findByTestId('global-mode-badge')).toHaveTextContent(
      'AUTHORIZED LAB MODE',
    )

    const runButton = await screen.findByRole('button', { name: /run monitoring check/i })
    await user.click(runButton)

    await waitFor(() => {
      expect(runSpy).toHaveBeenCalledWith({})
    })
  })
})
