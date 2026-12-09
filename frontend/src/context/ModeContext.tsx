import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { apiClient } from '../services/api'
import type { HealthStatus } from '../types/api'

interface ModeContextValue {
  health: HealthStatus | null
  demoMode: boolean
  loadingHealth: boolean
  refreshHealth: () => Promise<void>
  setDemoModeOverride: (value: boolean) => void
}

const ModeContext = createContext<ModeContextValue | null>(null)

export function ModeProvider({ children }: { children: ReactNode }) {
  const [health, setHealth] = useState<HealthStatus | null>(null)
  const [demoMode, setDemoMode] = useState<boolean>(true)
  const [loadingHealth, setLoadingHealth] = useState<boolean>(true)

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

  useEffect(() => {
    void refreshHealth()
  }, [refreshHealth])

  const setDemoModeOverride = useCallback((value: boolean) => {
    setDemoMode(value)
    setHealth((prev) => (prev ? { ...prev, demo_mode: value } : prev))
  }, [])

  return (
    <ModeContext.Provider
      value={{ health, demoMode, loadingHealth, refreshHealth, setDemoModeOverride }}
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
