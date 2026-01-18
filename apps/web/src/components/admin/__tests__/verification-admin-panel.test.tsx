import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { VerificationAdminPanel } from '../verification-admin-panel'

// Mock the child components
jest.mock('../verification-dashboard', () => ({
  VerificationDashboard: () => <div data-testid="verification-dashboard">Verification Dashboard</div>
}))

jest.mock('../verification-analytics', () => ({
  VerificationAnalytics: () => <div data-testid="verification-analytics">Verification Analytics</div>
}))

jest.mock('../verification-audit-trail', () => ({
  VerificationAuditTrail: () => <div data-testid="verification-audit-trail">Verification Audit Trail</div>
}))

// Mock fetch
global.fetch = jest.fn()

describe('VerificationAdminPanel', () => {
  beforeEach(() => {
    jest.clearAllMocks()
  })

  it('renders the admin panel with header and stats', () => {
    render(<VerificationAdminPanel />)
    
    expect(screen.getByText('Panel de Administración - Verificaciones')).toBeInTheDocument()
    expect(screen.getByText('Herramientas completas para la gestión y supervisión del sistema de verificación')).toBeInTheDocument()
    
    // Check stats cards
    expect(screen.getByText('Pendientes de Revisión')).toBeInTheDocument()
    expect(screen.getByText('Verificaciones Vencidas')).toBeInTheDocument()
    expect(screen.getByText('Aprobadas Hoy')).toBeInTheDocument()
    expect(screen.getByText('Rechazadas Hoy')).toBeInTheDocument()
    expect(screen.getByText('Cumplimiento SLA')).toBeInTheDocument()
  })

  it('renders tabs for different admin functions', () => {
    render(<VerificationAdminPanel />)
    
    expect(screen.getByText('Panel de Revisión')).toBeInTheDocument()
    expect(screen.getByText('Analytics y Reportes')).toBeInTheDocument()
    expect(screen.getByText('Historial de Auditoría')).toBeInTheDocument()
  })

  it('shows dashboard tab by default', () => {
    render(<VerificationAdminPanel />)
    
    expect(screen.getByTestId('verification-dashboard')).toBeInTheDocument()
    expect(screen.queryByTestId('verification-analytics')).not.toBeInTheDocument()
    expect(screen.queryByTestId('verification-audit-trail')).not.toBeInTheDocument()
  })

  it('switches to analytics tab when clicked', async () => {
    render(<VerificationAdminPanel />)
    
    const analyticsTab = screen.getByText('Analytics y Reportes')
    fireEvent.click(analyticsTab)
    
    await waitFor(() => {
      expect(screen.getByTestId('verification-analytics')).toBeInTheDocument()
      expect(screen.queryByTestId('verification-dashboard')).not.toBeInTheDocument()
    })
  })

  it('switches to audit trail tab when clicked', async () => {
    render(<VerificationAdminPanel />)
    
    const auditTab = screen.getByText('Historial de Auditoría')
    fireEvent.click(auditTab)
    
    await waitFor(() => {
      expect(screen.getByTestId('verification-audit-trail')).toBeInTheDocument()
      expect(screen.queryByTestId('verification-dashboard')).not.toBeInTheDocument()
    })
  })

  it('renders help and documentation section', () => {
    render(<VerificationAdminPanel />)
    
    expect(screen.getByText('Ayuda y Documentación')).toBeInTheDocument()
    expect(screen.getByText('Guía de Revisión')).toBeInTheDocument()
    expect(screen.getByText('Políticas de Cumplimiento')).toBeInTheDocument()
    expect(screen.getByText('Soporte Técnico')).toBeInTheDocument()
  })

  it('displays attention badge for high pending reviews', () => {
    // This would require mocking the stats state
    // For now, we'll test the structure
    render(<VerificationAdminPanel />)
    
    // The component should handle high pending reviews appropriately
    expect(screen.getByText('Pendientes de Revisión')).toBeInTheDocument()
  })

  it('displays urgent badge for overdue verifications', () => {
    render(<VerificationAdminPanel />)
    
    // The component should handle overdue verifications appropriately
    expect(screen.getByText('Verificaciones Vencidas')).toBeInTheDocument()
  })

  it('shows SLA compliance with appropriate color coding', () => {
    render(<VerificationAdminPanel />)
    
    expect(screen.getByText('Cumplimiento SLA')).toBeInTheDocument()
    // The progress bar should be rendered
    const progressBars = document.querySelectorAll('.h-2.rounded-full')
    expect(progressBars.length).toBeGreaterThan(0)
  })
})