import { useCallback, useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Loader2, Pencil, Plus, Search, Server, Trash2 } from 'lucide-react'
import { ConfirmDialog } from '../components/ui/ConfirmDialog'
import { DeviceDetailDrawer } from '../components/ui/DeviceDetailDrawer'
import { Modal } from '../components/ui/Modal'
import { Pagination } from '../components/ui/Pagination'
import { EmptyState, ErrorState, LoadingState } from '../components/ui/StateViews'
import { StatusBadge } from '../components/ui/StatusBadge'
import { useToast } from '../components/ui/ToastProvider'
import { apiClient } from '../services/api'
import type { Device, DeviceCreate, DeviceType, PaginationMeta } from '../types/api'
import { extractErrorMessage, formatDeviceTypeLabel, formatMetricNumber } from '../utils/format'

const DEVICE_TYPES: DeviceType[] = [
  'router',
  'switch',
  'access_point',
  'server',
  'computer',
  'workstation',
  'unknown',
]

interface DeviceFormState {
  name: string
  ip_address: string
  mac_address: string
  hostname: string
  device_type: DeviceType
  description: string
  is_monitored: boolean
}

const INITIAL_FORM: DeviceFormState = {
  name: '',
  ip_address: '',
  mac_address: '',
  hostname: '',
  device_type: 'server',
  description: '',
  is_monitored: true,
}

