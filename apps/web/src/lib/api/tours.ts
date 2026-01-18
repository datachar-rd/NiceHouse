const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'
import { authFetch } from '@/lib/api/client'

export interface Tour {
  id: string
  property_id: string
  property_title: string
  property_address: string
  property_image?: string
  requester_id: string
  requester_name: string
  requester_email: string
  requester_phone?: string
  owner_id: string
  owner_name: string
  tour_type: 'presencial' | 'virtual'
  scheduled_at: string
  duration_minutes: number
  status: 'pending' | 'confirmed' | 'cancelled' | 'completed'
  requester_notes?: string
  owner_notes?: string
  meeting_link?: string
  feedback?: {
    property_rating?: number
    tour_rating?: number
    property_feedback?: string
    tour_feedback?: string
    interest_level?: 'high' | 'medium' | 'low' | 'none'
  }
  created_at: string
  updated_at: string
}

export interface TourRequest {
  property_id: string
  tour_type: 'presencial' | 'virtual'
  scheduled_at: string
  duration_minutes: number
  requester_notes?: string
  requester_phone?: string
  requester_email?: string
}

export interface TourConfirmation {
  owner_notes?: string
  meeting_link?: string
}

export interface TourFeedback {
  property_rating?: number
  tour_rating?: number
  property_feedback?: string
  tour_feedback?: string
  interest_level?: 'high' | 'medium' | 'low' | 'none'
}

// Helper function to get auth headers
const baseHeaders = { 'Content-Type': 'application/json' }

/**
 * Request a new tour
 */
export async function requestTour(tourData: TourRequest): Promise<Tour> {
  try {
    const response = await authFetch(`${API_BASE_URL}/tours`, {
      method: 'POST',
      headers: baseHeaders,
      body: JSON.stringify(tourData)
    })
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error requesting tour:', error)
    throw error
  }
}

/**
 * Get tours for current user (as requester)
 */
export async function getMyTours(status?: string): Promise<Tour[]> {
  try {
    const params = new URLSearchParams()
    if (status) params.append('status', status)
    
    const response = await authFetch(`${API_BASE_URL}/tours?${params}`)
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error fetching my tours:', error)
    // Return mock data for development
    return getMockTours()
  }
}

/**
 * Get tours for properties owned by current user
 */
export async function getPropertyTours(status?: string): Promise<Tour[]> {
  try {
    const params = new URLSearchParams()
    if (status) params.append('status', status)
    params.append('owner', 'true') // Filter for tours where user is the owner
    
    const response = await authFetch(`${API_BASE_URL}/tours?${params}`)
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error fetching property tours:', error)
    // Return mock data for development
    return getMockPropertyTours()
  }
}

/**
 * Confirm a tour
 */
export async function confirmTour(tourId: string, confirmationData: TourConfirmation): Promise<Tour> {
  try {
    const response = await authFetch(`${API_BASE_URL}/tours/${tourId}/confirm`, {
      method: 'POST',
      headers: baseHeaders,
      body: JSON.stringify(confirmationData)
    })
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error confirming tour:', error)
    throw error
  }
}

/**
 * Cancel a tour
 */
export async function cancelTour(tourId: string, reason: string): Promise<Tour> {
  try {
    const response = await authFetch(`${API_BASE_URL}/tours/${tourId}/cancel`, {
      method: 'POST',
      headers: baseHeaders,
      body: JSON.stringify({ reason })
    })
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error canceling tour:', error)
    throw error
  }
}

/**
 * Complete a tour
 */
export async function completeTour(tourId: string): Promise<Tour> {
  try {
    const response = await authFetch(`${API_BASE_URL}/tours/${tourId}/complete`, {
      method: 'POST',
      headers: baseHeaders
    })
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error completing tour:', error)
    throw error
  }
}

/**
 * Submit tour feedback
 */
