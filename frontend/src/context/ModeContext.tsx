import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { apiClient } from '../services/api'
import type { HealthStatus } from '../types/api'

interface ModeContextValue {
  health: HealthStatus | null
  demoMode: boolean
  loadingHealth: boolean
  activeAlertsCount: number
  latencyThresholdMs: number
  packetLossThresholdPct: number
  refreshHealth: () => Promise<void>
  refreshSummaryMeta: () => Promise<void>
  setDemoModeOverride: (value: boolean) => void
}

const ModeContext = createContext<ModeContextValue | null>(null)

export function ModeProvider({ children }: { children: ReactNode }) {
  const [health, setHealth] = useState<HealthStatus | null>(null)
  const [demoMode, setDemoMode] = useState<boolean>(true)
  const [loadingHealth, setLoadingHealth] = useState<boolean>(true)
  const [activeAlertsCount, setActiveAlertsCount] = useState<number>(0)
  const [latencyThresholdMs, setLatencyThresholdMs] = useState<number>(100)
  const [packetLossThresholdPct, setPacketLossThresholdPct] = useState<number>(5)

  const refreshHealth = useCallback(async () => {
    try {
      const data = await apiClient.getHealth()
      setHealth(data)
      setDemoMode(data.demo_mode)
    } catch {
      // Keep previous health state if backend is unreachable
    } finally {
      setLoadingHealth(false)
    }
  }, [])

  const refreshSummaryMeta = useCallback(async () => {
    try {
      const [summaryRes, settingsRes] = await Promise.allSettled([
        apiClient.getMonitoringSummary(),
        apiClient.getSettings(),
      ])
      if (summaryRes.status === 'fulfilled' && summaryRes.value) {
        setActiveAlertsCount(summaryRes.value.active_alerts_count ?? 0)
        setDemoMode(summaryRes.value.demo_mode)
      }
      if (settingsRes.status === 'fulfilled' && settingsRes.value) {
        setLatencyThresholdMs(settingsRes.value.latency_threshold_ms ?? 100)
        setPacketLossThresholdPct(settingsRes.value.packet_loss_threshold_pct ?? 5)
      }
    } catch {
      // Silently ignore when running isolated tests or offline
    }
  }, [])

  useEffect(() => {
    void refreshHealth()
    void refreshSummaryMeta()
  }, [refreshHealth, refreshSummaryMeta])

  const setDemoModeOverride = useCallback((value: boolean) => {
    setDemoMode(value)
    setHealth((prev) => (prev ? { ...prev, demo_mode: value } : prev))
  }, [])

  return (
    <ModeContext.Provider
      value={{
        health,
        demoMode,
        loadingHealth,
        activeAlertsCount,
        latencyThresholdMs,
        packetLossThresholdPct,
        refreshHealth,
        refreshSummaryMeta,
        setDemoModeOverride,
      }}
    >
      {children}
    </ModeContext.Provider>
  )
}

export function useAppMode(): ModeContextValue {
  const ctx = useContext(ModeContext)
  if (!ctx) {
    throw new Error('useAppMode must be used inside ModeProvider')
  }
  return ctx
}
