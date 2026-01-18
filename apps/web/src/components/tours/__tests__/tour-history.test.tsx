import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { TourHistory } from '../tour-history'
import { getMyTours, submitTourFeedback } from '@/lib/api/tours'
import { useToast } from '@/components/ui/use-toast'

// Mock the API and toast
jest.mock('@/lib/api/tours')
jest.mock('@/components/ui/use-toast')

const mockGetMyTours = getMyTours as jest.MockedFunction<typeof getMyTours>
const mockSubmitTourFeedback = submitTourFeedback as jest.MockedFunction<typeof submitTourFeedback>
const mockToast = jest.fn()

beforeEach(() => {
  (useToast as jest.Mock).mockReturnValue({ toast: mockToast })
  mockGetMyTours.mockClear()
  mockSubmitTourFeedback.mockClear()
  mockToast.mockClear()
})

const mockTours = [
  {
    id: '1',
    property_title: 'Test Property 1',
    property_address: 'Test Address 1',
    property_image: '/test-image.jpg',
    owner_name: 'John Owner',
    tour_type: 'presencial' as const,
    scheduled_at: new Date(Date.now() - 86400000).toISOString(), // Yesterday
    duration_minutes: 60,
    status: 'completed' as const,
    feedback: {
      property_rating: 4,
      tour_rating: 5,
      property_feedback: 'Great property',
      tour_feedback: 'Excellent tour',
      interest_level: 'high' as const
    }
  },
  {
    id: '2',
    property_title: 'Test Property 2',
    property_address: 'Test Address 2',
    owner_name: 'Jane Owner',
    tour_type: 'virtual' as const,
    scheduled_at: new Date(Date.now() - 172800000).toISOString(), // 2 days ago
    duration_minutes: 45,
    status: 'completed' as const
    // No feedback yet
  },
  {
    id: '3',
    property_title: 'Test Property 3',
    property_address: 'Test Address 3',
    owner_name: 'Bob Owner',
    tour_type: 'presencial' as const,
    scheduled_at: new Date(Date.now() + 86400000).toISOString(), // Tomorrow
    duration_minutes: 60,
    status: 'confirmed' as const
  }
]

