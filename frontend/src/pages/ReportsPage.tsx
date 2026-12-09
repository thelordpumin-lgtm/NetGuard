import { useCallback, useEffect, useState } from 'react'
import { Download, FileText, Printer, RefreshCw } from 'lucide-react'
import { EmptyState, ErrorState, LoadingState } from '../components/ui/StateViews'
import { StatusBadge } from '../components/ui/StatusBadge'
import { apiClient } from '../services/api'
import type { ReportSummary } from '../types/api'
import { extractErrorMessage, formatTimestamp, getTimeRangeBounds } from '../utils/format'

type TimeRangeKey = '1h' | '6h' | '24h' | '7d' | 'all'

function renderSummaryEntries(obj: Record<string, unknown>): Array<[string, string]> {
  return Object.entries(obj).map(([key, val]) => {
    const label = key
      .replace(/_/g, ' ')
      .replace(/\b\w/g, (char) => char.toUpperCase())
    if (val === null || val === undefined) return [label, 'N/A']
    if (typeof val === 'object') return [label, JSON.stringify(val)]
    return [label, String(val)]
  })
}

export function ReportsPage() {
  const [timeRange, setTimeRange] = useState<TimeRangeKey>('24h')
  const [report, setReport] = useState<ReportSummary | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadReport = useCallback(async () => {
    setLoading(true)
    setError(null)
    const bounds = getTimeRangeBounds(timeRange)
    try {
      const data = await apiClient.getReportSummary(bounds)
      setReport(data)
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [timeRange])

  useEffect(() => {
    void loadReport()
  }, [loadReport])

  const bounds = getTimeRangeBounds(timeRange)

  const exportButtons: Array<{
    type: 'summary' | 'monitoring' | 'devices' | 'findings'
    label: string
  }> = [
    { type: 'summary', label: 'Export Summary CSV' },
    { type: 'monitoring', label: 'Export Monitoring CSV' },
    { type: 'devices', label: 'Export Devices CSV' },
    { type: 'findings', label: 'Export Findings CSV' },
  ]

  return (
    <div className="space-y-6">
      {/* Controls (Hidden in Print) */}
      <div className="no-print flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#334155] bg-[#1E293B] p-4">
        <div className="flex flex-wrap items-center gap-3">
          <select
            value={timeRange}
            onChange={(e) => setTimeRange(e.target.value as TimeRangeKey)}
            aria-label="Report monitoring period"
            className="rounded-lg border border-[#334155] bg-[#0B1120] px-3 py-2 text-xs text-slate-100"
          >
            <option value="1h">Last 1 Hour</option>
            <option value="6h">Last 6 Hours</option>
            <option value="24h">Last 24 Hours</option>
            <option value="7d">Last 7 Days</option>
            <option value="all">All Time</option>
          </select>

          <button
            type="button"
            onClick={() => void loadReport()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#334155] bg-[#111827] px-3 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh Report
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {exportButtons.map((btn) => (
            <a
              key={btn.type}
              href={apiClient.getReportExportCsvUrl({
                report_type: btn.type,
                start_time: bounds.start_time,
                end_time: bounds.end_time,
              })}
              download={`netguard-${btn.type}.csv`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-3 py-2 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/20"
            >
              <Download className="h-3.5 w-3.5" />
              {btn.label}
            </a>
          ))}

          <button
            type="button"
            onClick={() => window.print()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-500"
          >
            <Printer className="h-3.5 w-3.5" />
            Print / Save PDF
          </button>
        </div>
      </div>

      {loading ? (
        <LoadingState message="Generating structured audit report..." />
      ) : error ? (
        <ErrorState title="Failed to generate report" message={error} onRetry={loadReport} />
      ) : !report ? (
        <EmptyState
          title="Report unavailable"
          description="No summary report payload was returned."
          icon={<FileText className="h-5 w-5" />}
        />
      ) : (
        <article className="space-y-6">
          {/* 1. Report Header & Monitoring Period */}
          <section className="print-surface print-break-avoid rounded-xl border border-[#334155] bg-[#1E293B] p-6">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-cyan-400">
                  1. Executive Report Header &amp; Monitoring Period
                </p>
                <h2 className="print-text-dark mt-1 text-xl font-bold text-white">
                  {report.title}
                </h2>
                <p className="print-text-muted tabular-mono mt-1 text-xs text-slate-400">
                  Generated: {formatTimestamp(report.generated_at)}
                </p>
              </div>
              <span className="rounded-full border border-cyan-500/40 bg-cyan-500/15 px-3 py-1 text-xs font-bold text-cyan-300">
                {report.demo_mode ? 'DEMO DATA MODE (RFC 5737)' : 'AUTHORIZED LAB MODE'}
              </span>
            </div>

            <div className="mt-4 grid grid-cols-1 gap-3 text-xs sm:grid-cols-3">
              <div className="rounded-lg border border-[#334155] bg-[#111827] p-3 print-surface">
                <p className="text-slate-400 print-text-muted">Period Start</p>
                <p className="tabular-mono mt-1 font-medium text-slate-100 print-text-dark">
                  {formatTimestamp(report.monitoring_period?.start_time)}
                </p>
              </div>
              <div className="rounded-lg border border-[#334155] bg-[#111827] p-3 print-surface">
                <p className="text-slate-400 print-text-muted">Period End</p>
                <p className="tabular-mono mt-1 font-medium text-slate-100 print-text-dark">
                  {formatTimestamp(report.monitoring_period?.end_time)}
                </p>
              </div>
              <div className="rounded-lg border border-[#334155] bg-[#111827] p-3 print-surface">
                <p className="text-slate-400 print-text-muted">Scope Mode</p>
                <p className="mt-1 font-medium text-slate-100 print-text-dark">
                  {report.demo_mode ? 'Simulated RFC 5737 Lab' : 'Authorized Private Lab'}
                </p>
              </div>
            </div>
          </section>

          {/* 2. Authorized Scopes */}
          <section className="print-surface print-break-avoid rounded-xl border border-[#334155] bg-[#1E293B] p-6">
            <h3 className="text-sm font-semibold text-cyan-400">2. Authorized Scopes</h3>
            {report.authorized_scopes.length === 0 ? (
              <p className="mt-2 text-xs text-slate-400 print-text-muted">
                No authorized scopes registered.
              </p>
            ) : (
              <div className="mt-3 overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[#334155] text-slate-400 print-text-muted">
                      <th className="pb-2 font-medium">Name</th>
                      <th className="pb-2 font-medium">CIDR</th>
                      <th className="pb-2 font-medium">Max Hosts</th>
                      <th className="pb-2 font-medium">Mode</th>
                      <th className="pb-2 font-medium">Active</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#334155]/70">
                    {report.authorized_scopes.map((scope, idx) => (
                      <tr key={scope.id ?? idx}>
                        <td className="py-2 pr-3 font-medium text-slate-100 print-text-dark">
                          {scope.name ?? 'Scope'}
                        </td>
                        <td className="tabular-mono py-2 pr-3 text-cyan-300 print-text-dark">
                          {scope.cidr ?? 'N/A'}
                        </td>
                        <td className="tabular-mono py-2 pr-3 text-slate-300 print-text-dark">
                          {scope.max_hosts ?? 'N/A'}
                        </td>
                        <td className="py-2 pr-3 text-slate-300 print-text-dark">
                          {scope.is_demo_scope ? 'RFC 5737 Demo' : 'Authorized Lab'}
                        </td>
                        <td className="py-2 text-slate-300 print-text-dark">
                          {scope.is_active ? 'Yes' : 'No'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          {/* 3, 4, 5 Summary Grids */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <section className="print-surface print-break-avoid rounded-xl border border-[#334155] bg-[#1E293B] p-5">
              <h3 className="text-sm font-semibold text-cyan-400">
                3. Device Inventory Summary
              </h3>
              <dl className="mt-3 space-y-2 text-xs">
                {renderSummaryEntries(report.device_inventory_summary).map(([k, v]) => (
                  <div key={k} className="flex items-center justify-between gap-2">
                    <dt className="text-slate-400 print-text-muted">{k}</dt>
                    <dd className="tabular-mono font-semibold text-slate-100 print-text-dark">
                      {v}
                    </dd>
                  </div>
                ))}
              </dl>
            </section>

            <section className="print-surface print-break-avoid rounded-xl border border-[#334155] bg-[#1E293B] p-5">
              <h3 className="text-sm font-semibold text-cyan-400">4. Availability Summary</h3>
              <dl className="mt-3 space-y-2 text-xs">
                {renderSummaryEntries(report.availability_summary).map(([k, v]) => (
                  <div key={k} className="flex items-center justify-between gap-2">
                    <dt className="text-slate-400 print-text-muted">{k}</dt>
                    <dd className="tabular-mono font-semibold text-slate-100 print-text-dark">
                      {v}
                    </dd>
                  </div>
                ))}
              </dl>
            </section>

            <section className="print-surface print-break-avoid rounded-xl border border-[#334155] bg-[#1E293B] p-5">
              <h3 className="text-sm font-semibold text-cyan-400">5. Performance Metrics</h3>
              <dl className="mt-3 space-y-2 text-xs">
                {renderSummaryEntries(report.performance_metrics).map(([k, v]) => (
                  <div key={k} className="flex items-center justify-between gap-2">
                    <dt className="text-slate-400 print-text-muted">{k}</dt>
                    <dd className="tabular-mono font-semibold text-slate-100 print-text-dark">
                      {v}
                    </dd>
                  </div>
                ))}
              </dl>
            </section>
          </div>

          {/* 6. Security Findings Summary & Table */}
          <section className="print-surface print-break-avoid rounded-xl border border-[#334155] bg-[#1E293B] p-6 space-y-4">
            <h3 className="text-sm font-semibold text-cyan-400">6. Security Findings Summary</h3>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {renderSummaryEntries(report.security_findings_summary).map(([k, v]) => (
                <div
                  key={k}
                  className="rounded-lg border border-[#334155] bg-[#111827] p-3 print-surface"
                >
                  <p className="text-[11px] text-slate-400 print-text-muted">{k}</p>
                  <p className="tabular-mono mt-1 text-base font-bold text-slate-100 print-text-dark">
                    {v}
                  </p>
                </div>
              ))}
            </div>

            {report.findings.length > 0 && (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[#334155] text-slate-400 print-text-muted">
                      <th className="pb-2 font-medium">Severity</th>
                      <th className="pb-2 font-medium">Title</th>
                      <th className="pb-2 font-medium">Target</th>
                      <th className="pb-2 font-medium">Status</th>
                      <th className="pb-2 font-medium">Remediation</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#334155]/70">
                    {report.findings.map((f) => (
                      <tr key={f.id}>
                        <td className="py-2 pr-3">
                          <StatusBadge value={f.severity} kind="severity" />
                        </td>
                        <td className="py-2 pr-3 font-medium text-slate-100 print-text-dark">
                          {f.title}
                        </td>
                        <td className="tabular-mono py-2 pr-3 text-slate-300 print-text-dark">
                          {f.host_ip ?? f.ip_address ?? 'N/A'}
                          {f.port ? `:${f.port}` : ''}
                        </td>
                        <td className="py-2 pr-3">
                          <StatusBadge value={f.status} />
                        </td>
                        <td className="py-2 text-slate-300 print-text-muted">
                          {f.remediation ?? '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          {/* 7. Active Alerts Summary */}
          <section className="print-surface print-break-avoid rounded-xl border border-[#334155] bg-[#1E293B] p-6">
            <h3 className="text-sm font-semibold text-cyan-400">7. Active Alerts Summary</h3>
            <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
              {renderSummaryEntries(report.active_alerts_summary).map(([k, v]) => (
                <div
                  key={k}
                  className="rounded-lg border border-[#334155] bg-[#111827] p-3 print-surface"
                >
                  <p className="text-[11px] text-slate-400 print-text-muted">{k}</p>
                  <p className="tabular-mono mt-1 text-base font-bold text-slate-100 print-text-dark">
                    {v}
                  </p>
                </div>
              ))}
            </div>
          </section>

          {/* 8. Recommended Improvements & Technical Limitations */}
          <section className="print-surface print-break-avoid rounded-xl border border-[#334155] bg-[#1E293B] p-6">
            <h3 className="text-sm font-semibold text-cyan-400">
              8. Recommended Improvements &amp; Technical Limitations
            </h3>
            <div className="mt-4 grid grid-cols-1 gap-6 md:grid-cols-2">
              <div>
                <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-300 print-text-dark">
                  Recommended Improvements
                </h4>
                {report.recommended_improvements.length === 0 ? (
                  <p className="mt-2 text-xs text-slate-400 print-text-muted">
                    No recommendations recorded.
                  </p>
                ) : (
                  <ul className="mt-2 list-disc space-y-1.5 pl-4 text-xs text-slate-300 print-text-dark">
                    {report.recommended_improvements.map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                )}
              </div>

              <div>
                <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-300 print-text-dark">
                  Technical &amp; Scope Limitations
                </h4>
                {report.limitations.length === 0 ? (
                  <p className="mt-2 text-xs text-slate-400 print-text-muted">
                    Limitations section disabled or empty.
                  </p>
                ) : (
                  <ul className="mt-2 list-disc space-y-1.5 pl-4 text-xs text-slate-300 print-text-dark">
                    {report.limitations.map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </section>
        </article>
      )}
    </div>
  )
}
