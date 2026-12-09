import { ApiClientError } from '../services/api'

export function formatMetricNumber(
  value: number | null | undefined,
  suffix = '',
  decimals = 1,
): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return 'N/A'
  }
  const formatted = Number.isInteger(value) ? String(value) : value.toFixed(decimals)
  return suffix ? `${formatted}${suffix}` : formatted
}

export function formatTimestamp(value: string | null | undefined): string {
  if (!value) return 'N/A'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  })
}

export function formatChartTime(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleTimeString(undefined, {
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function extractErrorMessage(err: unknown): string {
  if (err instanceof ApiClientError) {
    if (Array.isArray(err.details) && err.details.length > 0) {
      const first = err.details[0]
      if (first && typeof first === 'object' && 'message' in first) {
        const field = 'field' in first && first.field ? `${String(first.field)}: ` : ''
        return `${err.message} (${field}${String(first.message)})`
      }
    }
    return err.message
  }
  if (err instanceof Error) return err.message
  return 'An unexpected error occurred.'
}

export function getTimeRangeBounds(range: '1h' | '6h' | '24h' | '7d' | 'all'): {
  start_time?: string
  end_time?: string
} {
  if (range === 'all') return {}
  const now = new Date()
  const msMap: Record<Exclude<typeof range, 'all'>, number> = {
    '1h': 60 * 60 * 1000,
    '6h': 6 * 60 * 60 * 1000,
    '24h': 24 * 60 * 60 * 1000,
    '7d': 7 * 24 * 60 * 60 * 1000,
  }
  const start = new Date(now.getTime() - msMap[range])
  return {
    start_time: start.toISOString(),
    end_time: now.toISOString(),
  }
}

export function formatDeviceTypeLabel(deviceType: string): string {
  return deviceType
    .split('_')
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(' ')
}
