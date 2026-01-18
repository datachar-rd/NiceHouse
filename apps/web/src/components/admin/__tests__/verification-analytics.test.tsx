import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { VerificationAnalytics } from '../verification-analytics'

// Mock fetch
global.fetch = jest.fn()

const mockAnalyticsData = {
  overview: {
    totalVerifications: 150,
    approvalRate: 85.5,
    averageProcessingTime: 4.2,
    pendingCount: 12,
    growthRate: 15.3
  },
  trends: {
    daily: [
      { date: '2024-01-15', submitted: 8, approved: 6, rejected: 1 },
      { date: '2024-01-14', submitted: 12, approved: 9, rejected: 2 },
      { date: '2024-01-13', submitted: 6, approved: 5, rejected: 1 }
    ],
    weekly: [],
    monthly: []
  },
  performance: {
    averageProcessingTimeByType: [
      { type: 'cedula', averageHours: 3.8 },
      { type: 'passport', averageHours: 5.2 }
    ],
    approvalRateByType: [
      { type: 'cedula', approvalRate: 88.2, totalCount: 120 },
      { type: 'passport', approvalRate: 75.0, totalCount: 30 }
    ],
    rejectionReasons: [
      { reason: 'Documento no legible', count: 15, percentage: 45.5 },
      { reason: 'Información inconsistente', count: 10, percentage: 30.3 },
      { reason: 'Selfie no coincide', count: 8, percentage: 24.2 }
    ]
  },
  compliance: {
    slaCompliance: 92.3,
    overdueVerifications: 3,
    riskDistribution: {
      low: 90,
      medium: 45,
      high: 15
    }
  }
}

