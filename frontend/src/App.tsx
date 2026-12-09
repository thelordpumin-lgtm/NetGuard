import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AppLayout } from './components/layout/AppLayout'
import { ToastProvider } from './components/ui/ToastProvider'
import { ModeProvider } from './context/ModeContext'
import { AlertsPage } from './pages/AlertsPage'
import { AssessmentsPage } from './pages/AssessmentsPage'
import { AuditLogsPage } from './pages/AuditLogsPage'
import { DevicesPage } from './pages/DevicesPage'
import { MonitoringPage } from './pages/MonitoringPage'
import { OverviewPage } from './pages/OverviewPage'
import { ReportsPage } from './pages/ReportsPage'
import { SettingsPage } from './pages/SettingsPage'

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route path="/" element={<OverviewPage />} />
        <Route path="/devices" element={<DevicesPage />} />
        <Route path="/monitoring" element={<MonitoringPage />} />
        <Route path="/assessments" element={<AssessmentsPage />} />
        <Route path="/alerts" element={<AlertsPage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/audit-logs" element={<AuditLogsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <ModeProvider>
          <AppRoutes />
        </ModeProvider>
      </ToastProvider>
    </BrowserRouter>
  )
}
