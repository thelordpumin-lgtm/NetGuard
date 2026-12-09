import { useCallback, useEffect, useState } from 'react'
import { Plus, Save, Shield, Trash2 } from 'lucide-react'
import { ConfirmDialog } from '../components/ui/ConfirmDialog'
import { EmptyState, ErrorState, LoadingState } from '../components/ui/StateViews'
import { StatusBadge } from '../components/ui/StatusBadge'
import { useToast } from '../components/ui/ToastProvider'
import { useAppMode } from '../context/ModeContext'
import { apiClient } from '../services/api'
import type { AppSettings, AuthorizedScope } from '../types/api'
import { extractErrorMessage } from '../utils/format'

const INPUT_CLASS =
  'w-full rounded-xl border border-white/10 bg-[#0B0D11] px-3 py-2 text-xs text-zinc-100 placeholder:text-zinc-500 focus:border-[#8CEB34]/60 focus:outline-none transition-colors'

export function SettingsPage() {
  const { setDemoModeOverride, refreshHealth, refreshSummaryMeta } = useAppMode()
  const { pushToast } = useToast()

  const [settings, setSettings] = useState<AppSettings | null>(null)
  const [savedDemoMode, setSavedDemoMode] = useState<boolean>(true)
  const [scopes, setScopes] = useState<AuthorizedScope[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [savingSettings, setSavingSettings] = useState(false)
  const [settingsError, setSettingsError] = useState<string | null>(null)
  const [confirmLeaveDemoOpen, setConfirmLeaveDemoOpen] = useState(false)

  // New Scope form
  const [scopeName, setScopeName] = useState('')
  const [scopeCidr, setScopeCidr] = useState('')
  const [scopeMaxHosts, setScopeMaxHosts] = useState(64)
  const [scopeServices, setScopeServices] = useState('ssh,https')
  const [scopeDescription, setScopeDescription] = useState('')
  const [scopeIsDemo, setScopeIsDemo] = useState(false)
  const [scopeError, setScopeError] = useState<string | null>(null)
  const [creatingScope, setCreatingScope] = useState(false)

  const [deleteScopeTarget, setDeleteScopeTarget] = useState<AuthorizedScope | null>(null)

  const loadAll = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [settingsRes, scopesRes] = await Promise.all([
        apiClient.getSettings(),
        apiClient.listScopes(),
      ])
      setSettings(settingsRes)
      setSavedDemoMode(settingsRes.demo_mode)
      setScopes(scopesRes)
      setDemoModeOverride(settingsRes.demo_mode)
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }, [setDemoModeOverride])

  useEffect(() => {
    void loadAll()
  }, [loadAll])

  const commitSaveSettings = async () => {
    if (!settings) return
    setSavingSettings(true)
    setSettingsError(null)
    try {
      const updated = await apiClient.updateSettings(settings)
      setSettings(updated)
      setSavedDemoMode(updated.demo_mode)
      setDemoModeOverride(updated.demo_mode)
      void refreshHealth()
      void refreshSummaryMeta()
      pushToast({
        variant: 'success',
        title: 'Settings saved',
        description: updated.demo_mode
          ? 'Demo Data Mode (RFC 5737) is active.'
          : 'Authorized Lab Mode is active.',
      })
    } catch (err) {
      const msg = extractErrorMessage(err)
      setSettingsError(msg)
      pushToast({ variant: 'error', title: 'Failed to save settings', description: msg })
    } finally {
      setSavingSettings(false)
      setConfirmLeaveDemoOpen(false)
    }
  }

  const handleSaveSettingsSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!settings) return
    if (savedDemoMode && !settings.demo_mode) {
      setConfirmLeaveDemoOpen(true)
      return
    }
    void commitSaveSettings()
  }

  const handleCreateScope = async (e: React.FormEvent) => {
    e.preventDefault()
    setScopeError(null)
    setCreatingScope(true)
    try {
      const expectedServices = scopeServices
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean)
      await apiClient.createScope({
        name: scopeName.trim(),
        cidr: scopeCidr.trim(),
        max_hosts: scopeMaxHosts,
        expected_services: expectedServices,
        description: scopeDescription.trim() || null,
        is_active: true,
        is_demo_scope: scopeIsDemo,
      })
      pushToast({ variant: 'success', title: 'Authorized scope added', description: scopeCidr })
      setScopeName('')
      setScopeCidr('')
      setScopeDescription('')
      await loadAll()
    } catch (err) {
      const msg = extractErrorMessage(err)
      setScopeError(msg)
      pushToast({ variant: 'error', title: 'Scope rejected by ScopeGuard', description: msg })
    } finally {
      setCreatingScope(false)
    }
  }

  const handleToggleScope = async (scope: AuthorizedScope) => {
    setScopeError(null)
    try {
      await apiClient.updateScope(scope.id, { is_active: !scope.is_active })
      await loadAll()
    } catch (err) {
      const msg = extractErrorMessage(err)
      setScopeError(msg)
    }
  }

  const handleDeleteScope = async () => {
    if (!deleteScopeTarget) return
    try {
      await apiClient.deleteScope(deleteScopeTarget.id)
      pushToast({ variant: 'success', title: 'Scope deleted' })
      setDeleteScopeTarget(null)
      await loadAll()
    } catch (err) {
      pushToast({
        variant: 'error',
        title: 'Failed to delete scope',
        description: extractErrorMessage(err),
      })
    }
  }

  if (loading) {
    return <LoadingState message="Loading settings and authorized scopes..." />
  }

  if (error || !settings) {
    return (
      <ErrorState
        title="Failed to load settings"
        message={error ?? 'Settings unavailable'}
        onRetry={loadAll}
      />
    )
  }

  return (
    <div className="space-y-6">
      {/* System & Monitoring Settings */}
      <form
        onSubmit={handleSaveSettingsSubmit}
        className="space-y-5 rounded-2xl border border-white/[0.08] bg-[#12151B] p-5"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-white">
              Monitoring Thresholds &amp; Mode Settings
            </h2>
            <p className="text-xs text-zinc-400">
              Configure polling cadence, alert thresholds, report metadata, and Demo Mode safety.
            </p>
          </div>
          <button
            type="submit"
            disabled={savingSettings}
            className="inline-flex items-center gap-2 rounded-full bg-[#8CEB34] px-4 py-2 text-xs font-semibold text-[#060709] transition-colors hover:bg-[#9EF24B] disabled:opacity-50"
          >
            <Save className="h-3.5 w-3.5" />
            {savingSettings ? 'Saving...' : 'Save Settings'}
          </button>
        </div>

        {settingsError && (
          <div
            role="alert"
            className="rounded-xl border border-rose-500/40 bg-rose-950/40 px-4 py-2.5 text-xs text-rose-200"
          >
            {settingsError}
          </div>
        )}

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label
              htmlFor="setting-interval"
              className="mb-1.5 block text-xs font-medium text-zinc-300"
            >
              Monitoring Interval (10–3600s)
            </label>
            <input
              id="setting-interval"
              type="number"
              min={10}
              max={3600}
              value={settings.monitoring_interval_seconds}
              onChange={(e) =>
                setSettings((s) =>
                  s ? { ...s, monitoring_interval_seconds: Number(e.target.value) } : s,
                )
              }
              className={`tabular-mono ${INPUT_CLASS}`}
            />
          </div>

          <div>
            <label
              htmlFor="setting-latency"
              className="mb-1.5 block text-xs font-medium text-zinc-300"
            >
              Latency Threshold (ms)
            </label>
            <input
              id="setting-latency"
              type="number"
              step="0.5"
              min={1}
              max={10000}
              value={settings.latency_threshold_ms}
              onChange={(e) =>
                setSettings((s) =>
                  s ? { ...s, latency_threshold_ms: Number(e.target.value) } : s,
                )
              }
              className={`tabular-mono ${INPUT_CLASS}`}
            />
          </div>

          <div>
            <label htmlFor="setting-loss" className="mb-1.5 block text-xs font-medium text-zinc-300">
              Packet Loss Threshold (%)
            </label>
            <input
              id="setting-loss"
              type="number"
              step="0.5"
              min={0}
              max={100}
              value={settings.packet_loss_threshold_pct}
              onChange={(e) =>
                setSettings((s) =>
                  s ? { ...s, packet_loss_threshold_pct: Number(e.target.value) } : s,
                )
              }
              className={`tabular-mono ${INPUT_CLASS}`}
            />
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label
              htmlFor="setting-report-title"
              className="mb-1.5 block text-xs font-medium text-zinc-300"
            >
              Report Title
            </label>
            <input
              id="setting-report-title"
              type="text"
              value={settings.report_title}
              onChange={(e) =>
                setSettings((s) => (s ? { ...s, report_title: e.target.value } : s))
              }
              className={INPUT_CLASS}
            />
          </div>

          <div className="flex flex-col justify-center gap-2.5 pt-2">
            <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-zinc-200">
              <input
                type="checkbox"
                checked={settings.report_include_limitations}
                onChange={(e) =>
                  setSettings((s) =>
                    s ? { ...s, report_include_limitations: e.target.checked } : s,
                  )
                }
                className="h-4 w-4 rounded border-white/20 bg-[#0B0D11] accent-[#8CEB34]"
              />
              Include technical limitations section in generated reports
            </label>

            <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-semibold text-[#9EF24B]">
              <input
                type="checkbox"
                checked={settings.demo_mode}
                onChange={(e) =>
                  setSettings((s) => (s ? { ...s, demo_mode: e.target.checked } : s))
                }
                className="h-4 w-4 rounded border-white/20 bg-[#0B0D11] accent-[#8CEB34]"
              />
              Demo Data Mode (RFC 5737 safe simulation — zero live packets)
            </label>
          </div>
        </div>
      </form>

      {/* Authorized Lab Scopes Manager */}
      <section className="space-y-5 rounded-2xl border border-white/[0.08] bg-[#12151B] p-5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-full border border-[#8CEB34]/30 bg-[#8CEB34]/10 text-[#8CEB34]">
            <Shield className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-white">Authorized Lab Scopes</h2>
            <p className="text-xs text-zinc-400">
              Only RFC 5737 (Demo Scope) or RFC 1918 / Loopback private CIDRs (/24 or smaller) are
              permitted by ScopeGuard. Public IPs return 403 Forbidden.
            </p>
          </div>
        </div>

        {scopeError && (
          <div
            role="alert"
            className="rounded-xl border border-rose-500/40 bg-rose-950/50 px-4 py-3 text-xs text-rose-200"
          >
            <strong>ScopeGuard Error:</strong> {scopeError}
          </div>
        )}

        <form
          onSubmit={(e) => void handleCreateScope(e)}
          className="grid grid-cols-1 gap-3 rounded-xl border border-white/[0.08] bg-[#0B0D11] p-4 sm:grid-cols-6"
        >
          <div className="sm:col-span-2">
            <label htmlFor="scope-name" className="mb-1.5 block text-xs font-medium text-zinc-300">
              Scope Name *
            </label>
            <input
              id="scope-name"
              type="text"
              required
              value={scopeName}
              onChange={(e) => setScopeName(e.target.value)}
              placeholder="Home Lab VLAN 10"
              className="w-full rounded-xl border border-white/10 bg-[#12151B] px-3 py-2 text-xs text-zinc-100 placeholder:text-zinc-500 focus:border-[#8CEB34]/60 focus:outline-none"
            />
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="scope-cidr" className="mb-1.5 block text-xs font-medium text-zinc-300">
              CIDR *
            </label>
            <input
              id="scope-cidr"
              type="text"
              required
              value={scopeCidr}
              onChange={(e) => setScopeCidr(e.target.value)}
              placeholder="192.168.10.0/24"
              className="tabular-mono w-full rounded-xl border border-white/10 bg-[#12151B] px-3 py-2 text-xs text-zinc-100 placeholder:text-zinc-500 focus:border-[#8CEB34]/60 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="scope-max" className="mb-1.5 block text-xs font-medium text-zinc-300">
              Max Hosts
            </label>
            <input
              id="scope-max"
              type="number"
              min={1}
              max={254}
              value={scopeMaxHosts}
              onChange={(e) => setScopeMaxHosts(Number(e.target.value))}
              className="tabular-mono w-full rounded-xl border border-white/10 bg-[#12151B] px-3 py-2 text-xs text-zinc-100 focus:border-[#8CEB34]/60 focus:outline-none"
            />
          </div>

          <div>
            <label
              htmlFor="scope-services"
              className="mb-1.5 block text-xs font-medium text-zinc-300"
            >
              Expected Services
            </label>
            <input
              id="scope-services"
              type="text"
              value={scopeServices}
              onChange={(e) => setScopeServices(e.target.value)}
              placeholder="ssh,https"
              className="w-full rounded-xl border border-white/10 bg-[#12151B] px-3 py-2 text-xs text-zinc-100 placeholder:text-zinc-500 focus:border-[#8CEB34]/60 focus:outline-none"
            />
          </div>

          <div className="sm:col-span-4">
            <input
              type="text"
              value={scopeDescription}
              onChange={(e) => setScopeDescription(e.target.value)}
              placeholder="Optional scope authorization description..."
              aria-label="Scope description"
              className="w-full rounded-xl border border-white/10 bg-[#12151B] px-3 py-2 text-xs text-zinc-100 placeholder:text-zinc-500 focus:border-[#8CEB34]/60 focus:outline-none"
            />
          </div>

          <div className="flex items-center sm:col-span-1">
            <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-zinc-300">
              <input
                type="checkbox"
                checked={scopeIsDemo}
                onChange={(e) => setScopeIsDemo(e.target.checked)}
                className="h-4 w-4 rounded border-white/20 bg-[#12151B] accent-[#8CEB34]"
              />
              Demo Scope
            </label>
          </div>

          <div className="flex justify-end sm:col-span-1">
            <button
              type="submit"
              disabled={creatingScope}
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-full bg-white px-3.5 py-2 text-xs font-semibold text-[#090B0E] transition-colors hover:bg-zinc-200 disabled:opacity-50"
            >
              <Plus className="h-3.5 w-3.5" />
              Add Scope
            </button>
          </div>
        </form>

        {scopes.length === 0 ? (
          <EmptyState
            title="No authorized scopes defined"
            description="Add an RFC 5737 demo scope or RFC 1918 private lab scope."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-white/[0.08] text-zinc-400">
                  <th className="pb-2.5 font-medium">Name</th>
                  <th className="pb-2.5 font-medium">CIDR</th>
                  <th className="pb-2.5 font-medium">Type</th>
                  <th className="pb-2.5 font-medium">Max Hosts</th>
                  <th className="pb-2.5 font-medium">Status</th>
                  <th className="pb-2.5 text-right font-medium">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.06]">
                {scopes.map((scope) => (
                  <tr key={scope.id} className="transition-colors hover:bg-white/[0.02]">
                    <td className="py-2.5 pr-3 font-medium text-white">{scope.name}</td>
                    <td className="tabular-mono py-2.5 pr-3 font-medium text-[#8CEB34]">
                      {scope.cidr}
                    </td>
                    <td className="py-2.5 pr-3 text-zinc-300">
                      {scope.is_demo_scope ? 'RFC 5737 Demo' : 'Private Lab'}
                    </td>
                    <td className="tabular-mono py-2.5 pr-3 text-zinc-300">{scope.max_hosts}</td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge value={scope.is_active ? 'online' : 'idle'} />
                    </td>
                    <td className="py-2.5 text-right">
                      <div className="inline-flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() => void handleToggleScope(scope)}
                          className="rounded-full border border-white/10 bg-[#161A21] px-3 py-1 text-[11px] font-medium text-zinc-200 transition-colors hover:bg-white/10"
                        >
                          {scope.is_active ? 'Disable' : 'Enable'}
                        </button>
                        <button
                          type="button"
                          onClick={() => setDeleteScopeTarget(scope)}
                          aria-label={`Delete scope ${scope.name}`}
                          className="rounded-full border border-rose-500/30 bg-rose-500/10 p-1.5 text-rose-300 transition-colors hover:bg-rose-500/20"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <ConfirmDialog
        open={confirmLeaveDemoOpen}
        title="Disable Demo Data Mode?"
        description="Leaving Demo Data Mode (RFC 5737) enables live ICMP/TCP probing and assessments strictly against active Authorized Lab Scopes (RFC 1918 / loopback). Ensure you have explicit authorization for every configured lab scope before continuing."
        confirmLabel="Switch to Authorized Lab Mode"
        variant="warning"
        loading={savingSettings}
        onConfirm={() => void commitSaveSettings()}
        onCancel={() => setConfirmLeaveDemoOpen(false)}
      />

      <ConfirmDialog
        open={Boolean(deleteScopeTarget)}
        title="Delete Authorized Scope"
        description={
          deleteScopeTarget
            ? `Remove scope "${deleteScopeTarget.name}" (${deleteScopeTarget.cidr})? Targets in this CIDR will no longer be authorized.`
            : ''
        }
        confirmLabel="Delete Scope"
        onConfirm={() => void handleDeleteScope()}
        onCancel={() => setDeleteScopeTarget(null)}
      />
    </div>
  )
}
