import { useCallback, useEffect, useState } from 'react'
import { History, RefreshCw } from 'lucide-react'
import { Pagination } from '../components/ui/Pagination'
import { EmptyState, ErrorState, LoadingState } from '../components/ui/StateViews'
import { StatusBadge } from '../components/ui/StatusBadge'
import { apiClient } from '../services/api'
import type { AuditLog, PaginationMeta } from '../types/api'
import { extractErrorMessage, formatTimestamp } from '../utils/format'

export function AuditLogsPage() {
  const [logs, setLogs] = useState<AuditLog[]>([])
  const [meta, setMeta] = useState<PaginationMeta>({
    total: 0,
    page: 1,
    per_page: 25,
    total_pages: 1,
  })
  const [actionFilter, setActionFilter] = useState('')
  const [resourceFilter, setResourceFilter] = useState('')
  const [outcomeFilter, setOutcomeFilter] = useState('')
  const [page, setPage] = useState(1)

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadLogs = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await apiClient.listAuditLogs({
        action: actionFilter.trim() || undefined,
        resource_type: resourceFilter || undefined,
        outcome: outcomeFilter || undefined,
        page,
        per_page: 25,
      })
      setLogs(res.data)
      setMeta(res.meta)
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [actionFilter, resourceFilter, outcomeFilter, page])

  useEffect(() => {
    void loadLogs()
  }, [loadLogs])

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#334155] bg-[#1E293B] p-4">
        <div className="flex flex-wrap items-center gap-3">
          <input
            type="text"
            value={actionFilter}
            onChange={(e) => {
              setActionFilter(e.target.value)
              setPage(1)
            }}
            placeholder="Filter action (e.g. scope.create)"
            aria-label="Filter by action"
            className="rounded-lg border border-[#334155] bg-[#0B1120] px-3 py-2 text-xs text-slate-100 placeholder:text-slate-500"
          />

          <select
            value={resourceFilter}
            onChange={(e) => {
              setResourceFilter(e.target.value)
              setPage(1)
            }}
            aria-label="Filter by resource type"
            className="rounded-lg border border-[#334155] bg-[#0B1120] px-3 py-2 text-xs text-slate-100"
          >
            <option value="">All Resource Types</option>
            <option value="device">Device</option>
            <option value="monitoring_job">Monitoring Job</option>
            <option value="monitoring">Monitoring</option>
            <option value="assessment">Assessment</option>
            <option value="finding">Finding</option>
            <option value="alert">Alert</option>
            <option value="scope">Scope</option>
            <option value="setting">Setting</option>
          </select>

          <select
            value={outcomeFilter}
            onChange={(e) => {
              setOutcomeFilter(e.target.value)
              setPage(1)
            }}
            aria-label="Filter by outcome"
            className="rounded-lg border border-[#334155] bg-[#0B1120] px-3 py-2 text-xs text-slate-100"
          >
            <option value="">All Outcomes</option>
            <option value="success">Success</option>
            <option value="rejected">Rejected / Blocked</option>
            <option value="failed">Failed</option>
          </select>
        </div>

        <button
          type="button"
          onClick={() => void loadLogs()}
          className="inline-flex items-center gap-1.5 rounded-lg border border-[#334155] bg-[#111827] px-3 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </button>
      </div>

      {loading ? (
        <LoadingState message="Loading audit logs..." />
      ) : error ? (
        <ErrorState title="Failed to load audit logs" message={error} onRetry={loadLogs} />
      ) : logs.length === 0 ? (
        <EmptyState
          title="No audit log entries found"
          description="State changes and ScopeGuard rejections are automatically recorded here."
          icon={<History className="h-5 w-5" />}
        />
      ) : (
        <div className="rounded-xl border border-[#334155] bg-[#1E293B] p-4">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#334155] text-slate-400">
                  <th className="pb-3 font-medium">Timestamp</th>
                  <th className="pb-3 font-medium">Actor</th>
                  <th className="pb-3 font-medium">Action</th>
                  <th className="pb-3 font-medium">Resource</th>
                  <th className="pb-3 font-medium">Outcome</th>
                  <th className="pb-3 font-medium">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#334155]/70">
                {logs.map((log) => {
                  const sourceIp =
                    log.source_ip ??
                    (typeof log.details?.source_ip === 'string' ? log.details.source_ip : null)
                  return (
                    <tr key={log.id} className="hover:bg-slate-800/40">
                      <td className="tabular-mono py-2.5 pr-3 text-slate-300 whitespace-nowrap">
                        {formatTimestamp(log.created_at)}
                      </td>
                      <td className="py-2.5 pr-3 text-slate-200">
                        <span>{log.actor}</span>
                        {sourceIp && (
                          <span className="tabular-mono ml-1.5 text-[11px] text-slate-400">
                            ({sourceIp})
                          </span>
                        )}
                      </td>
                      <td className="tabular-mono py-2.5 pr-3 font-medium text-cyan-300">
                        {log.action}
                      </td>
                      <td className="tabular-mono py-2.5 pr-3 text-slate-300">
                        {log.resource_type}
                        {log.resource_id ? ` #${log.resource_id}` : ''}
                      </td>
                      <td className="py-2.5 pr-3">
                        <StatusBadge value={log.outcome || log.status} kind="outcome" />
                      </td>
                      <td className="tabular-mono py-2.5 text-[11px] text-slate-400 max-w-md truncate">
                        {Object.keys(log.details || {}).length > 0
                          ? JSON.stringify(log.details)
                          : '—'}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
          <Pagination meta={meta} onPageChange={setPage} />
        </div>
      )}
    </div>
  )
}
