import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { TourManagementDashboard } from '../tour-management-dashboard'
import { getPropertyTours, confirmTour, cancelTour, completeTour } from '@/lib/api/tours'
import { useToast } from '@/components/ui/use-toast'

// Mock the API and toast
jest.mock('@/lib/api/tours')
jest.mock('@/components/ui/use-toast')

const mockGetPropertyTours = getPropertyTours as jest.MockedFunction<typeof getPropertyTours>
const mockConfirmTour = confirmTour as jest.MockedFunction<typeof confirmTour>
const mockCancelTour = cancelTour as jest.MockedFunction<typeof cancelTour>
const mockCompleteTour = completeTour as jest.MockedFunction<typeof completeTour>
const mockToast = jest.fn()

beforeEach(() => {
  (useToast as jest.Mock).mockReturnValue({ toast: mockToast })
  mockGetPropertyTours.mockClear()
  mockConfirmTour.mockClear()
  mockCancelTour.mockClear()
  mockCompleteTour.mockClear()
  mockToast.mockClear()
})

const mockTours = [
  {
    id: '1',
    property_title: 'Test Property 1',
    property_address: 'Test Address 1',
    requester_name: 'John Doe',
    requester_email: 'john@example.com',
    requester_phone: '123-456-7890',
    tour_type: 'presencial' as const,
    scheduled_at: new Date(Date.now() + 86400000).toISOString(), // Tomorrow
    duration_minutes: 60,
    status: 'pending' as const,
    requester_notes: 'Test notes',
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString()
  },
  {
    id: '2',
    property_title: 'Test Property 2',
    property_address: 'Test Address 2',
    requester_name: 'Jane Smith',
    requester_email: 'jane@example.com',
    tour_type: 'virtual' as const,
    scheduled_at: new Date(Date.now() + 172800000).toISOString(), // Day after tomorrow
    duration_minutes: 45,
    status: 'confirmed' as const,
    meeting_link: 'https://meet.google.com/test',
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString()
  }
]

