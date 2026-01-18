import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { VerificationStatus } from '../verification-status'

// Mock fetch
global.fetch = jest.fn()
const mockFetch = fetch as jest.MockedFunction<typeof fetch>

describe('VerificationStatus', () => {
  beforeEach(() => {
    mockFetch.mockClear()
    jest.clearAllTimers()
    jest.useFakeTimers()
  })

  afterEach(() => {
    jest.runOnlyPendingTimers()
    jest.useRealTimers()
  })

  const mockVerificationStatus = {
    id: 'verification-123',
    status: 'processing',
    progress_percentage: 50,
    status_display: 'Procesando - Validando documentos',
    processing_steps: [
      {
        id: 'step-1',
        name: 'Validación de documentos',
        status: 'completed',
        description: 'Documentos validados correctamente'
      },
      {
        id: 'step-2',
        name: 'Verificación de identidad',
        status: 'processing',
        description: 'Comparando datos con cédula'
      }
    ]
  }

  it('shows loading state initially', () => {
    mockFetch.mockImplementation(() => new Promise(() => {})) // Never resolves
    
    render(<VerificationStatus verificationId="verification-123" />)
    
    expect(screen.getByText('Cargando estado de verificación...')).toBeInTheDocument()
  })

  it('fetches and displays verification status', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => mockVerificationStatus
    } as Response)

    render(<VerificationStatus verificationId="verification-123" />)

    await waitFor(() => {
      expect(screen.getByText('Estado de Verificación')).toBeInTheDocument()
      expect(screen.getByText('Procesando - Validando documentos')).toBeInTheDocument()
      expect(screen.getByText('50%')).toBeInTheDocument()
    })
  })

  it('displays processing steps', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => mockVerificationStatus
    } as Response)

    render(<VerificationStatus verificationId="verification-123" />)

    await waitFor(() => {
      expect(screen.getByText('Pasos de Procesamiento')).toBeInTheDocument()
      expect(screen.getByText('Validación de documentos')).toBeInTheDocument()
      expect(screen.getByText('Verificación de identidad')).toBeInTheDocument()
    })
  })

  it('shows processing content for processing status', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => mockVerificationStatus
    } as Response)

    render(<VerificationStatus verificationId="verification-123" />)

    await waitFor(() => {
      expect(screen.getByText('Procesando documentos...')).toBeInTheDocument()
      expect(screen.getByText(/Esto puede tomar entre 5-15 minutos/)).toBeInTheDocument()
    })
  })

  it('shows under review content for under_review status', async () => {
    const underReviewStatus = {
      ...mockVerificationStatus,
      status: 'under_review',
      status_display: 'En revisión - Validación manual'
    }

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => underReviewStatus
    } as Response)

    render(<VerificationStatus verificationId="verification-123" />)

    await waitFor(() => {
      expect(screen.getByText('Revisión manual en progreso')).toBeInTheDocument()
      expect(screen.getByText(/Nuestro equipo está revisando/)).toBeInTheDocument()
    })
  })

  it('shows approved content for approved status', async () => {
    const approvedStatus = {
      ...mockVerificationStatus,
      status: 'approved',
      status_display: 'Aprobado - Identidad verificada',
      progress_percentage: 100,
      verified_at: '2024-01-15T10:30:00Z'
    }

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => approvedStatus
    } as Response)

    const onComplete = jest.fn()
    render(<VerificationStatus verificationId="verification-123" onComplete={onComplete} />)

    await waitFor(() => {
      expect(screen.getByText('¡Verificación Completada!')).toBeInTheDocument()
      expect(screen.getByText(/Tu identidad ha sido verificada exitosamente/)).toBeInTheDocument()
    })

    // Check that onComplete is called after delay
    jest.advanceTimersByTime(2000)
    expect(onComplete).toHaveBeenCalled()
  })

  it('shows rejected content for rejected status', async () => {
    const rejectedStatus = {
      ...mockVerificationStatus,
      status: 'rejected',
      status_display: 'Rechazado - Documentos no válidos',
      rejection_reason: 'Documentos no legibles'
    }

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => rejectedStatus
    } as Response)

    render(<VerificationStatus verificationId="verification-123" />)

    await waitFor(() => {
      expect(screen.getByText('Verificación Rechazada')).toBeInTheDocument()
      expect(screen.getByText('Documentos no legibles')).toBeInTheDocument()
      expect(screen.getByText('Intentar Nuevamente')).toBeInTheDocument()
    })
  })

  it('handles fetch error', async () => {
    mockFetch.mockRejectedValueOnce(new Error('Network error'))

    render(<VerificationStatus verificationId="verification-123" />)

    await waitFor(() => {
      expect(screen.getByText('Network error')).toBeInTheDocument()
      expect(screen.getByText('Reintentar')).toBeInTheDocument()
    })
  })

  it('polls for status updates', async () => {
    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockVerificationStatus
      } as Response)
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          ...mockVerificationStatus,
          progress_percentage: 75
        })
      } as Response)

    render(<VerificationStatus verificationId="verification-123" />)

    // Initial fetch
    await waitFor(() => {
      expect(screen.getByText('50%')).toBeInTheDocument()
    })

    // Advance timer to trigger polling
    jest.advanceTimersByTime(5000)

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledTimes(2)
    })
  })

  it('stops polling when verification is complete', async () => {
    const approvedStatus = {
      ...mockVerificationStatus,
      status: 'approved',
      progress_percentage: 100
    }

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => approvedStatus
    } as Response)

    render(<VerificationStatus verificationId="verification-123" />)

    await waitFor(() => {
      expect(screen.getByText('100%')).toBeInTheDocument()
    })

    // Advance timer - should not trigger additional fetch
    jest.advanceTimersByTime(5000)
    
    expect(mockFetch).toHaveBeenCalledTimes(1)
  })

  it('refreshes status when refresh button is clicked', async () => {
    mockFetch
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockVerificationStatus
      } as Response)
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          ...mockVerificationStatus,
          progress_percentage: 80
        })
      } as Response)

    render(<VerificationStatus verificationId="verification-123" />)

    await waitFor(() => {
      expect(screen.getByText('50%')).toBeInTheDocument()
    })

    const refreshButton = screen.getByText('Actualizar Estado')
    fireEvent.click(refreshButton)

    await waitFor(() => {
      expect(mockFetch).toHaveBeenCalledTimes(2)
    })
  })

  it('shows verification dates when available', async () => {
    const statusWithDates = {
      ...mockVerificationStatus,
      status: 'approved',
      verified_at: '2024-01-15T10:30:00Z',
      expires_at: '2025-01-15T10:30:00Z'
    }

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: async () => statusWithDates
    } as Response)

    render(<VerificationStatus verificationId="verification-123" />)

    await waitFor(() => {
      expect(screen.getByText(/Verificado el:/)).toBeInTheDocument()
      expect(screen.getByText(/Válido hasta:/)).toBeInTheDocument()
    })
  })
})