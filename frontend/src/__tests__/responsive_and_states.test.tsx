import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { EmptyState, ErrorState, LoadingState } from '../components/ui/StateViews'
import { ApiClientError, apiClient } from '../services/api'
import type { AppSettings, AuthorizedScope, HealthStatus } from '../types/api'
import { renderAppAt } from './testUtils'

const sampleHealth: HealthStatus = {
  status: 'ok',
  database: 'connected',
  demo_mode: true,
  nmap_available: false,
  nmap_path: null,
  scheduler_running: true,
  version: '0.1.0',
  environment: 'development',
}

const sampleSettings: AppSettings = {
  monitoring_interval_seconds: 60,
  latency_threshold_ms: 100,
  packet_loss_threshold_pct: 5,
  demo_mode: true,
  report_title: 'NetGuard Network Monitoring & Security Audit Report',
  report_include_limitations: true,
}

const sampleScope: AuthorizedScope = {
  id: 1,
  name: 'RFC 5737 Demo Lab',
  cidr: '192.0.2.0/24',
  description: 'Default safe demo subnet',
  max_hosts: 64,
  expected_services: ['ssh', 'https', 'dns'],
  is_active: true,
  is_demo_scope: true,
  created_at: '2026-12-09T09:00:00Z',
  updated_at: '2026-12-09T09:00:00Z',
}

describe('Responsive Drawer, Shared States, and SettingsPage', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
    vi.spyOn(apiClient, 'getHealth').mockResolvedValue(sampleHealth)
    vi.spyOn(apiClient, 'getMonitoringSummary').mockResolvedValue({
      total_devices: 0,
      online_devices: 0,
      degraded_devices: 0,
      offline_devices: 0,
      unknown_devices: 0,
      average_latency_ms: null,
      average_packet_loss_pct: null,
      network_availability_pct: null,
      active_alerts_count: 0,
      open_findings_count: 0,
      demo_mode: true,
      last_updated_at: null,
    })
    vi.spyOn(apiClient, 'getOverviewMetrics').mockResolvedValue({
      availability_pct: null,
      avg_latency_ms: null,
      min_latency_ms: null,
      max_latency_ms: null,
      avg_packet_loss_pct: null,
      total_samples: 0,
      observable_samples: 0,
      monitoring_failed_samples: 0,
      series: [],
    })
    vi.spyOn(apiClient, 'listAlerts').mockResolvedValue({
      data: [],
      meta: { total: 0, page: 1, per_page: 5, total_pages: 1 },
    })
    vi.spyOn(apiClient, 'listDevices').mockResolvedValue({
      data: [],
      meta: { total: 0, page: 1, per_page: 8, total_pages: 1 },
    })
  })

  it('opens and closes the responsive mobile sidebar drawer via menu buttons', async () => {
    const user = userEvent.setup()
    renderAppAt('/')

    expect(await screen.findByTestId('global-mode-badge')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /close navigation menu/i })).not.toBeInTheDocument()
    expect(screen.getAllByRole('navigation', { name: /primary navigation/i })).toHaveLength(1)

    // Open mobile drawer
    await user.click(screen.getByRole('button', { name: /open navigation menu/i }))
    expect(screen.getByRole('button', { name: /close navigation menu/i })).toBeInTheDocument()
    expect(screen.getAllByRole('navigation', { name: /primary navigation/i })).toHaveLength(2)

    // Close mobile drawer
    await user.click(screen.getByRole('button', { name: /close navigation menu/i }))
    expect(screen.queryByRole('button', { name: /close navigation menu/i })).not.toBeInTheDocument()
    expect(screen.getAllByRole('navigation', { name: /primary navigation/i })).toHaveLength(1)
  })

  it('renders LoadingState, EmptyState, and ErrorState with Retry callback', async () => {
    const user = userEvent.setup()
    const onRetry = vi.fn()

    const { rerender } = render(<LoadingState message="Fetching telemetry..." />)
    expect(screen.getByRole('status')).toHaveTextContent('Fetching telemetry...')

    rerender(
      <EmptyState
        title="No items available"
        description="Add a target to begin monitoring."
      />,
    )
    expect(screen.getByText('No items available')).toBeInTheDocument()
    expect(screen.getByText('Add a target to begin monitoring.')).toBeInTheDocument()

    rerender(
      <ErrorState
        title="Backend unreachable"
        message="Connection refused on 127.0.0.1:8000"
        onRetry={onRetry}
      />,
    )
    expect(screen.getByRole('alert')).toHaveTextContent('Backend unreachable')
    expect(screen.getByRole('alert')).toHaveTextContent('Connection refused on 127.0.0.1:8000')

    await user.click(screen.getByRole('button', { name: /retry/i }))
    expect(onRetry).toHaveBeenCalledTimes(1)
  })

  it('confirms before disabling Demo Mode and displays 403 ScopeGuard rejection errors on SettingsPage', async () => {
    const user = userEvent.setup()
    vi.spyOn(apiClient, 'getSettings').mockResolvedValue(sampleSettings)
    vi.spyOn(apiClient, 'listScopes').mockResolvedValue([sampleScope])

    const updateSettingsSpy = vi.spyOn(apiClient, 'updateSettings').mockResolvedValue({
      ...sampleSettings,
      demo_mode: false,
    })

    const createScopeSpy = vi
      .spyOn(apiClient, 'createScope')
      .mockRejectedValue(
        new ApiClientError(
          403,
          'SCOPE_NOT_AUTHORIZED',
          'Public IP address 8.8.8.0/24 is forbidden by ScopeGuard.',
        ),
      )

    renderAppAt('/settings')

    // Wait for settings form to load
    const demoCheckbox = await screen.findByLabelText(/demo data mode/i)
    expect(demoCheckbox).toBeChecked()

    // Toggle Demo Mode off and submit -> must open ConfirmDialog before saving
    await user.click(demoCheckbox)
    expect(demoCheckbox).not.toBeChecked()
    await user.click(screen.getByRole('button', { name: /save settings/i }))

    expect(await screen.findByText(/disable demo data mode\?/i)).toBeInTheDocument()
    expect(updateSettingsSpy).not.toHaveBeenCalled()

    await user.click(screen.getByRole('button', { name: /switch to authorized lab mode/i }))
    await waitFor(() => {
      expect(updateSettingsSpy).toHaveBeenCalledWith(
        expect.objectContaining({ demo_mode: false }),
      )
    })

    // Attempt to add an unauthorized public CIDR scope -> displays 403 ScopeGuard error
    await user.type(screen.getByLabelText(/scope name/i), 'Public DNS')
    await user.type(screen.getByLabelText(/cidr/i), '8.8.8.0/24')
    await user.click(screen.getByRole('button', { name: /add scope/i }))

    await waitFor(() => {
      expect(createScopeSpy).toHaveBeenCalledTimes(1)
    })

    const alertBanner = await screen.findByRole('alert')
    expect(alertBanner).toHaveTextContent(/scopeguard error/i)
    expect(alertBanner).toHaveTextContent(/public ip address 8\.8\.8\.0\/24 is forbidden/i)
  })
})
