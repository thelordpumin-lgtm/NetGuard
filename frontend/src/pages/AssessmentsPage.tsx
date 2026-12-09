import { useCallback, useEffect, useState } from 'react'
import { Download, Radar, ScanSearch, ShieldAlert, ShieldCheck } from 'lucide-react'
import { Pagination } from '../components/ui/Pagination'
import { EmptyState, ErrorState, LoadingState } from '../components/ui/StateViews'
import { StatusBadge } from '../components/ui/StatusBadge'
import { useToast } from '../components/ui/ToastProvider'
import { useAppMode } from '../context/ModeContext'
import { apiClient } from '../services/api'
import type {
  Assessment,
  Device,
  FindingStatus,
  PaginationMeta,
  ScanProfile,
  SecurityFinding,
} from '../types/api'
import { extractErrorMessage, formatMetricNumber, formatTimestamp } from '../utils/format'

const FINDING_STATUSES: FindingStatus[] = [
  'open',
  'acknowledged',
  'resolved',
  'false_positive',
]

export function AssessmentsPage() {
  const { demoMode } = useAppMode()
  const { pushToast } = useToast()

  // Forms
  const [discoveryCidr, setDiscoveryCidr] = useState(demoMode ? '192.0.2.0/26' : '192.168.1.0/26')
  const [discoveryTimeout, setDiscoveryTimeout] = useState(15)
  const [runningDiscovery, setRunningDiscovery] = useState(false)

  const [scanTarget, setScanTarget] = useState(demoMode ? '192.0.2.10' : '')
  const [scanDeviceId, setScanDeviceId] = useState<string>('')
  const [scanProfile, setScanProfile] = useState<ScanProfile>('top_ports')
  const [customPortsText, setCustomPortsText] = useState('22,80,443')
  const [scanTimeout, setScanTimeout] = useState(20)
  const [runningScan, setRunningScan] = useState(false)

  const [formError, setFormError] = useState<string | null>(null)

  // Data
  const [devices, setDevices] = useState<Device[]>([])
  const [assessments, setAssessments] = useState<Assessment[]>([])
  const [selectedAssessment, setSelectedAssessment] = useState<Assessment | null>(null)
  const [selectedImportIps, setSelectedImportIps] = useState<string[]>([])
  const [importing, setImporting] = useState(false)

  const [findings, setFindings] = useState<SecurityFinding[]>([])
  const [findingsMeta, setFindingsMeta] = useState<PaginationMeta>({
    total: 0,
    page: 1,
    per_page: 20,
    total_pages: 1,
  })
  const [findingSeverityFilter, setFindingSeverityFilter] = useState('')
  const [findingStatusFilter, setFindingStatusFilter] = useState('')
  const [findingsPage, setFindingsPage] = useState(1)

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadData = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [devicesRes, assessmentsRes, findingsRes] = await Promise.all([
        apiClient.listDevices({ page: 1, per_page: 100 }),
        apiClient.listAssessments({ page: 1, per_page: 15 }),
        apiClient.listFindings({
          severity: findingSeverityFilter || undefined,
          status: findingStatusFilter || undefined,
          page: findingsPage,
          per_page: 20,
        }),
      ])
      setDevices(devicesRes.data)
      setAssessments(assessmentsRes.data)
      setFindings(findingsRes.data)
      setFindingsMeta(findingsRes.meta)

      if (assessmentsRes.data.length > 0 && !selectedAssessment) {
        const detail = await apiClient.getAssessment(assessmentsRes.data[0].id)
        setSelectedAssessment(detail)
      }
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [findingSeverityFilter, findingStatusFilter, findingsPage, selectedAssessment])

  useEffect(() => {
    void loadData()
  }, [loadData])

  const handleSelectAssessment = async (id: number) => {
    try {
      const detail = await apiClient.getAssessment(id)
      setSelectedAssessment(detail)
      setSelectedImportIps([])
    } catch (err) {
      pushToast({
        variant: 'error',
        title: 'Failed to load assessment details',
        description: extractErrorMessage(err),
      })
    }
  }

  const handleRunDiscovery = async (e: React.FormEvent) => {
    e.preventDefault()
    setFormError(null)
    setRunningDiscovery(true)
    try {
      const created = await apiClient.runDiscovery({
        target_cidr: discoveryCidr.trim(),
        timeout_seconds: discoveryTimeout,
      })
      setSelectedAssessment(created)
      setSelectedImportIps(
        (created.discovered_hosts || [])
          .filter((h) => !h.already_in_inventory)
          .map((h) => h.ip_address),
      )
      pushToast({
        variant: 'success',
        title: 'Host discovery completed',
        description: `Scanned ${created.hosts_scanned}/${created.hosts_total} host(s) using ${created.engine}.`,
      })
      await loadData()
    } catch (err) {
      const msg = extractErrorMessage(err)
      setFormError(msg)
      pushToast({ variant: 'error', title: 'Discovery rejected or failed', description: msg })
    } finally {
      setRunningDiscovery(false)
    }
  }

  const handleRunPortScan = async (e: React.FormEvent) => {
    e.preventDefault()
    setFormError(null)
    const ports =
      scanProfile === 'custom'
        ? customPortsText
            .split(',')
            .map((p) => Number(p.trim()))
            .filter((p) => Number.isInteger(p) && p >= 1 && p <= 65535)
        : undefined

    if (scanProfile === 'custom' && (!ports || ports.length === 0)) {
      setFormError('Enter at least one valid TCP port (1-65535) for custom profile.')
      return
    }

    setRunningScan(true)
    try {
      const created = await apiClient.runPortScan({
        target_spec: scanTarget.trim(),
        device_id: scanDeviceId ? Number(scanDeviceId) : null,
        profile: scanProfile,
        ports,
        timeout_seconds: scanTimeout,
      })
      setSelectedAssessment(created)
      pushToast({
        variant: 'success',
        title: 'Port assessment completed',
        description: `Found ${created.open_ports_count} open port observation(s) and ${created.findings_count} finding(s).`,
      })
      await loadData()
    } catch (err) {
      const msg = extractErrorMessage(err)
      setFormError(msg)
      pushToast({ variant: 'error', title: 'Port assessment blocked or failed', description: msg })
    } finally {
      setRunningScan(false)
    }
  }

  const handleImportSelected = async () => {
    if (!selectedAssessment || selectedImportIps.length === 0) return
    setImporting(true)
    try {
      const hostsToImport = selectedAssessment.discovered_hosts
        .filter((h) => selectedImportIps.includes(h.ip_address) && !h.already_in_inventory)
        .map((h) => ({
          ip_address: h.ip_address,
          name: h.hostname || `Host ${h.ip_address}`,
          hostname: h.hostname,
          mac_address: h.mac_address,
          device_type: 'unknown' as const,
        }))

      const res = await apiClient.importDiscoveredDevices(selectedAssessment.id, hostsToImport)
      pushToast({
        variant: 'success',
        title: 'Hosts imported into inventory',
        description: `Imported ${res.imported_count}, skipped ${res.skipped_count}.`,
      })
      const refreshed = await apiClient.getAssessment(selectedAssessment.id)
      setSelectedAssessment(refreshed)
      setSelectedImportIps([])
      await loadData()
    } catch (err) {
      pushToast({
        variant: 'error',
        title: 'Import failed',
        description: extractErrorMessage(err),
      })
    } finally {
      setImporting(false)
    }
  }

  const handleFindingStatusChange = async (findingId: number, status: FindingStatus) => {
    try {
      const updated = await apiClient.updateFinding(findingId, { status })
      setFindings((prev) => prev.map((f) => (f.id === findingId ? updated : f)))
      pushToast({ variant: 'success', title: 'Finding status updated' })
    } catch (err) {
      pushToast({
        variant: 'error',
        title: 'Failed to update finding',
        description: extractErrorMessage(err),
      })
    }
  }

  return (
    <div className="space-y-6">
      {/* Scope Safety Banner */}
      <div
        role="note"
        className="flex items-start gap-3 rounded-xl border border-cyan-500/40 bg-cyan-950/30 p-4"
      >
        <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-cyan-400" />
        <div className="space-y-1 text-xs">
          <p className="font-semibold text-cyan-200">
            Authorized Scope Safety Guard Active — Non-Offensive Observational Assessment Only
          </p>
          <p className="text-slate-300">
            All discovery and port assessments are validated server-side against your active
            allowlisted scopes ({demoMode ? 'RFC 5737 Demo Lab' : 'RFC 1918 / Loopback Lab'}).
            Public IPs and unallowlisted ranges are blocked with HTTP 403 and logged to Audit Logs.
            Open port observations are indicators for review, not proof of exploitable
            vulnerabilities.
          </p>
        </div>
      </div>

      {formError && (
        <div
          role="alert"
          className="rounded-xl border border-rose-500/40 bg-rose-950/40 px-4 py-3 text-xs text-rose-200"
        >
          {formError}
        </div>
      )}

      {/* Discovery & Port Scan Forms */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <form
          onSubmit={(e) => void handleRunDiscovery(e)}
          className="rounded-xl border border-[#334155] bg-[#1E293B] p-5 space-y-4"
        >
          <div className="flex items-center gap-2">
            <Radar className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-semibold text-slate-100">Authorized Host Discovery</h2>
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="sm:col-span-2">
              <label
                htmlFor="discovery-cidr"
                className="mb-1 block text-xs font-medium text-slate-300"
              >
                Target CIDR
              </label>
              <input
                id="discovery-cidr"
                type="text"
                required
                value={discoveryCidr}
                onChange={(e) => setDiscoveryCidr(e.target.value)}
                placeholder="192.0.2.0/26"
                className="tabular-mono w-full rounded-lg border border-[#334155] bg-[#0B1120] px-3 py-2 text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
              />
            </div>
            <div>
              <label
                htmlFor="discovery-timeout"
                className="mb-1 block text-xs font-medium text-slate-300"
              >
                Timeout (s)
              </label>
              <input
                id="discovery-timeout"
                type="number"
                min={3}
                max={60}
                value={discoveryTimeout}
                onChange={(e) => setDiscoveryTimeout(Number(e.target.value))}
                className="tabular-mono w-full rounded-lg border border-[#334155] bg-[#0B1120] px-3 py-2 text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
              />
            </div>
          </div>
          <button
            type="submit"
            disabled={runningDiscovery}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-50"
          >
            <Radar className="h-3.5 w-3.5" />
            {runningDiscovery ? 'Discovering Hosts...' : 'Run Authorized Discovery'}
          </button>
        </form>

        <form
          onSubmit={(e) => void handleRunPortScan(e)}
          className="rounded-xl border border-[#334155] bg-[#1E293B] p-5 space-y-4"
        >
          <div className="flex items-center gap-2">
            <ScanSearch className="h-4 w-4 text-blue-400" />
            <h2 className="text-sm font-semibold text-slate-100">Authorized Port Assessment</h2>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label
                htmlFor="scan-target"
                className="mb-1 block text-xs font-medium text-slate-300"
              >
                Target IP / CIDR *
              </label>
              <input
                id="scan-target"
                type="text"
                required
                value={scanTarget}
                onChange={(e) => setScanTarget(e.target.value)}
                placeholder="192.0.2.10"
                className="tabular-mono w-full rounded-lg border border-[#334155] bg-[#0B1120] px-3 py-2 text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
              />
            </div>
            <div>
              <label
                htmlFor="scan-device"
                className="mb-1 block text-xs font-medium text-slate-300"
              >
                Link Inventory Device (optional)
              </label>
              <select
                id="scan-device"
                value={scanDeviceId}
                onChange={(e) => {
                  const id = e.target.value
                  setScanDeviceId(id)
                  const match = devices.find((d) => String(d.id) === id)
                  if (match) setScanTarget(match.ip_address)
                }}
                className="w-full rounded-lg border border-[#334155] bg-[#0B1120] px-3 py-2 text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
              >
                <option value="">None</option>
                {devices.map((d) => (
                  <option key={d.id} value={String(d.id)}>
                    {d.name} ({d.ip_address})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label
                htmlFor="scan-profile"
                className="mb-1 block text-xs font-medium text-slate-300"
              >
                Scan Profile
              </label>
              <select
                id="scan-profile"
                value={scanProfile}
                onChange={(e) => setScanProfile(e.target.value as ScanProfile)}
                className="w-full rounded-lg border border-[#334155] bg-[#0B1120] px-3 py-2 text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
              >
                <option value="top_ports">Top Ports</option>
                <option value="common_web">Common Web</option>
                <option value="custom">Custom Ports</option>
              </select>
            </div>
            <div>
              <label
                htmlFor="scan-timeout"
                className="mb-1 block text-xs font-medium text-slate-300"
              >
                Timeout (s)
              </label>
              <input
                id="scan-timeout"
                type="number"
                min={5}
                max={120}
                value={scanTimeout}
                onChange={(e) => setScanTimeout(Number(e.target.value))}
                className="tabular-mono w-full rounded-lg border border-[#334155] bg-[#0B1120] px-3 py-2 text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
              />
            </div>
          </div>

          {scanProfile === 'custom' && (
            <div>
              <label
                htmlFor="custom-ports"
                className="mb-1 block text-xs font-medium text-slate-300"
              >
                Custom Ports (comma-separated)
              </label>
              <input
                id="custom-ports"
                type="text"
                value={customPortsText}
                onChange={(e) => setCustomPortsText(e.target.value)}
                placeholder="22,80,443,5432"
                className="tabular-mono w-full rounded-lg border border-[#334155] bg-[#0B1120] px-3 py-2 text-xs text-slate-100 focus:border-blue-500 focus:outline-none"
              />
            </div>
          )}

          <button
            type="submit"
            disabled={runningScan}
            className="inline-flex items-center gap-2 rounded-lg bg-cyan-600 px-4 py-2 text-xs font-semibold text-white hover:bg-cyan-500 disabled:opacity-50"
          >
            <ScanSearch className="h-3.5 w-3.5" />
            {runningScan ? 'Scanning Ports...' : 'Run Port Assessment'}
          </button>
        </form>
      </div>

      {loading ? (
        <LoadingState message="Loading assessment history and findings..." />
      ) : error ? (
        <ErrorState title="Failed to load assessments" message={error} onRetry={loadData} />
      ) : (
        <>
          {/* Assessment History + Selected Detail */}
          <div className="grid grid-cols-1 gap-6 xl:grid-cols-5">
            <div className="xl:col-span-2 rounded-xl border border-[#334155] bg-[#1E293B] p-5">
              <h2 className="mb-3 text-sm font-semibold text-slate-100">Assessment History</h2>
              {assessments.length === 0 ? (
                <EmptyState
                  title="No assessments yet"
                  description="Run host discovery or port assessment to populate history."
                />
              ) : (
                <div className="space-y-2">
                  {assessments.map((item) => {
                    const active = selectedAssessment?.id === item.id
                    return (
                      <button
                        key={item.id}
                        type="button"
                        onClick={() => void handleSelectAssessment(item.id)}
                        className={`w-full rounded-lg border p-3 text-left transition-colors ${
                          active
                            ? 'border-blue-500/50 bg-blue-600/15'
                            : 'border-[#334155] bg-[#111827] hover:bg-slate-800/70'
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="tabular-mono text-xs font-semibold text-slate-100">
                            {item.target_spec}
                          </span>
                          <StatusBadge value={item.status} />
                        </div>
                        <div className="mt-1.5 flex flex-wrap items-center gap-3 text-[11px] text-slate-400">
                          <span>
                            Engine: <strong className="text-cyan-300">{item.engine}</strong>
                          </span>
                          <span>Ports: {item.open_ports_count}</span>
                          <span>Findings: {item.findings_count}</span>
                        </div>
                        <p className="tabular-mono mt-1 text-[10px] text-slate-500">
                          {formatTimestamp(item.created_at)}
                        </p>
                      </button>
                    )
                  })}
                </div>
              )}
            </div>

            <div className="xl:col-span-3 rounded-xl border border-[#334155] bg-[#1E293B] p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-sm font-semibold text-slate-100">
                  Assessment Details &amp; Observations
                </h2>
                {selectedAssessment && (
                  <span className="rounded-md border border-[#334155] bg-[#111827] px-2.5 py-1 text-[11px] text-cyan-300">
                    Engine: {selectedAssessment.engine}
                  </span>
                )}
              </div>

              {!selectedAssessment ? (
                <EmptyState
                  title="Select an assessment"
                  description="Choose an assessment run from the history list to inspect discovered hosts and port observations."
                />
              ) : (
                <>
                  {selectedAssessment.limitations_note && (
                    <div className="rounded-lg border border-amber-500/30 bg-amber-950/30 p-3 text-xs text-amber-200">
                      <strong>Engine Limitations Note:</strong> {selectedAssessment.limitations_note}
                    </div>
                  )}

                  {/* Discovered Hosts selective import */}
                  {selectedAssessment.discovered_hosts &&
                    selectedAssessment.discovered_hosts.length > 0 && (
                      <div className="space-y-3">
                        <div className="flex items-center justify-between">
                          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-300">
                            Discovered Hosts ({selectedAssessment.discovered_hosts.length})
                          </h3>
                          <button
                            type="button"
                            disabled={importing || selectedImportIps.length === 0}
                            onClick={() => void handleImportSelected()}
                            className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-500 disabled:opacity-40"
                          >
                            <Download className="h-3.5 w-3.5" />
                            {importing
                              ? 'Importing...'
                              : `Import Selected (${selectedImportIps.length})`}
                          </button>
                        </div>
                        <div className="overflow-x-auto">
                          <table className="w-full text-left text-xs">
                            <thead>
                              <tr className="border-b border-[#334155] text-slate-400">
                                <th className="pb-2 font-medium">Select</th>
                                <th className="pb-2 font-medium">IP Address</th>
                                <th className="pb-2 font-medium">Hostname</th>
                                <th className="pb-2 font-medium">Latency</th>
                                <th className="pb-2 font-medium">Inventory</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-[#334155]/70">
                              {selectedAssessment.discovered_hosts.map((host) => {
                                const checked = selectedImportIps.includes(host.ip_address)
                                return (
                                  <tr key={host.ip_address}>
                                    <td className="py-2 pr-3">
                                      <input
                                        type="checkbox"
                                        disabled={host.already_in_inventory}
                                        checked={checked}
                                        onChange={(e) => {
                                          if (e.target.checked) {
                                            setSelectedImportIps((prev) => [
                                              ...prev,
                                              host.ip_address,
                                            ])
                                          } else {
                                            setSelectedImportIps((prev) =>
                                              prev.filter((ip) => ip !== host.ip_address),
                                            )
                                          }
                                        }}
                                        aria-label={`Select host ${host.ip_address}`}
                                        className="h-4 w-4 rounded border-slate-600 bg-[#0B1120]"
                                      />
                                    </td>
                                    <td className="tabular-mono py-2 pr-3 text-slate-100">
                                      {host.ip_address}
                                    </td>
                                    <td className="tabular-mono py-2 pr-3 text-slate-300">
                                      {host.hostname ?? '—'}
                                    </td>
                                    <td className="tabular-mono py-2 pr-3 text-slate-300">
                                      {formatMetricNumber(host.latency_ms, ' ms')}
                                    </td>
                                    <td className="py-2">
                                      {host.already_in_inventory ? (
                                        <span className="text-emerald-400">In Inventory</span>
                                      ) : (
                                        <span className="text-slate-400">New Host</span>
                                      )}
                                    </td>
                                  </tr>
                                )
                              })}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )}

                  {/* Port Observations */}
                  <div className="space-y-2">
                    <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-300">
                      Port Observations ({selectedAssessment.results?.length ?? 0})
                    </h3>
                    {!selectedAssessment.results || selectedAssessment.results.length === 0 ? (
                      <p className="text-xs text-slate-400">
                        No open port observations recorded for this assessment.
                      </p>
                    ) : (
                      <div className="overflow-x-auto">
                        <table className="w-full text-left text-xs">
                          <thead>
                            <tr className="border-b border-[#334155] text-slate-400">
                              <th className="pb-2 font-medium">IP Address</th>
                              <th className="pb-2 font-medium">Port / Proto</th>
                              <th className="pb-2 font-medium">State</th>
                              <th className="pb-2 font-medium">Service</th>
                              <th className="pb-2 font-medium">Banner / Version</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-[#334155]/70">
                            {selectedAssessment.results.map((obs) => (
                              <tr key={obs.id}>
                                <td className="tabular-mono py-2 pr-3 text-slate-100">
                                  {obs.host_ip ?? obs.ip_address ?? '—'}
                                </td>
                                <td className="tabular-mono py-2 pr-3 text-cyan-300">
                                  {obs.port ?? '—'}/{obs.protocol}
                                </td>
                                <td className="py-2 pr-3">
                                  <StatusBadge value={obs.state} />
                                </td>
                                <td className="py-2 pr-3 text-slate-200">
                                  {obs.service_name ?? 'unknown'}
                                </td>
                                <td className="tabular-mono py-2 text-slate-400">
                                  {obs.banner || obs.service_version || obs.version || obs.product || '—'}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                </>
              )}
            </div>
          </div>

          {/* Security Findings Table */}
          <section className="rounded-xl border border-[#334155] bg-[#1E293B] p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <ShieldAlert className="h-4 w-4 text-amber-400" />
                <h2 className="text-sm font-semibold text-slate-100">Security Findings</h2>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <select
                  value={findingSeverityFilter}
                  onChange={(e) => {
                    setFindingSeverityFilter(e.target.value)
                    setFindingsPage(1)
                  }}
                  aria-label="Filter findings by severity"
                  className="rounded-lg border border-[#334155] bg-[#0B1120] px-3 py-1.5 text-xs text-slate-100"
                >
                  <option value="">All Severities</option>
                  <option value="critical">Critical</option>
                  <option value="high">High</option>
                  <option value="medium">Medium</option>
                  <option value="low">Low</option>
                  <option value="informational">Informational</option>
                </select>

                <select
                  value={findingStatusFilter}
                  onChange={(e) => {
                    setFindingStatusFilter(e.target.value)
                    setFindingsPage(1)
                  }}
                  aria-label="Filter findings by status"
                  className="rounded-lg border border-[#334155] bg-[#0B1120] px-3 py-1.5 text-xs text-slate-100"
                >
                  <option value="">All Statuses</option>
                  {FINDING_STATUSES.map((s) => (
                    <option key={s} value={s}>
                      {s.replace(/_/g, ' ')}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {findings.length === 0 ? (
              <EmptyState
                title="No security findings"
                description="Port assessment findings with evidence, classification reason, and remediation appear here."
              />
            ) : (
              <>
                <div className="space-y-3">
                  {findings.map((finding) => (
                    <div
                      key={finding.id}
                      className="rounded-lg border border-[#334155] bg-[#111827] p-4 space-y-2"
                    >
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="space-y-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <StatusBadge value={finding.severity} kind="severity" />
                            <StatusBadge value={finding.status} />
                            {(finding.host_ip || finding.ip_address) && (
                              <span className="tabular-mono text-xs text-cyan-300">
                                {finding.host_ip ?? finding.ip_address}
                                {finding.port ? `:${finding.port}` : ''}
                              </span>
                            )}
                          </div>
                          <h3 className="text-sm font-semibold text-slate-100">{finding.title}</h3>
                        </div>

                        <select
                          value={finding.status}
                          onChange={(e) =>
                            void handleFindingStatusChange(
                              finding.id,
                              e.target.value as FindingStatus,
                            )
                          }
                          aria-label={`Update status for ${finding.title}`}
                          className="rounded-lg border border-[#334155] bg-[#0B1120] px-2.5 py-1.5 text-xs text-slate-100"
                        >
                          {FINDING_STATUSES.map((s) => (
                            <option key={s} value={s}>
                              {s.replace(/_/g, ' ')}
                            </option>
                          ))}
                        </select>
                      </div>

                      {finding.description && (
                        <p className="text-xs text-slate-300">{finding.description}</p>
                      )}

                      <div className="grid grid-cols-1 gap-3 pt-1 text-xs md:grid-cols-3">
                        <div className="rounded border border-[#334155]/70 bg-[#0B1120] p-2.5">
                          <p className="text-[11px] font-semibold uppercase text-slate-400">
                            Evidence
                          </p>
                          <p className="tabular-mono mt-1 text-slate-200">
                            {finding.evidence ?? 'N/A'}
                          </p>
                        </div>
                        <div className="rounded border border-[#334155]/70 bg-[#0B1120] p-2.5">
                          <p className="text-[11px] font-semibold uppercase text-slate-400">
                            Classification Reason
                          </p>
                          <p className="mt-1 text-slate-200">
                            {finding.classification_reason ?? 'N/A'}
                          </p>
                        </div>
                        <div className="rounded border border-[#334155]/70 bg-[#0B1120] p-2.5">
                          <p className="text-[11px] font-semibold uppercase text-slate-400">
                            Remediation
                          </p>
                          <p className="mt-1 text-slate-200">{finding.remediation ?? 'N/A'}</p>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
                <Pagination meta={findingsMeta} onPageChange={setFindingsPage} />
              </>
            )}
          </section>
        </>
      )}
    </div>
  )
}