describe('TourManagementDashboard', () => {
  beforeEach(() => {
    mockGetPropertyTours.mockResolvedValue(mockTours)
  })

  it('renders dashboard with tour tabs', async () => {
    render(<TourManagementDashboard />)
    
    expect(screen.getByText('Gestión de Tours')).toBeInTheDocument()
    expect(screen.getByText('Administra las solicitudes de tours para tus propiedades')).toBeInTheDocument()
    
    await waitFor(() => {
      expect(screen.getByRole('tab', { name: /pendientes/i })).toBeInTheDocument()
      expect(screen.getByRole('tab', { name: /confirmados/i })).toBeInTheDocument()
      expect(screen.getByRole('tab', { name: /completados/i })).toBeInTheDocument()
      expect(screen.getByRole('tab', { name: /cancelados/i })).toBeInTheDocument()
    })
  })

  it('loads and displays tours on mount', async () => {
    render(<TourManagementDashboard />)
    
    await waitFor(() => {
      expect(mockGetPropertyTours).toHaveBeenCalled()
      expect(screen.getByText('Test Property 1')).toBeInTheDocument()
      expect(screen.getByText('Test Property 2')).toBeInTheDocument()
    })
  })

  it('shows correct tour counts in tabs', async () => {
    render(<TourManagementDashboard />)
    
    await waitFor(() => {
      expect(screen.getByText(/pendientes \(1\)/i)).toBeInTheDocument()
      expect(screen.getByText(/confirmados \(1\)/i)).toBeInTheDocument()
    })
  })

  it('displays tour information correctly', async () => {
    render(<TourManagementDashboard />)
    
    await waitFor(() => {
      // Check pending tour
      expect(screen.getByText('Test Property 1')).toBeInTheDocument()
      expect(screen.getByText('Test Address 1')).toBeInTheDocument()
      expect(screen.getByText('John Doe')).toBeInTheDocument()
      expect(screen.getByText('john@example.com')).toBeInTheDocument()
      expect(screen.getByText('123-456-7890')).toBeInTheDocument()
      expect(screen.getByText('Test notes')).toBeInTheDocument()
    })
  })

  it('shows appropriate actions for pending tours', async () => {
    render(<TourManagementDashboard />)
    
    await waitFor(() => {
      const confirmButtons = screen.getAllByText(/confirmar/i)
      const cancelButtons = screen.getAllByText(/cancelar/i)
      
      expect(confirmButtons.length).toBeGreaterThan(0)
      expect(cancelButtons.length).toBeGreaterThan(0)
    })
  })

  it('opens confirmation dialog when confirming tour', async () => {
    const user = userEvent.setup()
    render(<TourManagementDashboard />)
    
    await waitFor(() => {
      const confirmButton = screen.getByRole('button', { name: /confirmar/i })
      expect(confirmButton).toBeInTheDocument()
    })
    
    const confirmButton = screen.getByRole('button', { name: /confirmar/i })
    await user.click(confirmButton)
    
    expect(screen.getByText('Confirmar Tour')).toBeInTheDocument()
    expect(screen.getByPlaceholderText(/información adicional/i)).toBeInTheDocument()
  })

  it('shows meeting link field for virtual tours in confirmation dialog', async () => {
    const user = userEvent.setup()
    
    // Mock tours with a virtual tour in pending status
    const virtualTourMock = [{
      ...mockTours[1],
      status: 'pending' as const,
      meeting_link: undefined
    }]
    mockGetPropertyTours.mockResolvedValue(virtualTourMock)
    
    render(<TourManagementDashboard />)
    
    await waitFor(() => {
      const confirmButton = screen.getByRole('button', { name: /confirmar/i })
      expect(confirmButton).toBeInTheDocument()
    })
    
    const confirmButton = screen.getByRole('button', { name: /confirmar/i })
    await user.click(confirmButton)
    
    expect(screen.getByText('Enlace de reunión')).toBeInTheDocument()
    expect(screen.getByPlaceholderText('https://meet.google.com/...')).toBeInTheDocument()
  })

  it('successfully confirms a tour', async () => {
    const user = userEvent.setup()
    mockConfirmTour.mockResolvedValue({ ...mockTours[0], status: 'confirmed' })
    
    render(<TourManagementDashboard />)
    
    await waitFor(() => {
      const confirmButton = screen.getByRole('button', { name: /confirmar/i })
      expect(confirmButton).toBeInTheDocument()
    })
    
    const confirmButton = screen.getByRole('button', { name: /confirmar/i })
    await user.click(confirmButton)
    
    // Fill in notes
    const notesTextarea = screen.getByPlaceholderText(/información adicional/i)
    await user.type(notesTextarea, 'Tour confirmed with notes')
    
    const confirmDialogButton = screen.getByRole('button', { name: 'Confirmar Tour' })
    await user.click(confirmDialogButton)
    
    await waitFor(() => {
      expect(mockConfirmTour).toHaveBeenCalledWith('1', {
        owner_notes: 'Tour confirmed with notes',
        meeting_link: ''
      })
      
      expect(mockToast).toHaveBeenCalledWith({
        title: "Tour confirmado",
        description: "El tour ha sido confirmado exitosamente"
      })
    })
  })

  it('opens cancellation dialog when canceling tour', async () => {
    const user = userEvent.setup()
    render(<TourManagementDashboard />)
    
    await waitFor(() => {
      const cancelButton = screen.getByRole('button', { name: /cancelar/i })
      expect(cancelButton).toBeInTheDocument()
    })
    
    const cancelButton = screen.getByRole('button', { name: /cancelar/i })
    await user.click(cancelButton)
    
    expect(screen.getByText('Cancelar Tour')).toBeInTheDocument()
    expect(screen.getByText('Motivo de cancelación')).toBeInTheDocument()
    expect(screen.getByPlaceholderText(/explica brevemente/i)).toBeInTheDocument()
  })

  it('requires cancellation reason', async () => {
    const user = userEvent.setup()
    render(<TourManagementDashboard />)
    
    await waitFor(() => {
      const cancelButton = screen.getByRole('button', { name: /cancelar/i })
      expect(cancelButton).toBeInTheDocument()
    })
    
    const cancelButton = screen.getByRole('button', { name: /cancelar/i })
    await user.click(cancelButton)
    
    const cancelDialogButton = screen.getByRole('button', { name: 'Cancelar Tour' })
    expect(cancelDialogButton).toBeDisabled()
  })

  it('successfully cancels a tour', async () => {
    const user = userEvent.setup()
    mockCancelTour.mockResolvedValue({ ...mockTours[0], status: 'cancelled' })
    
    render(<TourManagementDashboard />)
    
    await waitFor(() => {
      const cancelButton = screen.getByRole('button', { name: /cancelar/i })
      expect(cancelButton).toBeInTheDocument()
    })
    
    const cancelButton = screen.getByRole('button', { name: /cancelar/i })
    await user.click(cancelButton)
    
    const reasonTextarea = screen.getByPlaceholderText(/explica brevemente/i)
    await user.type(reasonTextarea, 'Property no longer available')
    
    const cancelDialogButton = screen.getByRole('button', { name: 'Cancelar Tour' })
    await user.click(cancelDialogButton)
    
    await waitFor(() => {
      expect(mockCancelTour).toHaveBeenCalledWith('1', 'Property no longer available')
      
      expect(mockToast).toHaveBeenCalledWith({
        title: "Tour cancelado",
        description: "El tour ha sido cancelado"
      })
    })
  })

  it('shows complete action for confirmed tours', async () => {
    render(<TourManagementDashboard />)
    
    // Switch to confirmed tab
    const confirmedTab = screen.getByRole('tab', { name: /confirmados/i })
    await userEvent.setup().click(confirmedTab)
    
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /completar/i })).toBeInTheDocument()
    })
  })

  it('successfully completes a tour', async () => {
    const user = userEvent.setup()
    mockCompleteTour.mockResolvedValue({ ...mockTours[1], status: 'completed' })
    
    render(<TourManagementDashboard />)
    
    // Switch to confirmed tab
    const confirmedTab = screen.getByRole('tab', { name: /confirmados/i })
    await user.click(confirmedTab)
    
    await waitFor(() => {
      const completeButton = screen.getByRole('button', { name: /completar/i })
      expect(completeButton).toBeInTheDocument()
    })
    
    const completeButton = screen.getByRole('button', { name: /completar/i })
    await user.click(completeButton)
    
    const completeDialogButton = screen.getByRole('button', { name: 'Completar Tour' })
    await user.click(completeDialogButton)
    
    await waitFor(() => {
      expect(mockCompleteTour).toHaveBeenCalledWith('2')
      
      expect(mockToast).toHaveBeenCalledWith({
        title: "Tour completado",
        description: "El tour ha sido marcado como completado"
      })
    })
  })

  it('handles API errors gracefully', async () => {
    mockGetPropertyTours.mockRejectedValue(new Error('API Error'))
    
    render(<TourManagementDashboard />)
    
    await waitFor(() => {
      expect(mockToast).toHaveBeenCalledWith({
        title: "Error",
        description: "No se pudieron cargar los tours",
        variant: "destructive"
      })
    })
  })

  it('shows date badges for tours', async () => {
    const todayTour = {
      ...mockTours[0],
      scheduled_at: new Date().toISOString()
    }
    
    mockGetPropertyTours.mockResolvedValue([todayTour])
    
    render(<TourManagementDashboard />)
    
    await waitFor(() => {
      expect(screen.getByText('Hoy')).toBeInTheDocument()
    })
  })

  it('displays meeting link for virtual tours', async () => {
    render(<TourManagementDashboard />)
    
    // Switch to confirmed tab to see the virtual tour
    const confirmedTab = screen.getByRole('tab', { name: /confirmados/i })
    await userEvent.setup().click(confirmedTab)
    
    await waitFor(() => {
      expect(screen.getByText('Enlace de reunión')).toBeInTheDocument()
      expect(screen.getByText('https://meet.google.com/test')).toBeInTheDocument()
    })
  })
})