describe('TourHistory', () => {
  beforeEach(() => {
    mockGetMyTours.mockResolvedValue(mockTours)
  })

  it('renders tour history with header', async () => {
    render(<TourHistory />)
    
    expect(screen.getByText('Historial de Tours')).toBeInTheDocument()
    expect(screen.getByText('Revisa todos tus tours solicitados y completados')).toBeInTheDocument()
  })

  it('loads and displays tours on mount', async () => {
    render(<TourHistory />)
    
    await waitFor(() => {
      expect(mockGetMyTours).toHaveBeenCalled()
      expect(screen.getByText('Test Property 1')).toBeInTheDocument()
      expect(screen.getByText('Test Property 2')).toBeInTheDocument()
      expect(screen.getByText('Test Property 3')).toBeInTheDocument()
    })
  })

  it('displays tour information correctly', async () => {
    render(<TourHistory />)
    
    await waitFor(() => {
      expect(screen.getByText('Test Property 1')).toBeInTheDocument()
      expect(screen.getByText('Test Address 1')).toBeInTheDocument()
      expect(screen.getByText('Propietario: John Owner')).toBeInTheDocument()
      expect(screen.getByText('Tour Presencial')).toBeInTheDocument()
    })
  })

  it('shows feedback for completed tours with feedback', async () => {
    render(<TourHistory />)
    
    await waitFor(() => {
      expect(screen.getByText('Mi Feedback')).toBeInTheDocument()
      expect(screen.getByText('Great property')).toBeInTheDocument()
      expect(screen.getByText('Excellent tour')).toBeInTheDocument()
      expect(screen.getByText('Alto interés')).toBeInTheDocument()
    })
  })

  it('shows "Dar Feedback" button for completed tours without feedback', async () => {
    render(<TourHistory />)
    
    await waitFor(() => {
      const feedbackButtons = screen.getAllByText(/dar feedback/i)
      expect(feedbackButtons.length).toBeGreaterThan(0)
    })
  })

  it('shows "Ver Feedback Completo" button for tours with feedback', async () => {
    render(<TourHistory />)
    
    await waitFor(() => {
      expect(screen.getByText('Ver Feedback Completo')).toBeInTheDocument()
    })
  })

  it('filters tours by search term', async () => {
    const user = userEvent.setup()
    render(<TourHistory />)
    
    await waitFor(() => {
      expect(screen.getByText('Test Property 1')).toBeInTheDocument()
      expect(screen.getByText('Test Property 2')).toBeInTheDocument()
    })
    
    const searchInput = screen.getByPlaceholderText(/buscar por propiedad/i)
    await user.type(searchInput, 'Property 1')
    
    await waitFor(() => {
      expect(screen.getByText('Test Property 1')).toBeInTheDocument()
      expect(screen.queryByText('Test Property 2')).not.toBeInTheDocument()
    })
  })

  it('filters tours by status', async () => {
    const user = userEvent.setup()
    render(<TourHistory />)
    
    await waitFor(() => {
      expect(screen.getByText('Test Property 1')).toBeInTheDocument()
      expect(screen.getByText('Test Property 3')).toBeInTheDocument()
    })
    
    const statusFilter = screen.getByRole('combobox', { name: /filtrar por estado/i })
    await user.click(statusFilter)
    await user.click(screen.getByText('Completados'))
    
    await waitFor(() => {
      expect(screen.getByText('Test Property 1')).toBeInTheDocument()
      expect(screen.queryByText('Test Property 3')).not.toBeInTheDocument()
    })
  })

  it('filters tours by type', async () => {
    const user = userEvent.setup()
    render(<TourHistory />)
    
    await waitFor(() => {
      expect(screen.getByText('Test Property 1')).toBeInTheDocument()
      expect(screen.getByText('Test Property 2')).toBeInTheDocument()
    })
    
    const typeFilter = screen.getByRole('combobox', { name: /filtrar por tipo/i })
    await user.click(typeFilter)
    await user.click(screen.getByText('Virtual'))
    
    await waitFor(() => {
      expect(screen.queryByText('Test Property 1')).not.toBeInTheDocument()
      expect(screen.getByText('Test Property 2')).toBeInTheDocument()
    })
  })

  it('opens feedback dialog when "Dar Feedback" is clicked', async () => {
    const user = userEvent.setup()
    render(<TourHistory />)
    
    await waitFor(() => {
      const feedbackButton = screen.getByRole('button', { name: /dar feedback/i })
      expect(feedbackButton).toBeInTheDocument()
    })
    
    const feedbackButton = screen.getByRole('button', { name: /dar feedback/i })
    await user.click(feedbackButton)
    
    expect(screen.getByText('Dar Feedback del Tour')).toBeInTheDocument()
    expect(screen.getByText('Calificación de la propiedad')).toBeInTheDocument()
    expect(screen.getByText('Calificación del tour')).toBeInTheDocument()
    expect(screen.getByText('Nivel de interés en la propiedad')).toBeInTheDocument()
  })

  it('allows rating selection in feedback dialog', async () => {
    const user = userEvent.setup()
    render(<TourHistory />)
    
    await waitFor(() => {
      const feedbackButton = screen.getByRole('button', { name: /dar feedback/i })
      expect(feedbackButton).toBeInTheDocument()
    })
    
    const feedbackButton = screen.getByRole('button', { name: /dar feedback/i })
    await user.click(feedbackButton)
    
    // Click on stars to rate
    const stars = screen.getAllByRole('button')
    const propertyStars = stars.filter(star => star.querySelector('svg'))
    
    // Rate property (first 5 stars)
    await user.click(propertyStars[3]) // 4 stars
    
    // Rate tour (next 5 stars)
    await user.click(propertyStars[8]) // 4 stars for tour
    
    // The stars should be filled
    expect(propertyStars[3]).toHaveClass('fill-yellow-400')
  })

  it('allows interest level selection', async () => {
    const user = userEvent.setup()
    render(<TourHistory />)
    
    await waitFor(() => {
      const feedbackButton = screen.getByRole('button', { name: /dar feedback/i })
      expect(feedbackButton).toBeInTheDocument()
    })
    
    const feedbackButton = screen.getByRole('button', { name: /dar feedback/i })
    await user.click(feedbackButton)
    
    const highInterestButton = screen.getByRole('button', { name: /alto interés/i })
    await user.click(highInterestButton)
    
    expect(highInterestButton).toHaveClass('bg-primary') // Assuming this indicates selection
  })

  it('disables submit button when ratings are not provided', async () => {
    const user = userEvent.setup()
    render(<TourHistory />)
    
    await waitFor(() => {
      const feedbackButton = screen.getByRole('button', { name: /dar feedback/i })
      expect(feedbackButton).toBeInTheDocument()
    })
    
    const feedbackButton = screen.getByRole('button', { name: /dar feedback/i })
    await user.click(feedbackButton)
    
    const submitButton = screen.getByRole('button', { name: /enviar feedback/i })
    expect(submitButton).toBeDisabled()
  })

  it('successfully submits feedback', async () => {
    const user = userEvent.setup()
    mockSubmitTourFeedback.mockResolvedValue({
      ...mockTours[1],
      feedback: {
        property_rating: 4,
        tour_rating: 5,
        property_feedback: 'Great property',
        tour_feedback: 'Excellent tour',
        interest_level: 'high'
      }
    })
    
    render(<TourHistory />)
    
    await waitFor(() => {
      const feedbackButton = screen.getByRole('button', { name: /dar feedback/i })
      expect(feedbackButton).toBeInTheDocument()
    })
    
    const feedbackButton = screen.getByRole('button', { name: /dar feedback/i })
    await user.click(feedbackButton)
    
    // Fill out feedback form
    const stars = screen.getAllByRole('button')
    const propertyStars = stars.filter(star => star.querySelector('svg'))
    
    // Rate property and tour
    await user.click(propertyStars[3]) // 4 stars for property
    await user.click(propertyStars[8]) // 4 stars for tour
    
    // Select interest level
    const highInterestButton = screen.getByRole('button', { name: /alto interés/i })
    await user.click(highInterestButton)
    
    // Add comments
    const propertyFeedbackTextarea = screen.getByPlaceholderText(/qué te pareció la propiedad/i)
    await user.type(propertyFeedbackTextarea, 'Great property')
    
    const tourFeedbackTextarea = screen.getByPlaceholderText(/cómo fue la experiencia/i)
    await user.type(tourFeedbackTextarea, 'Excellent tour')
    
    const submitButton = screen.getByRole('button', { name: /enviar feedback/i })
    await user.click(submitButton)
    
    await waitFor(() => {
      expect(mockSubmitTourFeedback).toHaveBeenCalledWith('2', {
        property_rating: 4,
        tour_rating: 4,
        property_feedback: 'Great property',
        tour_feedback: 'Excellent tour',
        interest_level: 'high'
      })
      
      expect(mockToast).toHaveBeenCalledWith({
        title: "¡Feedback enviado!",
        description: "Gracias por tu feedback sobre el tour"
      })
    })
  })

  it('opens feedback in view mode when "Ver Feedback Completo" is clicked', async () => {
    const user = userEvent.setup()
    render(<TourHistory />)
    
    await waitFor(() => {
      const viewFeedbackButton = screen.getByRole('button', { name: /ver feedback completo/i })
      expect(viewFeedbackButton).toBeInTheDocument()
    })
    
    const viewFeedbackButton = screen.getByRole('button', { name: /ver feedback completo/i })
    await user.click(viewFeedbackButton)
    
    expect(screen.getByText('Feedback del Tour')).toBeInTheDocument()
    expect(screen.getByDisplayValue('Great property')).toBeInTheDocument()
    expect(screen.getByDisplayValue('Excellent tour')).toBeInTheDocument()
    
    // Should not show submit button in view mode
    expect(screen.queryByRole('button', { name: /enviar feedback/i })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: /cerrar/i })).toBeInTheDocument()
  })

  it('handles API errors gracefully', async () => {
    mockGetMyTours.mockRejectedValue(new Error('API Error'))
    
    render(<TourHistory />)
    
    await waitFor(() => {
      expect(mockToast).toHaveBeenCalledWith({
        title: "Error",
        description: "No se pudieron cargar los tours",
        variant: "destructive"
      })
    })
  })

  it('shows empty state when no tours match filters', async () => {
    const user = userEvent.setup()
    render(<TourHistory />)
    
    await waitFor(() => {
      expect(screen.getByText('Test Property 1')).toBeInTheDocument()
    })
    
    const searchInput = screen.getByPlaceholderText(/buscar por propiedad/i)
    await user.type(searchInput, 'Nonexistent Property')
    
    await waitFor(() => {
      expect(screen.getByText('No se encontraron tours con los filtros aplicados')).toBeInTheDocument()
    })
  })

  it('renders star ratings correctly', async () => {
    render(<TourHistory />)
    
    await waitFor(() => {
      // Should show filled stars for the rating
      const filledStars = screen.getAllByTestId('filled-star') // You might need to add test IDs
      expect(filledStars.length).toBeGreaterThan(0)
    })
  })
})
