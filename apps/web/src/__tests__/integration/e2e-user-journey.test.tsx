/**
 * End-to-End Integration Tests for Web Frontend
 * Tests complete user journeys across all features
 */

import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { act } from 'react-dom/test-utils'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter } from 'react-router-dom'
import { vi, describe, it, expect, beforeEach, afterEach } from 'vitest'

// Mock WebSocket
const mockWebSocket = {
  send: vi.fn(),
  close: vi.fn(),
  addEventListener: vi.fn(),
  removeEventListener: vi.fn(),
  readyState: WebSocket.OPEN
}

// Mock geolocation
const mockGeolocation = {
  getCurrentPosition: vi.fn(),
  watchPosition: vi.fn(),
  clearWatch: vi.fn()
}

// Mock API responses
const mockApiResponses = {
  properties: {
    properties: [
      {
        id: 'prop-1',
        title: 'Apartamento en Piantini',
        price: 150000,
        location: { lat: 18.4861, lng: -69.9312 },
        images: ['image1.jpg'],
        property_type: 'apartment',
        bedrooms: 2,
        bathrooms: 2
      }
    ],
    total: 1
  },
  conversations: {
    conversations: [
      {
        id: 'conv-1',
        property_id: 'prop-1',
        participant_1_id: 'user-1',
        participant_2_id: 'owner-1',
        last_message_at: new Date().toISOString(),
        unread_count: 0
      }
    ]
  },
  tours: {
    tours: [
      {
        id: 'tour-1',
        property_id: 'prop-1',
        tour_type: 'presencial',
        scheduled_at: new Date(Date.now() + 86400000).toISOString(),
        status: 'confirmed'
      }
    ]
  }
}

// Test wrapper component
const TestWrapper = ({ children }: { children: React.ReactNode }) => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false }
    }
  })

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        {children}
      </BrowserRouter>
    </QueryClientProvider>
  )
}

