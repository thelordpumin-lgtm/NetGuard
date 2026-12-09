import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AppRoutes } from '../App'
import { ToastProvider } from '../components/ui/ToastProvider'
import { ModeProvider } from '../context/ModeContext'

export function renderAppAt(initialRoute = '/') {
  return render(
    <MemoryRouter initialEntries={[initialRoute]}>
      <ToastProvider>
        <ModeProvider>
          <AppRoutes />
        </ModeProvider>
      </ToastProvider>
    </MemoryRouter>,
  )
}
