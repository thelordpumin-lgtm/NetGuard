import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { apiClient } from '../services/api'
import type { AlertItem } from '../types/api'
import { renderAppAt } from './testUtils'

const sampleAlert: AlertItem = {
  id: 10,
  device_id: 4,
  device_name: 'DB Server',
  ip_address: '192.0.2.20',
  assessment_id: null,
  alert_type: 'high_latency',
  severity: 'warning',
  status: 'new',
  title: 'High latency on DB Server',
  message: 'Latency 185.0 ms exceeded threshold 100.0 ms',
  dedup_key: 'high_latency:4:',
  occurrence_count: 3,
  metric_value: 185,
  threshold_value: 100,
  first_triggered_at: '2026-12-09T09:00:00Z',
  last_triggered_at: '2026-12-09T09:15:00Z',
  acknowledged_by: null,
  acknowledged_at: null,
  resolved_at: null,
  is_demo: true,
  created_at: '2026-12-09T09:00:00Z',
}

describe('AlertsPage', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
    vi.spyOn(apiClient, 'getHealth').mockResolvedValue({
      status: 'ok',
      database: 'connected',
      demo_mode: true,
      nmap_available: false,
      nmap_path: null,
      scheduler_running: true,
      version: '0.1.0',
      environment: 'development',
    })
  })

  it('renders occurrence_count badge and performs acknowledge and resolve actions', async () => {
    const user = userEvent.setup()
    vi.spyOn(apiClient, 'listAlerts').mockResolvedValue({
      data: [sampleAlert],
      meta: { total: 1, page: 1, per_page: 20, total_pages: 1 },
    })
    const ackSpy = vi.spyOn(apiClient, 'acknowledgeAlert').mockResolvedValue({
      ...sampleAlert,
      status: 'acknowledged',
      acknowledged_by: 'local_operator',
    })
    const resolveSpy = vi.spyOn(apiClient, 'resolveAlert').mockResolvedValue({
      ...sampleAlert,
      status: 'resolved',
    })

    renderAppAt('/alerts')

    expect(await screen.findByText('High latency on DB Server')).toBeInTheDocument()
    expect(screen.getByTestId('occurrence-badge-10')).toHaveTextContent('Occurrences: 3')

    await user.click(screen.getByRole('button', { name: /acknowledge/i }))
    await waitFor(() => {
      expect(ackSpy).toHaveBeenCalledWith(10)
    })

    await user.click(screen.getByRole('button', { name: /resolve/i }))
    await waitFor(() => {
      expect(resolveSpy).toHaveBeenCalledWith(10)
    })
  })
})