describe('E2E User Journey Integration Tests', () => {
  beforeEach(() => {
    // Mock global objects
    global.WebSocket = vi.fn(() => mockWebSocket) as any
    global.navigator.geolocation = mockGeolocation
    
    // Mock fetch API
    global.fetch = vi.fn()
    
    // Mock localStorage
    const localStorageMock = {
      getItem: vi.fn(),
      setItem: vi.fn(),
      removeItem: vi.fn(),
      clear: vi.fn()
    }
    global.localStorage = localStorageMock as any
  })

  afterEach(() => {
    vi.clearAllMocks()
  })

  it('completes full property search to tour booking journey', async () => {
    const user = userEvent.setup()
    
    // Mock API calls
    ;(global.fetch as any)
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockApiResponses.properties)
      })
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({ id: 'conv-1' })
      })
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({ id: 'tour-1' })
      })

    const { HomePage } = await import('../../app/page')
    
    render(
      <TestWrapper>
        <HomePage />
      </TestWrapper>
    )

    // Step 1: Search for properties
    const searchInput = screen.getByPlaceholderText(/buscar propiedades/i)
    await user.type(searchInput, 'Piantini')
    
    const searchButton = screen.getByRole('button', { name: /buscar/i })
    await user.click(searchButton)

    // Wait for properties to load
    await waitFor(() => {
      expect(screen.getByText('Apartamento en Piantini')).toBeInTheDocument()
    })

    // Step 2: View property details
    const propertyCard = screen.getByText('Apartamento en Piantini')
    await user.click(propertyCard)

    await waitFor(() => {
      expect(screen.getByText(/detalles de la propiedad/i)).toBeInTheDocument()
    })

    // Step 3: Contact property owner
    const contactButton = screen.getByRole('button', { name: /contactar propietario/i })
    await user.click(contactButton)

    // Fill chat message
    const messageInput = screen.getByPlaceholderText(/escribe un mensaje/i)
    await user.type(messageInput, 'Estoy interesado en esta propiedad')
    
    const sendButton = screen.getByRole('button', { name: /enviar/i })
    await user.click(sendButton)

    // Step 4: Schedule tour
    const scheduleButton = screen.getByRole('button', { name: /programar tour/i })
    await user.click(scheduleButton)

    // Select tour type
    const tourTypeSelect = screen.getByLabelText(/tipo de tour/i)
    await user.selectOptions(tourTypeSelect, 'presencial')

    // Select date
    const dateInput = screen.getByLabelText(/fecha preferida/i)
    const tomorrow = new Date()
    tomorrow.setDate(tomorrow.getDate() + 1)
    await user.type(dateInput, tomorrow.toISOString().split('T')[0])

    // Select time
    const timeInput = screen.getByLabelText(/hora preferida/i)
    await user.type(timeInput, '14:00')

    // Submit tour request
    const submitTourButton = screen.getByRole('button', { name: /solicitar tour/i })
    await user.click(submitTourButton)

    // Verify success message
    await waitFor(() => {
      expect(screen.getByText(/tour solicitado exitosamente/i)).toBeInTheDocument()
    })

    // Verify API calls were made
    expect(global.fetch).toHaveBeenCalledWith(
      expect.stringContaining('/api/v1/properties/search'),
      expect.any(Object)
    )
    expect(global.fetch).toHaveBeenCalledWith(
      expect.stringContaining('/api/v1/chat/conversations'),
      expect.any(Object)
    )
    expect(global.fetch).toHaveBeenCalledWith(
      expect.stringContaining('/api/v1/tours/request'),
      expect.any(Object)
    )
  })

  it('handles real-time chat integration', async () => {
    const user = userEvent.setup()
    
    // Mock WebSocket events
    const mockWebSocketEvents: { [key: string]: Function } = {}
    mockWebSocket.addEventListener = vi.fn((event, callback) => {
      mockWebSocketEvents[event] = callback
    })

    ;(global.fetch as any)
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockApiResponses.conversations)
      })

    const { ChatLayout } = await import('../../components/chat/chat-layout')
    
    render(
      <TestWrapper>
        <ChatLayout />
      </TestWrapper>
    )

    // Wait for conversations to load
    await waitFor(() => {
      expect(screen.getByText(/conversaciones/i)).toBeInTheDocument()
    })

    // Simulate receiving a message via WebSocket
    act(() => {
      mockWebSocketEvents.message?.({
        data: JSON.stringify({
          type: 'message_received',
          conversation_id: 'conv-1',
          content: 'Hola, ¿cómo estás?',
          sender_id: 'owner-1',
          created_at: new Date().toISOString()
        })
      })
    })

    // Verify message appears in chat
    await waitFor(() => {
      expect(screen.getByText('Hola, ¿cómo estás?')).toBeInTheDocument()
    })

    // Send a reply
    const messageInput = screen.getByPlaceholderText(/escribe un mensaje/i)
    await user.type(messageInput, 'Muy bien, gracias')
    
    const sendButton = screen.getByRole('button', { name: /enviar/i })
    await user.click(sendButton)

    // Verify WebSocket send was called
    expect(mockWebSocket.send).toHaveBeenCalledWith(
      JSON.stringify({
        type: 'send_message',
        conversation_id: 'conv-1',
        content: 'Muy bien, gracias',
        message_type: 'text'
      })
    )
  })

  it('handles notification preferences and delivery', async () => {
    const user = userEvent.setup()
    
    ;(global.fetch as any)
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({
          push_enabled: true,
          whatsapp_enabled: false,
          notification_types: ['tour_confirmed', 'chat_message']
        })
      })
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({ success: true })
      })

    const { NotificationPreferences } = await import('../../components/notifications/notification-preferences')
    
    render(
      <TestWrapper>
        <NotificationPreferences />
      </TestWrapper>
    )

    // Wait for preferences to load
    await waitFor(() => {
      expect(screen.getByText(/preferencias de notificaciones/i)).toBeInTheDocument()
    })

    // Enable WhatsApp notifications
    const whatsappToggle = screen.getByLabelText(/notificaciones por whatsapp/i)
    await user.click(whatsappToggle)

    // Add WhatsApp number
    const phoneInput = screen.getByLabelText(/número de whatsapp/i)
    await user.type(phoneInput, '+18091234567')

    // Save preferences
    const saveButton = screen.getByRole('button', { name: /guardar/i })
    await user.click(saveButton)

    // Verify success message
    await waitFor(() => {
      expect(screen.getByText(/preferencias guardadas/i)).toBeInTheDocument()
    })

    // Verify API call
    expect(global.fetch).toHaveBeenCalledWith(
      expect.stringContaining('/api/v1/notifications/preferences'),
      expect.objectContaining({
        method: 'PUT',
        body: JSON.stringify({
          push_enabled: true,
          whatsapp_enabled: true,
          whatsapp_number: '+18091234567',
          notification_types: ['tour_confirmed', 'chat_message']
        })
      })
    )
  })

  it('completes verification workflow', async () => {
    const user = userEvent.setup()
    
    // Mock file upload
    const mockFile = new File(['test'], 'cedula.jpg', { type: 'image/jpeg' })
    
    ;(global.fetch as any)
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({ id: 'verification-1' })
      })
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({ success: true })
      })
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({ success: true })
      })
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({
          verification_status: 'processing',
          extracted_data: {
            document_number: '00112345678',
            full_name: 'JUAN CARLOS RODRIGUEZ'
          }
        })
      })

    const { VerificationWizard } = await import('../../components/verification/verification-wizard')
    
    render(
      <TestWrapper>
        <VerificationWizard />
      </TestWrapper>
    )

    // Step 1: Start verification
    const startButton = screen.getByRole('button', { name: /iniciar verificación/i })
    await user.click(startButton)

    // Step 2: Enter document number
    const documentInput = screen.getByLabelText(/número de cédula/i)
    await user.type(documentInput, '00112345678')

    const continueButton = screen.getByRole('button', { name: /continuar/i })
    await user.click(continueButton)

    // Step 3: Upload document front
    const frontUpload = screen.getByLabelText(/frente de la cédula/i)
    await user.upload(frontUpload, mockFile)

    await waitFor(() => {
      expect(screen.getByText(/documento cargado/i)).toBeInTheDocument()
    })

    // Step 4: Upload document back
    const backUpload = screen.getByLabelText(/reverso de la cédula/i)
    await user.upload(backUpload, mockFile)

    // Step 5: Upload selfie
    const selfieUpload = screen.getByLabelText(/foto selfie/i)
    await user.upload(selfieUpload, mockFile)

    // Step 6: Submit verification
    const submitButton = screen.getByRole('button', { name: /enviar verificación/i })
    await user.click(submitButton)

    // Verify success message
    await waitFor(() => {
      expect(screen.getByText(/verificación enviada/i)).toBeInTheDocument()
    })

    // Verify all API calls were made
    expect(global.fetch).toHaveBeenCalledTimes(4)
  })

  it('handles map integration with property search', async () => {
    const user = userEvent.setup()
    
    // Mock geolocation
    mockGeolocation.getCurrentPosition.mockImplementation((success) => {
      success({
        coords: {
          latitude: 18.4861,
          longitude: -69.9312,
          accuracy: 10
        }
      })
    })

    ;(global.fetch as any)
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockApiResponses.properties)
      })

    const { InteractiveMap } = await import('../../components/map/interactive-map')
    
    render(
      <TestWrapper>
        <InteractiveMap
          properties={mockApiResponses.properties.properties}
          onPropertyClick={vi.fn()}
          onBoundsChange={vi.fn()}
        />
      </TestWrapper>
    )

    // Wait for map to load
    await waitFor(() => {
      expect(screen.getByTestId('interactive-map')).toBeInTheDocument()
    })

    // Simulate property marker click
    const propertyMarker = screen.getByTestId('property-marker-prop-1')
    await user.click(propertyMarker)

    // Verify property popup appears
    await waitFor(() => {
      expect(screen.getByText('Apartamento en Piantini')).toBeInTheDocument()
      expect(screen.getByText('$150,000')).toBeInTheDocument()
    })

    // Test map controls
    const zoomInButton = screen.getByLabelText(/zoom in/i)
    await user.click(zoomInButton)

    // Verify geolocation was requested
    expect(mockGeolocation.getCurrentPosition).toHaveBeenCalled()
  })

  it('handles analytics dashboard integration', async () => {
    const user = userEvent.setup()
    
    const mockAnalytics = {
      property_metrics: {
        views_total: 150,
        views_unique: 120,
        favorites_count: 25,
        contacts_count: 8,
        tours_requested: 3
      },
      engagement_metrics: {
        avg_time_on_property: 180,
        bounce_rate: 0.35,
        conversion_rate: 0.05
      },
      market_insights: {
        avg_price_per_sqm: 2500,
        market_trend: 'up',
        competition_level: 'medium'
      }
    }

    ;(global.fetch as any)
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockAnalytics)
      })

    const { AnalyticsDashboard } = await import('../../components/analytics/analytics-dashboard')
    
    render(
      <TestWrapper>
        <AnalyticsDashboard propertyId="prop-1" />
      </TestWrapper>
    )

    // Wait for analytics to load
    await waitFor(() => {
      expect(screen.getByText(/dashboard de analytics/i)).toBeInTheDocument()
    })

    // Verify metrics are displayed
    expect(screen.getByText('150')).toBeInTheDocument() // views_total
    expect(screen.getByText('25')).toBeInTheDocument() // favorites_count
    expect(screen.getByText('8')).toBeInTheDocument() // contacts_count

    // Test export functionality
    const exportButton = screen.getByRole('button', { name: /exportar/i })
    await user.click(exportButton)

    // Verify export modal opens
    await waitFor(() => {
      expect(screen.getByText(/exportar reporte/i)).toBeInTheDocument()
    })

    // Select PDF format
    const pdfOption = screen.getByLabelText(/pdf/i)
    await user.click(pdfOption)

    const downloadButton = screen.getByRole('button', { name: /descargar/i })
    await user.click(downloadButton)

    // Verify download was initiated
    expect(global.fetch).toHaveBeenCalledWith(
      expect.stringContaining('/api/v1/analytics/export'),
      expect.any(Object)
    )
  })
})

