import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { apiClient } from '../services/api'
import type { Device } from '../types/api'
import { renderAppAt } from './testUtils'

const sampleDevice: Device = {
  id: 1,
  name: 'Demo Router',
  ip_address: '192.0.2.1',
  hostname: 'router-01.demo.local',
  mac_address: 'AA:BB:CC:DD:EE:01',
  device_type: 'router',
  environment: 'demo',
  os_guess: null,
  vendor: null,
  location: null,
  description: 'Edge demo router',
  tags: [],
  status: 'online',
  is_monitored: true,
  is_demo: true,
  last_seen_at: '2026-12-09T10:00:00Z',
  last_latency_ms: 4.5,
  last_packet_loss_pct: 0,
  created_at: '2026-12-09T09:00:00Z',
  updated_at: '2026-12-09T10:00:00Z',
}

describe('DevicesPage', () => {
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

  it('validates modal fields and supports creating, editing, and deleting a device', async () => {
    const user = userEvent.setup()

    vi.spyOn(apiClient, 'listDevices').mockResolvedValue({
      data: [sampleDevice],
      meta: { total: 1, page: 1, per_page: 15, total_pages: 1 },
    })
    const createSpy = vi.spyOn(apiClient, 'createDevice').mockResolvedValue({
      ...sampleDevice,
      id: 2,
      name: 'Lab Switch',
      ip_address: '192.0.2.2',
      device_type: 'switch',
    })
    const updateSpy = vi.spyOn(apiClient, 'updateDevice').mockResolvedValue({
      ...sampleDevice,
      name: 'Demo Router Updated',
    })
    const deleteSpy = vi.spyOn(apiClient, 'deleteDevice').mockResolvedValue(undefined)

    renderAppAt('/devices')

    expect(await screen.findByText('Demo Router')).toBeInTheDocument()

    // Open Add Modal and verify client-side validation blocks invalid IP
    await user.click(screen.getByRole('button', { name: /add device/i }))
    await user.type(screen.getByLabelText(/device name/i), 'Lab Switch')
    await user.type(screen.getByLabelText(/ip address/i), '999.999.1.1')
    await user.click(screen.getByRole('button', { name: /create device/i }))

    expect(
      await screen.findByText(/enter a valid ipv4/i),
    ).toBeInTheDocument()
    expect(createSpy).not.toHaveBeenCalled()

    // Fix IP and submit
    const ipInput = screen.getByLabelText(/ip address/i)
    await user.clear(ipInput)
    await user.type(ipInput, '192.0.2.2')
    await user.click(screen.getByRole('button', { name: /create device/i }))

    await waitFor(() => {
      expect(createSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          name: 'Lab Switch',
          ip_address: '192.0.2.2',
        }),
      )
    })

    // Edit existing device
    await user.click(screen.getByRole('button', { name: /edit demo router/i }))
    const nameInput = screen.getByLabelText(/device name/i)
    await user.clear(nameInput)
    await user.type(nameInput, 'Demo Router Updated')
    await user.click(screen.getByRole('button', { name: /save changes/i }))

    await waitFor(() => {
      expect(updateSpy).toHaveBeenCalledWith(
        1,
        expect.objectContaining({ name: 'Demo Router Updated' }),
      )
    })

    // Delete device with confirmation dialog
    await user.click(screen.getByRole('button', { name: /delete demo router/i }))
    expect(await screen.findByText(/are you sure you want to delete/i)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: /^delete device$/i }))

    await waitFor(() => {
      expect(deleteSpy).toHaveBeenCalledWith(1)
    })
  })
})
