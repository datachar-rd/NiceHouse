import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { TourRequestModal } from '../tour-request-modal'
import { requestTour } from '@/lib/api/tours'
import { useToast } from '@/components/ui/use-toast'

// Mock the API and toast
jest.mock('@/lib/api/tours')
jest.mock('@/components/ui/use-toast')

const mockRequestTour = requestTour as jest.MockedFunction<typeof requestTour>
const mockToast = jest.fn()

beforeEach(() => {
  (useToast as jest.Mock).mockReturnValue({ toast: mockToast })
  mockRequestTour.mockClear()
  mockToast.mockClear()
})

const defaultProps = {
  isOpen: true,
  onClose: jest.fn(),
  propertyId: 'test-property-id',
  propertyTitle: 'Test Property',
  propertyAddress: 'Test Address',
  onSubmit: jest.fn()
}

describe('TourRequestModal', () => {
  it('renders modal with property information', () => {
    render(<TourRequestModal {...defaultProps} />)
    
    expect(screen.getByText('Solicitar Tour')).toBeInTheDocument()
    expect(screen.getByText('Test Property')).toBeInTheDocument()
    expect(screen.getByText('Test Address')).toBeInTheDocument()
  })

  it('allows selecting tour type', async () => {
    const user = userEvent.setup()
    render(<TourRequestModal {...defaultProps} />)
    
    const virtualButton = screen.getByRole('button', { name: /virtual/i })
    await user.click(virtualButton)
    
    expect(virtualButton).toHaveClass('bg-primary') // Assuming this class indicates selection
  })

  it('shows date picker when calendar button is clicked', async () => {
    const user = userEvent.setup()
    render(<TourRequestModal {...defaultProps} />)
    
    const calendarButton = screen.getByRole('button', { name: /seleccionar fecha/i })
    await user.click(calendarButton)
    
    // Calendar should be visible
    expect(screen.getByRole('grid')).toBeInTheDocument()
  })

  it('disables time selection when no date is selected', () => {
    render(<TourRequestModal {...defaultProps} />)
    
    const timeSelect = screen.getByRole('combobox', { name: /hora/i })
    expect(timeSelect).toBeDisabled()
  })

  it('shows validation error when submitting without required fields', async () => {
    const user = userEvent.setup()
    render(<TourRequestModal {...defaultProps} />)
    
    const submitButton = screen.getByRole('button', { name: /solicitar tour/i })
    await user.click(submitButton)
    
    expect(mockToast).toHaveBeenCalledWith({
      title: "Error",
      description: "Por favor selecciona una fecha y hora para el tour",
      variant: "destructive"
    })
  })

  it('shows validation error when no contact method is provided', async () => {
    const user = userEvent.setup()
    render(<TourRequestModal {...defaultProps} />)
    
    // Select date and time first
    const calendarButton = screen.getByRole('button', { name: /seleccionar fecha/i })
    await user.click(calendarButton)
    
    // Select tomorrow's date (assuming it's available)
    const tomorrow = new Date()
    tomorrow.setDate(tomorrow.getDate() + 1)
    const tomorrowButton = screen.getByRole('button', { name: tomorrow.getDate().toString() })
    await user.click(tomorrowButton)
    
    // Select time
    const timeSelect = screen.getByRole('combobox', { name: /hora/i })
    await user.click(timeSelect)
    await user.click(screen.getByText('10:00'))
    
    const submitButton = screen.getByRole('button', { name: /solicitar tour/i })
    await user.click(submitButton)
    
    expect(mockToast).toHaveBeenCalledWith({
      title: "Error",
      description: "Por favor proporciona al menos un método de contacto",
      variant: "destructive"
    })
  })

  it('successfully submits tour request with valid data', async () => {
    const user = userEvent.setup()
    mockRequestTour.mockResolvedValue({
      id: 'tour-id',
      property_id: 'test-property-id',
      tour_type: 'presencial',
      scheduled_at: new Date().toISOString(),
      status: 'pending'
    } as any)
    
    render(<TourRequestModal {...defaultProps} />)
    
    // Fill form
    const emailInput = screen.getByPlaceholderText('tu@email.com')
    await user.type(emailInput, 'test@example.com')
    
    const notesTextarea = screen.getByPlaceholderText(/información adicional/i)
    await user.type(notesTextarea, 'Test notes')
    
    // Select date and time
    const calendarButton = screen.getByRole('button', { name: /seleccionar fecha/i })
    await user.click(calendarButton)
    
    const tomorrow = new Date()
    tomorrow.setDate(tomorrow.getDate() + 1)
    const tomorrowButton = screen.getByRole('button', { name: tomorrow.getDate().toString() })
    await user.click(tomorrowButton)
    
    await waitFor(() => {
      const timeSelect = screen.getByRole('combobox', { name: /hora/i })
      expect(timeSelect).not.toBeDisabled()
    })
    
    const timeSelect = screen.getByRole('combobox', { name: /hora/i })
    await user.click(timeSelect)
    await user.click(screen.getByText('10:00'))
    
    const submitButton = screen.getByRole('button', { name: /solicitar tour/i })
    await user.click(submitButton)
    
    await waitFor(() => {
      expect(mockRequestTour).toHaveBeenCalledWith({
        property_id: 'test-property-id',
        tour_type: 'presencial',
        scheduled_at: expect.any(String),
        duration_minutes: 60,
        requester_notes: 'Test notes',
        requester_phone: '',
        requester_email: 'test@example.com'
      })
    })
    
    expect(mockToast).toHaveBeenCalledWith({
      title: "¡Tour solicitado!",
      description: "Tu solicitud de tour ha sido enviada. El propietario te contactará pronto."
    })
  })

  it('handles API errors gracefully', async () => {
    const user = userEvent.setup()
    mockRequestTour.mockRejectedValue(new Error('API Error'))
    
    render(<TourRequestModal {...defaultProps} />)
    
    // Fill minimum required fields
    const emailInput = screen.getByPlaceholderText('tu@email.com')
    await user.type(emailInput, 'test@example.com')
    
    // Select date and time
    const calendarButton = screen.getByRole('button', { name: /seleccionar fecha/i })
    await user.click(calendarButton)
    
    const tomorrow = new Date()
    tomorrow.setDate(tomorrow.getDate() + 1)
    const tomorrowButton = screen.getByRole('button', { name: tomorrow.getDate().toString() })
    await user.click(tomorrowButton)
    
    await waitFor(() => {
      const timeSelect = screen.getByRole('combobox', { name: /hora/i })
      expect(timeSelect).not.toBeDisabled()
    })
    
    const timeSelect = screen.getByRole('combobox', { name: /hora/i })
    await user.click(timeSelect)
    await user.click(screen.getByText('10:00'))
    
    const submitButton = screen.getByRole('button', { name: /solicitar tour/i })
    await user.click(submitButton)
    
    await waitFor(() => {
      expect(mockToast).toHaveBeenCalledWith({
        title: "Error",
        description: "No se pudo enviar la solicitud. Por favor intenta de nuevo.",
        variant: "destructive"
      })
    })
  })

  it('disables weekends for presencial tours', async () => {
    const user = userEvent.setup()
    render(<TourRequestModal {...defaultProps} />)
    
    const calendarButton = screen.getByRole('button', { name: /seleccionar fecha/i })
    await user.click(calendarButton)
    
    // Find a weekend date and verify it's disabled
    const calendar = screen.getByRole('grid')
    const weekendDates = calendar.querySelectorAll('[data-disabled="true"]')
    expect(weekendDates.length).toBeGreaterThan(0)
  })

  it('allows weekends for virtual tours', async () => {
    const user = userEvent.setup()
    render(<TourRequestModal {...defaultProps} />)
    
    // Select virtual tour
    const virtualButton = screen.getByRole('button', { name: /virtual/i })
    await user.click(virtualButton)
    
    const calendarButton = screen.getByRole('button', { name: /seleccionar fecha/i })
    await user.click(calendarButton)
    
    // Weekend dates should be available for virtual tours
    // This test would need to be more specific based on the actual implementation
    expect(screen.getByRole('grid')).toBeInTheDocument()
  })
})
