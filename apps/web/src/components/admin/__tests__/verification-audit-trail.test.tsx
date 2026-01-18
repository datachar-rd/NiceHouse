import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { VerificationAuditTrail } from '../verification-audit-trail'

// Mock fetch
global.fetch = jest.fn()

const mockAuditEntries = [
  {
    id: '1',
    verificationId: 'verification-1',
    action: 'approved',
    actorName: 'Admin User',
    actorType: 'admin',
    previousStatus: 'under_review',
    newStatus: 'approved',
    details: {
      admin_notes: 'All documents verified successfully',
      approved_by: 'Admin User'
    },
    createdAt: '2024-01-15T10:30:00Z'
  },
  {
    id: '2',
    verificationId: 'verification-2',
    action: 'rejected',
    actorName: 'Admin User',
    actorType: 'admin',
    previousStatus: 'under_review',
    newStatus: 'rejected',
    details: {
      rejection_reason: 'Documento no legible',
      admin_notes: 'La calidad de la imagen es insuficiente',
      rejected_by: 'Admin User'
    },
    createdAt: '2024-01-15T09:15:00Z'
  }
]

describe('VerificationAuditTrail', () => {
  beforeEach(() => {
    jest.clearAllMocks()
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: async () => ({
        entries: mockAuditEntries,
        total: 2,
        limit: 50,
        offset: 0
      })
    })
  })

  it('renders audit trail with entries', async () => {
    render(<VerificationAuditTrail />)
    
    expect(screen.getByText('Historial de Auditoría')).toBeInTheDocument()
    
    await waitFor(() => {
      expect(screen.getByText('Aprobado')).toBeInTheDocument()
      expect(screen.getByText('Rechazado')).toBeInTheDocument()
      expect(screen.getByText('Admin User')).toBeInTheDocument()
    })
  })

  it('shows filters when showFilters is true', () => {
    render(<VerificationAuditTrail showFilters={true} />)
    
    expect(screen.getByText('Filtros:')).toBeInTheDocument()
    expect(screen.getByDisplayValue('Todas las acciones')).toBeInTheDocument()
    expect(screen.getByDisplayValue('Todos los actores')).toBeInTheDocument()
    expect(screen.getByDisplayValue('Últimos 7 días')).toBeInTheDocument()
  })

  it('hides filters when showFilters is false', () => {
    render(<VerificationAuditTrail showFilters={false} />)
    
    expect(screen.queryByText('Filtros:')).not.toBeInTheDocument()
  })

  it('applies action filter when changed', async () => {
    render(<VerificationAuditTrail showFilters={true} />)
    
    const actionFilter = screen.getByDisplayValue('Todas las acciones')
    fireEvent.change(actionFilter, { target: { value: 'approved' } })
    
    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining('action=approved'),
        expect.any(Object)
      )
    })
  })

  it('applies actor type filter when changed', async () => {
    render(<VerificationAuditTrail showFilters={true} />)
    
    const actorFilter = screen.getByDisplayValue('Todos los actores')
    fireEvent.change(actorFilter, { target: { value: 'admin' } })
    
    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining('actor_type=admin'),
        expect.any(Object)
      )
    })
  })

  it('applies date range filter when changed', async () => {
    render(<VerificationAuditTrail showFilters={true} />)
    
    const dateFilter = screen.getByDisplayValue('Últimos 7 días')
    fireEvent.change(dateFilter, { target: { value: '30d' } })
    
    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining('date_range=30d'),
        expect.any(Object)
      )
    })
  })

  it('shows loading state initially', () => {
    render(<VerificationAuditTrail />)
    
    expect(screen.getByText('Cargando historial...')).toBeInTheDocument()
  })

  it('shows empty state when no entries', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: async () => ({
        entries: [],
        total: 0,
        limit: 50,
        offset: 0
      })
    })
    
    render(<VerificationAuditTrail />)
    
    await waitFor(() => {
      expect(screen.getByText('No hay entradas de auditoría para mostrar')).toBeInTheDocument()
    })
  })

  it('displays audit entry details correctly', async () => {
    render(<VerificationAuditTrail />)
    
    await waitFor(() => {
      // Check approval entry
      expect(screen.getByText('Aprobado')).toBeInTheDocument()
      expect(screen.getByText('All documents verified successfully')).toBeInTheDocument()
      expect(screen.getByText(/Estado cambió de.*under_review.*a.*approved/)).toBeInTheDocument()
      
      // Check rejection entry
      expect(screen.getByText('Rechazado')).toBeInTheDocument()
      expect(screen.getByText('Documento no legible')).toBeInTheDocument()
      expect(screen.getByText('La calidad de la imagen es insuficiente')).toBeInTheDocument()
    })
  })

  it('handles export functionality', async () => {
    // Mock blob and URL creation
    global.URL.createObjectURL = jest.fn(() => 'blob:url')
    global.URL.revokeObjectURL = jest.fn()
    
    const mockBlob = new Blob(['csv content'], { type: 'text/csv' })
    ;(global.fetch as jest.Mock)
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ entries: mockAuditEntries, total: 2 })
      })
      .mockResolvedValueOnce({
        ok: true,
        blob: async () => mockBlob
      })
    
    render(<VerificationAuditTrail showFilters={true} />)
    
    await waitFor(() => {
      expect(screen.getByText('Exportar')).toBeInTheDocument()
    })
    
    const exportButton = screen.getByText('Exportar')
    fireEvent.click(exportButton)
    
    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/audit/export'),
        expect.any(Object)
      )
    })
  })

  it('shows verification ID badge when verificationId prop is provided', () => {
    render(<VerificationAuditTrail verificationId="test-verification-id" />)
    
    expect(screen.getByText('Verificación Específica')).toBeInTheDocument()
  })

  it('limits entries when maxEntries prop is provided', async () => {
    render(<VerificationAuditTrail maxEntries={10} />)
    
    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining('limit=10'),
        expect.any(Object)
      )
    })
  })

  it('handles fetch errors gracefully', async () => {
    ;(global.fetch as jest.Mock).mockRejectedValue(new Error('Network error'))
    
    const consoleSpy = jest.spyOn(console, 'error').mockImplementation()
    
    render(<VerificationAuditTrail />)
    
    await waitFor(() => {
      expect(consoleSpy).toHaveBeenCalledWith('Error fetching audit trail:', expect.any(Error))
    })
    
    consoleSpy.mockRestore()
  })
})