// Performance tests
describe('Performance Integration Tests', () => {
  it('handles multiple concurrent operations', async () => {
    const user = userEvent.setup()
    
    // Mock multiple API calls
    ;(global.fetch as any)
      .mockResolvedValue({
        ok: true,
        json: () => Promise.resolve({ success: true })
      })

    const { HomePage } = await import('../../app/page')
    
    render(
      <TestWrapper>
        <HomePage />
      </TestWrapper>
    )

    // Simulate multiple concurrent user actions
    const actions = [
      () => user.click(screen.getByRole('button', { name: /buscar/i })),
      () => user.type(screen.getByPlaceholderText(/buscar/i), 'test'),
      () => user.click(screen.getByRole('button', { name: /filtros/i }))
    ]

    // Execute all actions concurrently
    await Promise.all(actions.map(action => action()))

    // Verify no errors occurred
    expect(screen.queryByText(/error/i)).not.toBeInTheDocument()
  })

  it('maintains performance with large datasets', async () => {
    const largePropertyList = Array.from({ length: 100 }, (_, i) => ({
      id: `prop-${i}`,
      title: `Propiedad ${i}`,
      price: 100000 + i * 1000,
      location: { lat: 18.4861 + i * 0.001, lng: -69.9312 + i * 0.001 },
      images: [`image${i}.jpg`],
      property_type: 'apartment',
      bedrooms: 2,
      bathrooms: 2
    }))

    ;(global.fetch as any)
      .mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({ properties: largePropertyList, total: 100 })
      })

    const { PropertyList } = await import('../../components/properties/property-list')
    
    const startTime = performance.now()
    
    render(
      <TestWrapper>
        <PropertyList />
      </TestWrapper>
    )

    await waitFor(() => {
      expect(screen.getByText('Propiedad 0')).toBeInTheDocument()
    })

    const endTime = performance.now()
    const renderTime = endTime - startTime

    // Verify rendering completed within reasonable time (< 1 second)
    expect(renderTime).toBeLessThan(1000)
  })
})