export async function submitTourFeedback(tourId: string, feedback: TourFeedback): Promise<Tour> {
  try {
    const response = await authFetch(`${API_BASE_URL}/tours/${tourId}/feedback`, {
      method: 'POST',
      headers: baseHeaders,
      body: JSON.stringify(feedback)
    })
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error submitting feedback:', error)
    throw error
  }
}

/**
 * Get tour availability for a user
 */
export async function getTourAvailability(userId: string, dateRange: { start: string, end: string }): Promise<any[]> {
  try {
    const response = await authFetch(`${API_BASE_URL}/tours/availability/check`, {
      method: 'POST',
      headers: baseHeaders,
      body: JSON.stringify({
        user_id: userId,
        start_date: dateRange.start,
        end_date: dateRange.end
      })
    })
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    const data = await response.json()
    return data.available_slots || []
  } catch (error) {
    console.error('Error fetching availability:', error)
    return []
  }
}

/**
 * Test connection quality for virtual tours
 */
export async function testConnectionQuality(): Promise<any> {
  try {
    const response = await authFetch(`${API_BASE_URL}/virtual-tours/connection/test`)
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error testing connection quality:', error)
    // Return mock data for development
    return {
      quality_score: 75,
      quality_rating: 'good',
      recommendations: ['Standard video recommended', 'Most features available'],
      network_info: {
        estimated_bandwidth: '3750kbps',
        latency: '25ms',
        packet_loss: '2.5%',
        jitter: '5.0ms'
      },
      device_compatibility: {
        camera: true,
        microphone: true,
        speakers: true,
        browser_supported: true
      }
    }
  }
}

/**
 * Check virtual tour readiness
 */
export async function checkVirtualTourReadiness(tourId: string): Promise<any> {
  try {
    const response = await authFetch(`${API_BASE_URL}/tours/${tourId}/virtual/readiness`)
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error checking virtual tour readiness:', error)
    throw error
  }
}

/**
 * Handle virtual tour issues
 */
export async function handleVirtualTourIssues(tourId: string, issueType: string): Promise<any> {
  try {
    const response = await authFetch(`${API_BASE_URL}/tours/${tourId}/virtual/issues?issue_type=${issueType}`, {
      method: 'POST',
      headers: baseHeaders
    })
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error handling virtual tour issues:', error)
    throw error
  }
}

/**
 * Create virtual meeting
 */
export async function createVirtualMeeting(meetingData: any): Promise<any> {
  try {
    const response = await authFetch(`${API_BASE_URL}/virtual-tours/meetings`, {
      method: 'POST',
      headers: baseHeaders,
      body: JSON.stringify(meetingData)
    })
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error creating virtual meeting:', error)
    throw error
  }
}

/**
 * Start recording
 */
export async function startRecording(meetingData: any): Promise<any> {
  try {
    const response = await authFetch(`${API_BASE_URL}/virtual-tours/meetings/recording/start`, {
      method: 'POST',
      headers: baseHeaders,
      body: JSON.stringify({ meeting_data: meetingData })
    })
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error starting recording:', error)
    throw error
  }
}

/**
 * Stop recording
 */
export async function stopRecording(meetingData: any): Promise<any> {
  try {
    const response = await authFetch(`${API_BASE_URL}/virtual-tours/meetings/recording/stop`, {
      method: 'POST',
      headers: baseHeaders,
      body: JSON.stringify({ meeting_data: meetingData })
    })
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error stopping recording:', error)
    throw error
  }
}

/**
 * Share recording
 */
export async function shareRecording(meetingData: any, recipients: string[], expiryDays: number = 30): Promise<any> {
  try {
    const response = await authFetch(`${API_BASE_URL}/virtual-tours/meetings/recording/share`, {
      method: 'POST',
      headers: baseHeaders,
      body: JSON.stringify({
        meeting_data: meetingData,
        recipients,
        expiry_days: expiryDays
      })
    })
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error sharing recording:', error)
    throw error
  }
}

/**
 * Get supported virtual tour providers
 */