describe('VerificationAnalytics', () => {
  beforeEach(() => {
    jest.clearAllMocks()
    ;(global.fetch as jest.Mock).mockResolvedValue({
      ok: true,
      json: async () => mockAnalyticsData
    })
  })

  it('renders analytics dashboard with overview cards', async () => {
    render(<VerificationAnalytics />)
    
    expect(screen.getByText('Analytics de Verificación')).toBeInTheDocument()
    expect(screen.getByText('Análisis detallado del sistema de verificación')).toBeInTheDocument()
    
    await waitFor(() => {
      expect(screen.getByText('150')).toBeInTheDocument() // Total verifications
      expect(screen.getByText('85.5%')).toBeInTheDocument() // Approval rate
      expect(screen.getByText('4.2h')).toBeInTheDocument() // Average processing time
      expect(screen.getByText('12')).toBeInTheDocument() // Pending count
      expect(screen.getByText('92.3%')).toBeInTheDocument() // SLA compliance
    })
  })

  it('shows loading state initially', () => {
    render(<VerificationAnalytics />)
    
    expect(screen.getByText('Cargando analytics...')).toBeInTheDocument()
  })

  it('handles fetch errors gracefully', async () => {
    ;(global.fetch as jest.Mock).mockRejectedValue(new Error('Network error'))
    
    const consoleSpy = jest.spyOn(console, 'error').mockImplementation()
    
    render(<VerificationAnalytics />)
    
    await waitFor(() => {
      expect(screen.getByText('No se pudieron cargar los datos de analytics')).toBeInTheDocument()
      expect(consoleSpy).toHaveBeenCalledWith('Error fetching analytics:', expect.any(Error))
    })
    
    consoleSpy.mockRestore()
  })

  it('changes date range when filter is updated', async () => {
    render(<VerificationAnalytics />)
    
    await waitFor(() => {
      expect(screen.getByDisplayValue('Últimos 30 días')).toBeInTheDocument()
    })
    
    const dateFilter = screen.getByDisplayValue('Últimos 30 días')
    fireEvent.change(dateFilter, { target: { value: '90d' } })
    
    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining('period=90d'),
        expect.any(Object)
      )
    })
  })

  it('refreshes data when refresh button is clicked', async () => {
    render(<VerificationAnalytics />)
    
    await waitFor(() => {
      expect(screen.getByText('Actualizar')).toBeInTheDocument()
    })
    
    const refreshButton = screen.getByText('Actualizar')
    fireEvent.click(refreshButton)
    
    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledTimes(2) // Initial load + refresh
    })
  })

  it('renders all analytics tabs', async () => {
    render(<VerificationAnalytics />)
    
    await waitFor(() => {
      expect(screen.getByText('Resumen')).toBeInTheDocument()
      expect(screen.getByText('Tendencias')).toBeInTheDocument()
      expect(screen.getByText('Rendimiento')).toBeInTheDocument()
      expect(screen.getByText('Cumplimiento')).toBeInTheDocument()
    })
  })

  it('switches between tabs correctly', async () => {
    render(<VerificationAnalytics />)
    
    await waitFor(() => {
      expect(screen.getByText('Distribución de Estados')).toBeInTheDocument()
    })
    
    // Switch to trends tab
    const trendsTab = screen.getByText('Tendencias')
    fireEvent.click(trendsTab)
    
    await waitFor(() => {
      expect(screen.getByText('Tendencias Diarias')).toBeInTheDocument()
    })
    
    // Switch to performance tab
    const performanceTab = screen.getByText('Rendimiento')
    fireEvent.click(performanceTab)
    
    await waitFor(() => {
      expect(screen.getByText('Tiempo de Procesamiento por Tipo')).toBeInTheDocument()
      expect(screen.getByText('Razones de Rechazo')).toBeInTheDocument()
    })
    
    // Switch to compliance tab
    const complianceTab = screen.getByText('Cumplimiento')
    fireEvent.click(complianceTab)
    
    await waitFor(() => {
      expect(screen.getByText('Cumplimiento de SLA')).toBeInTheDocument()
      expect(screen.getByText('Verificaciones Vencidas')).toBeInTheDocument()
    })
  })

  it('displays trend data correctly', async () => {
    render(<VerificationAnalytics />)
    
    // Switch to trends tab
    const trendsTab = screen.getByText('Tendencias')
    fireEvent.click(trendsTab)
    
    await waitFor(() => {
      expect(screen.getByText('Enviadas: 8')).toBeInTheDocument()
      expect(screen.getByText('Aprobadas: 6')).toBeInTheDocument()
      expect(screen.getByText('Rechazadas: 1')).toBeInTheDocument()
    })
  })

  it('displays performance metrics correctly', async () => {
    render(<VerificationAnalytics />)
    
    // Switch to performance tab
    const performanceTab = screen.getByText('Rendimiento')
    fireEvent.click(performanceTab)
    
    await waitFor(() => {
      expect(screen.getByText('cedula')).toBeInTheDocument()
      expect(screen.getByText('3.8h')).toBeInTheDocument()
      expect(screen.getByText('passport')).toBeInTheDocument()
      expect(screen.getByText('5.2h')).toBeInTheDocument()
      
      expect(screen.getByText('Documento no legible')).toBeInTheDocument()
      expect(screen.getByText('15')).toBeInTheDocument()
      expect(screen.getByText('Información inconsistente')).toBeInTheDocument()
      expect(screen.getByText('10')).toBeInTheDocument()
    })
  })

  it('displays compliance metrics correctly', async () => {
    render(<VerificationAnalytics />)
    
    // Switch to compliance tab
    const complianceTab = screen.getByText('Cumplimiento')
    fireEvent.click(complianceTab)
    
    await waitFor(() => {
      expect(screen.getByText('92.3%')).toBeInTheDocument()
      expect(screen.getByText('3')).toBeInTheDocument()
      expect(screen.getByText('Verificaciones procesadas dentro del SLA')).toBeInTheDocument()
      expect(screen.getByText('Verificaciones que exceden el SLA')).toBeInTheDocument()
    })
  })

  it('shows export buttons', async () => {
    render(<VerificationAnalytics />)
    
    await waitFor(() => {
      expect(screen.getByText('Exportar Reportes')).toBeInTheDocument()
      expect(screen.getByText('Reporte Resumen')).toBeInTheDocument()
      expect(screen.getByText('Reporte Detallado')).toBeInTheDocument()
      expect(screen.getByText('Reporte de Cumplimiento')).toBeInTheDocument()
      expect(screen.getByText('Análisis de Tendencias')).toBeInTheDocument()
    })
  })

  it('handles report export', async () => {
    // Mock blob and URL creation
    global.URL.createObjectURL = jest.fn(() => 'blob:url')
    global.URL.revokeObjectURL = jest.fn()
    
    const mockBlob = new Blob(['pdf content'], { type: 'application/pdf' })
    ;(global.fetch as jest.Mock)
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockAnalyticsData
      })
      .mockResolvedValueOnce({
        ok: true,
        blob: async () => mockBlob
      })
    
    render(<VerificationAnalytics />)
    
    await waitFor(() => {
      expect(screen.getByText('Reporte Resumen')).toBeInTheDocument()
    })
    
    const exportButton = screen.getByText('Reporte Resumen')
    fireEvent.click(exportButton)
    
    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/reports/summary'),
        expect.any(Object)
      )
    })
  })

  it('displays growth rate with correct trend indicator', async () => {
    render(<VerificationAnalytics />)
    
    await waitFor(() => {
      expect(screen.getByText('15.3% vs período anterior')).toBeInTheDocument()
      // Should show trending up icon for positive growth
      const trendingUpIcon = document.querySelector('[data-lucide="trending-up"]')
      expect(trendingUpIcon).toBeInTheDocument()
    })
  })

  it('displays risk distribution correctly', async () => {
    render(<VerificationAnalytics />)
    
    await waitFor(() => {
      expect(screen.getByText('Distribución de Riesgo')).toBeInTheDocument()
      expect(screen.getByText('90')).toBeInTheDocument() // Low risk
      expect(screen.getByText('45')).toBeInTheDocument() // Medium risk
      expect(screen.getByText('15')).toBeInTheDocument() // High risk
    })
  })
})