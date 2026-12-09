import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { apiClient } from '../services/api'
import type { ReportSummary } from '../types/api'
import { renderAppAt } from './testUtils'

const sampleReport: ReportSummary = {
  title: 'NetGuard Network Monitoring & Security Audit Report',
  generated_at: '2026-12-09T10:00:00Z',
  demo_mode: true,
  monitoring_period: {
    start_time: '2026-12-08T10:00:00Z',
    end_time: '2026-12-09T10:00:00Z',
  },
  authorized_scopes: [
    {
      id: 1,
      name: 'RFC 5737 Demo Lab',
      cidr: '192.0.2.0/24',
      max_hosts: 64,
      is_demo_scope: true,
      is_active: true,
    },
  ],
  device_inventory_summary: { total_devices: 6, online_devices: 5, offline_devices: 1 },
  availability_summary: { availability_pct: 91.5, observable_samples: 24 },
  performance_metrics: { avg_latency_ms: 18.4, avg_packet_loss_pct: 0.5 },
  security_findings_summary: { total_findings: 2, high: 0, medium: 1, low: 1 },
  findings: [
    {
      id: 1,
      assessment_id: 1,
      device_id: 4,
      ip_address: '192.0.2.10',
      port: 22,
      protocol: 'tcp',
      service_name: 'ssh',
      title: 'SSH Management Port Exposed',
      severity: 'medium',
      status: 'open',
      description: 'TCP port 22 observed open during authorized assessment.',
      evidence: 'tcp/22 open',
      classification_reason: 'Administrative service exposed on lab interface.',
      remediation: 'Restrict SSH to management bastion.',
      risk_note: null,
      is_demo: true,
      created_at: '2026-12-09T09:30:00Z',
      updated_at: '2026-12-09T09:30:00Z',
    },
  ],
  active_alerts_summary: { total_active: 1, critical: 0, warning: 1 },
  recommended_improvements: ['Restrict SSH access to management subnet'],
  limitations: ['Open port observations do not confirm exploitable vulnerabilities.'],
}

describe('ReportsPage', () => {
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

  it('renders all 8 report sections, CSV export links, and triggers window.print()', async () => {
    const user = userEvent.setup()
    const printSpy = vi.spyOn(window, 'print').mockImplementation(() => {})
    vi.spyOn(apiClient, 'getReportSummary').mockResolvedValue(sampleReport)

    renderAppAt('/reports')

    expect(
      await screen.findByText('NetGuard Network Monitoring & Security Audit Report'),
    ).toBeInTheDocument()
    expect(screen.getByText(/1\. executive report header/i)).toBeInTheDocument()
    expect(screen.getByText(/2\. authorized scopes/i)).toBeInTheDocument()
    expect(screen.getByText(/3\. device inventory summary/i)).toBeInTheDocument()
    expect(screen.getByText(/4\. availability summary/i)).toBeInTheDocument()
    expect(screen.getByText(/5\. performance metrics/i)).toBeInTheDocument()
    expect(screen.getByText(/6\. security findings summary/i)).toBeInTheDocument()
    expect(screen.getByText(/7\. active alerts summary/i)).toBeInTheDocument()
    expect(screen.getByText(/8\. recommended improvements/i)).toBeInTheDocument()

    expect(screen.getByRole('link', { name: /export summary csv/i })).toHaveAttribute(
      'href',
      expect.stringContaining('report_type=summary'),
    )
    expect(screen.getByRole('link', { name: /export findings csv/i })).toHaveAttribute(
      'href',
      expect.stringContaining('report_type=findings'),
    )

    await user.click(screen.getByRole('button', { name: /print \/ save pdf/i }))
    expect(printSpy).toHaveBeenCalledTimes(1)
  })
})