export async function getSupportedProviders(): Promise<any[]> {
  try {
    const response = await authFetch(`${API_BASE_URL}/virtual-tours/providers`)
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    return await response.json()
  } catch (error) {
    console.error('Error getting supported providers:', error)
    // Return mock data for development
    return [
      {
        id: 'jitsi',
        name: 'Jitsi Meet',
        description: 'Free, open-source video conferencing',
        features: ['No app required', 'Browser-based', 'Free', 'Screen sharing', 'Chat'],
        available: true,
        recording_support: 'limited'
      }
    ]
  }
}

/**
 * Mock data for development (remove in production)
 */
function getMockTours(): Tour[] {
  return [
    {
      id: '1',
      property_id: 'prop-1',
      property_title: 'Hermosa Casa en Piantini',
      property_address: 'Calle Principal #123, Piantini',
      requester_id: 'user-1',
      requester_name: 'Juan Pérez',
      requester_email: 'juan@email.com',
      requester_phone: '(809) 123-4567',
      owner_id: 'owner-1',
      owner_name: 'María González',
      tour_type: 'presencial',
      scheduled_at: new Date(Date.now() + 86400000).toISOString(), // Tomorrow
      duration_minutes: 60,
      status: 'confirmed',
      requester_notes: 'Interesado en conocer más sobre el jardín y la piscina',
      meeting_link: undefined,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    },
    {
      id: '2',
      property_id: 'prop-2',
      property_title: 'Apartamento Moderno en Naco',
      property_address: 'Torre Moderna, Naco',
      requester_id: 'user-1',
      requester_name: 'Juan Pérez',
      requester_email: 'juan@email.com',
      owner_id: 'owner-2',
      owner_name: 'Carlos Rodríguez',
      tour_type: 'virtual',
      scheduled_at: new Date(Date.now() - 86400000).toISOString(), // Yesterday
      duration_minutes: 45,
      status: 'completed',
      meeting_link: 'https://meet.google.com/abc-def-ghi',
      feedback: {
        property_rating: 4,
        tour_rating: 5,
        property_feedback: 'Excelente apartamento, muy bien ubicado',
        tour_feedback: 'El tour virtual fue muy completo',
        interest_level: 'high'
      },
      created_at: new Date(Date.now() - 172800000).toISOString(),
      updated_at: new Date(Date.now() - 86400000).toISOString()
    }
  ]
}

function getMockPropertyTours(): Tour[] {
  return [
    {
      id: '3',
      property_id: 'prop-3',
      property_title: 'Villa en Casa de Campo',
      property_address: 'Casa de Campo, La Romana',
      requester_id: 'user-2',
      requester_name: 'Ana Martínez',
      requester_email: 'ana@email.com',
      requester_phone: '(809) 987-6543',
      owner_id: 'current-user',
      owner_name: 'Current User',
      tour_type: 'presencial',
      scheduled_at: new Date(Date.now() + 172800000).toISOString(), // Day after tomorrow
      duration_minutes: 90,
      status: 'pending',
      requester_notes: 'Me gustaría ver la villa completa y las áreas comunes',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    },
    {
      id: '4',
      property_id: 'prop-4',
      property_title: 'Penthouse en Bella Vista',
      property_address: 'Torre Premium, Bella Vista',
      requester_id: 'user-3',
      requester_name: 'Roberto Silva',
      requester_email: 'roberto@email.com',
      owner_id: 'current-user',
      owner_name: 'Current User',
      tour_type: 'virtual',
      scheduled_at: new Date(Date.now() + 259200000).toISOString(), // 3 days from now
      duration_minutes: 60,
      status: 'confirmed',
      owner_notes: 'Tour confirmado. Enlace de reunión enviado.',
      meeting_link: 'https://meet.google.com/xyz-abc-123',
      created_at: new Date(Date.now() - 86400000).toISOString(),
      updated_at: new Date().toISOString()
    }
  ]
}