const IPV4_REGEX =
  /^(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(\.(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)){3}$/
const MAC_REGEX = /^([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}$/

function validateDeviceForm(form: DeviceFormState): string | null {
  if (!form.name.trim()) {
    return 'Device name is required.'
  }
  const ip = form.ip_address.trim()
  if (!ip) {
    return 'IP address is required.'
  }
  if (!IPV4_REGEX.test(ip) && !ip.includes(':')) {
    return 'Enter a valid IPv4 (e.g. 192.0.2.10) or IPv6 address.'
  }
  const mac = form.mac_address.trim()
  if (mac && !MAC_REGEX.test(mac)) {
    return 'MAC address must follow AA:BB:CC:DD:EE:FF format.'
  }
  return null
}

export function DevicesPage() {
  const { pushToast } = useToast()

  const [devices, setDevices] = useState<Device[]>([])
  const [meta, setMeta] = useState<PaginationMeta>({
    total: 0,
    page: 1,
    per_page: 15,
    total_pages: 1,
  })
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const hasLoadedRef = useRef(false)

  const [search, setSearch] = useState('')
  const [debouncedSearch, setDebouncedSearch] = useState('')
  const [deviceTypeFilter, setDeviceTypeFilter] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [page, setPage] = useState(1)

  const [modalOpen, setModalOpen] = useState(false)
  const [editingDevice, setEditingDevice] = useState<Device | null>(null)
  const [form, setForm] = useState<DeviceFormState>(INITIAL_FORM)
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const [deleteTarget, setDeleteTarget] = useState<Device | null>(null)
  const [deleting, setDeleting] = useState(false)
  const [drawerDevice, setDrawerDevice] = useState<Device | null>(null)

  useEffect(() => {
    const handle = window.setTimeout(() => {
      setDebouncedSearch(search)
    }, 300)
    return () => window.clearTimeout(handle)
  }, [search])

  const loadDevices = useCallback(async () => {
    if (hasLoadedRef.current) {
      setRefreshing(true)
    } else {
      setLoading(true)
    }
    setError(null)
    try {
      const res = await apiClient.listDevices({
        q: debouncedSearch.trim() || undefined,
        device_type: deviceTypeFilter || undefined,
        status: statusFilter || undefined,
        page,
        per_page: 15,
      })
      setDevices(res.data)
      setMeta(res.meta)
      hasLoadedRef.current = true
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [debouncedSearch, deviceTypeFilter, statusFilter, page])

  useEffect(() => {
    void loadDevices()
  }, [loadDevices])

  const openAddModal = () => {
    setEditingDevice(null)
    setForm(INITIAL_FORM)
    setFormError(null)
    setModalOpen(true)
  }

  const openEditModal = (device: Device) => {
    setEditingDevice(device)
    setForm({
      name: device.name,
      ip_address: device.ip_address,
      mac_address: device.mac_address ?? '',
      hostname: device.hostname ?? '',
      device_type: device.device_type,
      description: device.description ?? '',
      is_monitored: device.is_monitored,
    })
    setFormError(null)
    setModalOpen(true)
  }

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    const validationErr = validateDeviceForm(form)
    if (validationErr) {
      setFormError(validationErr)
      return
    }

    setSubmitting(true)
    setFormError(null)
    const payload: DeviceCreate = {
      name: form.name.trim(),
      ip_address: form.ip_address.trim(),
      mac_address: form.mac_address.trim() || null,
      hostname: form.hostname.trim() || null,
      device_type: form.device_type,
      description: form.description.trim() || null,
      is_monitored: form.is_monitored,
    }

    try {
      if (editingDevice) {
        await apiClient.updateDevice(editingDevice.id, payload)
        pushToast({ variant: 'success', title: 'Device updated', description: payload.name })
      } else {
        await apiClient.createDevice(payload)
        pushToast({ variant: 'success', title: 'Device added', description: payload.name })
      }
      setModalOpen(false)
      await loadDevices()
    } catch (err) {
      setFormError(extractErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return
    setDeleting(true)
    try {
      await apiClient.deleteDevice(deleteTarget.id)
      pushToast({
        variant: 'success',
        title: 'Device deleted',
        description: `${deleteTarget.name} (${deleteTarget.ip_address})`,
      })
      if (drawerDevice?.id === deleteTarget.id) {
        setDrawerDevice(null)
      }
      setDeleteTarget(null)
      await loadDevices()
    } catch (err) {
      pushToast({
        variant: 'error',
        title: 'Failed to delete device',
        description: extractErrorMessage(err),
      })
    } finally {
      setDeleting(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Toolbar */}
      <div className="flex flex-col gap-3 rounded-2xl border border-white/[0.08] bg-[#12151B] p-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-1 flex-wrap items-center gap-3">
          <div className="relative min-w-[220px] flex-1 sm:max-w-xs">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value)
                setPage(1)
              }}
              placeholder="Search name, IP, hostname..."
              aria-label="Search devices"
              className="w-full rounded-full border border-white/10 bg-[#0B0D11] py-2 pl-9 pr-3 text-xs text-zinc-100 placeholder:text-zinc-500 focus:border-[#8CEB34] focus:outline-none"
            />
          </div>

          <select
            value={deviceTypeFilter}
            onChange={(e) => {
              setDeviceTypeFilter(e.target.value)
              setPage(1)
            }}
            aria-label="Filter by device type"
            className="rounded-full border border-white/10 bg-[#0B0D11] px-3 py-2 text-xs text-zinc-100 focus:border-[#8CEB34] focus:outline-none"
          >
            <option value="">All Types</option>
            {DEVICE_TYPES.map((t) => (
              <option key={t} value={t}>
                {formatDeviceTypeLabel(t)}
              </option>
            ))}
          </select>

          <select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value)
              setPage(1)
            }}
            aria-label="Filter by status"
            className="rounded-full border border-white/10 bg-[#0B0D11] px-3 py-2 text-xs text-zinc-100 focus:border-[#8CEB34] focus:outline-none"
          >
            <option value="">All Statuses</option>
            <option value="online">Online</option>
            <option value="degraded">Degraded</option>
            <option value="offline">Offline</option>
            <option value="unknown">Unknown</option>
          </select>

          {refreshing && (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[#8CEB34]/30 bg-[#8CEB34]/10 px-2.5 py-1 text-[11px] font-medium text-[#8CEB34]">
              <Loader2 className="h-3 w-3 animate-spin" />
              Updating...
            </span>
          )}
        </div>

        <button
          type="button"
          onClick={openAddModal}
          className="inline-flex items-center justify-center gap-2 rounded-full bg-[#8CEB34] px-4 py-2 text-xs font-semibold text-[#060709] hover:bg-[#9EF24B]"
        >
          <Plus className="h-4 w-4" />
          Add Device
        </button>
      </div>

      {/* Table Content */}
      {loading ? (
        <LoadingState message="Loading device inventory..." />
      ) : error ? (
        <ErrorState title="Failed to load devices" message={error} onRetry={loadDevices} />
      ) : devices.length === 0 ? (
        <EmptyState
          title="No matching devices found"
          description="Try clearing your search filters or add a new device to monitor."
          icon={<Server className="h-5 w-5" />}
          action={
            <button
              type="button"
              onClick={openAddModal}
              className="rounded-full bg-[#8CEB34] px-4 py-2 text-xs font-semibold text-[#060709] hover:bg-[#9EF24B]"
            >
              Add Device
            </button>
          }
        />
      ) : (
        <div className="rounded-2xl border border-white/[0.08] bg-[#12151B] p-4">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-white/[0.08] text-zinc-400">
                  <th className="pb-3 font-medium">Name</th>
                  <th className="pb-3 font-medium">IP / Hostname</th>
                  <th className="pb-3 font-medium">MAC Address</th>
                  <th className="pb-3 font-medium">Type</th>
                  <th className="pb-3 font-medium">Status</th>
                  <th className="pb-3 font-medium">Monitored</th>
                  <th className="pb-3 text-right font-medium">Latency</th>
                  <th className="pb-3 text-right font-medium">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.06]">
                {devices.map((device) => (
                  <tr
                    key={device.id}
                    onClick={() => setDrawerDevice(device)}
                    className="cursor-pointer transition-colors hover:bg-white/[0.04]"
                  >
                    <td className="py-3 pr-3">
                      <p className="font-semibold text-zinc-100">{device.name}</p>
                      {device.description && (
                        <p className="mt-0.5 max-w-xs truncate text-[11px] text-zinc-400">
                          {device.description}
                        </p>
                      )}
                    </td>
                    <td className="py-3 pr-3">
                      <p className="tabular-mono text-zinc-200">{device.ip_address}</p>
                      {device.hostname && (
                        <p className="tabular-mono text-[11px] text-zinc-400">{device.hostname}</p>
                      )}
                    </td>
                    <td className="tabular-mono py-3 pr-3 text-zinc-300">
                      {device.mac_address ?? '—'}
                    </td>
                    <td className="py-3 pr-3 text-zinc-300">
                      {formatDeviceTypeLabel(device.device_type)}
                    </td>
                    <td className="py-3 pr-3">
                      <StatusBadge value={device.status} />
                    </td>
                    <td className="py-3 pr-3">
                      <span
                        className={`text-xs font-medium ${
                          device.is_monitored ? 'text-[#8CEB34]' : 'text-zinc-500'
                        }`}
                      >
                        {device.is_monitored ? 'Enabled' : 'Paused'}
                      </span>
                    </td>
                    <td className="tabular-mono py-3 pr-3 text-right text-zinc-300">
                      {formatMetricNumber(device.last_latency_ms, ' ms')}
                    </td>
                    <td className="py-3 text-right">
                      <div
                        className="inline-flex items-center gap-1.5"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <button
                          type="button"
                          onClick={() => openEditModal(device)}
                          aria-label={`Edit ${device.name}`}
                          className="rounded-lg border border-white/10 bg-[#0B0D11] p-1.5 text-zinc-300 hover:border-white/25 hover:bg-white/10 hover:text-white"
                        >
                          <Pencil className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => setDeleteTarget(device)}
                          aria-label={`Delete ${device.name}`}
                          className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-1.5 text-rose-300 hover:bg-rose-500/20"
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

          <Pagination meta={meta} onPageChange={setPage} />
        </div>
      )}

      {/* Add / Edit Modal */}
      <Modal
        open={modalOpen}
        title={editingDevice ? `Edit Device: ${editingDevice.name}` : 'Add New Device'}
        subtitle="Register a host or network asset for ICMP/TCP/Demo monitoring."
        onClose={() => setModalOpen(false)}
      >
        <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
          {formError && (
            <div
              role="alert"
              className="rounded-xl border border-rose-500/40 bg-rose-950/50 px-3 py-2 text-xs text-rose-200"
            >
              {formError}
            </div>
          )}

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="device-name" className="mb-1 block text-xs font-medium text-zinc-300">
                Device Name *
              </label>
              <input
                id="device-name"
                type="text"
                value={form.name}
                onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
                placeholder="Core Router 01"
                className="w-full rounded-xl border border-white/10 bg-[#0B0D11] px-3 py-2 text-xs text-zinc-100 focus:border-[#8CEB34] focus:outline-none"
              />
            </div>

            <div>
              <label htmlFor="device-ip" className="mb-1 block text-xs font-medium text-zinc-300">
                IP Address *
              </label>
              <input
                id="device-ip"
                type="text"
                value={form.ip_address}
                onChange={(e) => setForm((f) => ({ ...f, ip_address: e.target.value }))}
                placeholder="192.0.2.10"
                className="tabular-mono w-full rounded-xl border border-white/10 bg-[#0B0D11] px-3 py-2 text-xs text-zinc-100 focus:border-[#8CEB34] focus:outline-none"
              />
            </div>

            <div>
              <label htmlFor="device-mac" className="mb-1 block text-xs font-medium text-zinc-300">
                MAC Address
              </label>
              <input
                id="device-mac"
                type="text"
                value={form.mac_address}
                onChange={(e) => setForm((f) => ({ ...f, mac_address: e.target.value }))}
                placeholder="AA:BB:CC:DD:EE:FF"
                className="tabular-mono w-full rounded-xl border border-white/10 bg-[#0B0D11] px-3 py-2 text-xs text-zinc-100 focus:border-[#8CEB34] focus:outline-none"
              />
            </div>

            <div>
              <label
                htmlFor="device-hostname"
                className="mb-1 block text-xs font-medium text-zinc-300"
              >
                Hostname
              </label>
              <input
                id="device-hostname"
                type="text"
                value={form.hostname}
                onChange={(e) => setForm((f) => ({ ...f, hostname: e.target.value }))}
                placeholder="app-01.lab.local"
                className="tabular-mono w-full rounded-xl border border-white/10 bg-[#0B0D11] px-3 py-2 text-xs text-zinc-100 focus:border-[#8CEB34] focus:outline-none"
              />
            </div>

            <div>
              <label htmlFor="device-type" className="mb-1 block text-xs font-medium text-zinc-300">
                Device Type
              </label>
              <select
                id="device-type"
                value={form.device_type}
                onChange={(e) =>
                  setForm((f) => ({ ...f, device_type: e.target.value as DeviceType }))
                }
                className="w-full rounded-xl border border-white/10 bg-[#0B0D11] px-3 py-2 text-xs text-zinc-100 focus:border-[#8CEB34] focus:outline-none"
              >
                {DEVICE_TYPES.map((t) => (
                  <option key={t} value={t}>
                    {formatDeviceTypeLabel(t)}
                  </option>
                ))}
              </select>
            </div>

            <div className="flex items-center pt-5">
              <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-zinc-200">
                <input
                  type="checkbox"
                  checked={form.is_monitored}
                  onChange={(e) => setForm((f) => ({ ...f, is_monitored: e.target.checked }))}
                  className="h-4 w-4 rounded border-white/20 bg-[#0B0D11] accent-[#8CEB34]"
                />
                Enable active monitoring
              </label>
            </div>
          </div>

          <div>
            <label
              htmlFor="device-description"
              className="mb-1 block text-xs font-medium text-zinc-300"
            >
              Description
            </label>
            <textarea
              id="device-description"
              rows={2}
              value={form.description}
              onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
              placeholder="Notes about role, rack location, or expected services..."
              className="w-full rounded-xl border border-white/10 bg-[#0B0D11] px-3 py-2 text-xs text-zinc-100 focus:border-[#8CEB34] focus:outline-none"
            />
          </div>

          <div className="flex items-center justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="rounded-full border border-white/15 bg-[#0E1014] px-4 py-2 text-xs font-semibold text-zinc-200 hover:bg-white/10"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-full bg-[#8CEB34] px-4 py-2 text-xs font-semibold text-[#060709] hover:bg-[#9EF24B] disabled:opacity-50"
            >
              {submitting ? 'Saving...' : editingDevice ? 'Save Changes' : 'Create Device'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Delete Confirmation */}
      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Device"
        description={
          deleteTarget
            ? `Are you sure you want to delete "${deleteTarget.name}" (${deleteTarget.ip_address})? Historical monitoring results tied to this device will also be removed.`
            : ''
        }
        confirmLabel="Delete Device"
        variant="danger"
        loading={deleting}
        onConfirm={() => void handleConfirmDelete()}
        onCancel={() => setDeleteTarget(null)}
      />

      {/* Device Drill-down Drawer */}
      <DeviceDetailDrawer device={drawerDevice} onClose={() => setDrawerDevice(null)} />
    </div>
  )
}
